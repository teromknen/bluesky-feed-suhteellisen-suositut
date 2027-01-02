"""Tuntiajo: kerää uudet suomenkieliset postaukset, pisteyttää ja kirjoittaa site/-hakemiston.

Mittari (docs/suunnitelma.md): likes / (followers + K)^A / (T + 2)^G · e^(−n/τ), T = ikä tunteina, n = aiemmat ajot ensimmäisellä sivulla.
Sama linkki näytetään vain vanhimmasta rajan ylittäneestä postauksesta, ja tililtä enintään yksi postaus.
Tila ajojen välissä: --tila (oletus data/tila.json), jossa Jetstream-kursori, ehdokkaat ja altistuslaskurit (ADR-004).
Jos API-haku epäonnistuu, site/ jää kirjoittamatta ja edellinen skeleton jää voimaan.
Sivutus (ADR-005): koko lista kirjoitetaan tilan viereen hakemistoon listat/, josta sivutus/_worker.js lukee sivut.

Ajo: uv run scripts/ajo.py
"""
import argparse
import asyncio
import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter
from urllib.parse import parse_qsl, urlencode, urlsplit
from datetime import datetime, timezone
from pathlib import Path

import websockets

from kieli import on_suomea_erä
from kooste import Kooste, kirjoita

JUURI = Path(__file__).resolve().parent.parent

IKKUNA_H = 16
PAINOVOIMA = 1.5
SEURAAJAEKSPONENTTI = 2.3
SEURAAJATASOITUS = 100  # K: ilman tätä alle 50 seuraajan tilit kelluvat kärjessä muutamalla tykkäyksellä
MIN_TYKKAYKSET = 5
LISTAN_PITUUS = 300
SIVU = 30  # sovelluksen sivukoko: staattinen varalista ja altistus koskevat vain ensimmäistä sivua (ADR-005)
LISTOJA = 12  # montako ajoa selaus voi jatkua samasta listasta
ALTISTUS_TAU = 2  # ADR-004: pisteet · e^(−n/τ), n = aiemmat ajot ensimmäisellä sivulla
ESTOLISTA = "at://did:plc:kngtwmwjqyzzhcjqeftlcbzb/app.bsky.graph.list/3lersgwki7d2a"
HUONOT_LABELIT = {"porn", "sexual", "nudity", "graphic-media"}


def lue_aikuistagit(polku: Path) -> tuple[frozenset[str], tuple[str, ...]]:
    rivit = [r.strip().lower() for r in polku.read_text(encoding="utf-8").splitlines()]
    rivit = [r for r in rivit if r and not r.startswith("#")]
    return frozenset(r for r in rivit if not r.startswith("*")), tuple(r[1:] for r in rivit if r.startswith("*"))


AIKUISTAGIT, AIKUISTAGIN_OSAT = lue_aikuistagit(JUURI / "scripts" / "aikuistagit.txt")
HASHTAG = re.compile(r"#(\w+)")

JETSTREAM = "wss://jetstream.us-east.bsky.network/subscribe?wantedCollections=app.bsky.feed.post"
API = "https://public.api.bsky.app/xrpc/"
UA = "suhteellisen-suositut/0.1"

HOST = "suhteellisen-suositut.pages.dev"
SERVICE_DID = f"did:web:{HOST}"
SERVICE_ENDPOINT = "https://suhteellisen-suositut-sivut.pages.dev"  # eri osoite kuin DID (ADR-005)
FEED_URI = "at://did:plc:kngtwmwjqyzzhcjqeftlcbzb/app.bsky.feed.generator/suhteellisen-suositut"


def loki(*a):
    print(*a, flush=True)


# --- keruu ---

def kelpaa_tekstina(text: str) -> bool:
    """Hylkää postauksen, jonka hashtag on aikuistagilistalla tarkasti tai sisältää listan osan."""
    for tagi in HASHTAG.findall(text.lower()):
        if tagi in AIKUISTAGIT or any(osa in tagi for osa in AIKUISTAGIN_OSAT):
            return False
    return True


SEURANTAPARAMETRIT = re.compile(r"^(utm_.*|fbclid|gclid|igsh|igshid|hvrq|mc_cid|mc_eid|ref|ref_src|si|origin)$",
                                re.IGNORECASE)  # origin=rss: uutisbottien RSS-linkit
GIF_PALVELUT = ("tenor.com", "klipy.com", "giphy.com")  # Blueskyn GIF-valitsin tallentaa GIFin linkkinä


def normalisoi_linkki(uri: str) -> str | None:
    """Sama kohde samaksi merkkijonoksi: skeema, www., seurantaparametrit, ankkuri ja loppukauttaviiva pois."""
    try:
        o = urlsplit(uri.strip())
    except ValueError:
        return None
    if o.scheme not in ("http", "https") or not o.hostname:
        return None
    host = o.hostname.lower().removeprefix("www.")
    if host.endswith(GIF_PALVELUT):
        return None
    kysely = urlencode([(k, v) for k, v in parse_qsl(o.query, keep_blank_values=True)
                        if not SEURANTAPARAMETRIT.match(k)])
    return host + o.path.rstrip("/") + (f"?{kysely}" if kysely else "")


def linkit(rec: dict) -> list[str]:
    """Ulkoiset linkit tietueen facets-linkeistä ja embedistä (teksti on lyhennetty, siksi ei siitä)."""
    uris = [f.get("uri", "") for facet in rec.get("facets") or [] for f in facet.get("features") or []
            if f.get("$type") == "app.bsky.richtext.facet#link"]
    embed = rec.get("embed") or {}
    for e in (embed, embed.get("media") or {}):
        if (e.get("external") or {}).get("uri"):
            uris.append(e["external"]["uri"])
    return sorted({n for u in uris if (n := normalisoi_linkki(u))})


def kasittele_era(buf: list[dict], kooste: Kooste | None) -> list[dict]:
    """Kielentunnistus erälle. Suomenkieliset koosteeseen (ennen syötteen suodattimia), alkuperäiset ehdokkaiksi."""
    uudet = []
    for b, ok in zip(buf, on_suomea_erä([b["text"] for b in buf])):
        if not ok:
            continue
        if kooste is not None:
            kooste.lisaa(b["time_us"], b["did"], b["vastaus"], b["linkit"])
        if not b["vastaus"] and kelpaa_tekstina(b["text"]):
            uudet.append({"uri": b["uri"], "did": b["did"], "time_us": b["time_us"], "linkit": b["linkit"]})
    return uudet


async def keraa(cursor: int, tip_us: int, max_min: float, kooste: Kooste | None = None) -> tuple[list[dict], int]:
    """Toistaa Jetstreamin cursorista ajon alkuhetkeen. Palauttaa uudet ehdokkaat ja käsitellyn kursorin."""
    uudet, buf = [], []
    kasitelty = cursor
    alku = time.time()
    tapahtumia = 0
    epaonnistuneet = 0
    viimeisin = cursor

    def flush():
        nonlocal kasitelty
        uudet.extend(kasittele_era(buf, kooste))
        buf.clear()
        kasitelty = viimeisin

    while True:
        try:
            async with websockets.connect(f"{JETSTREAM}&cursor={kasitelty}", max_size=None,
                                          open_timeout=30, ping_interval=None) as ws:
                async for raw in ws:
                    m = json.loads(raw)
                    tapahtumia += 1
                    t = m["time_us"]
                    if t >= tip_us or time.time() - alku > max_min * 60:
                        raise StopAsyncIteration
                    if t <= kasitelty:  # kursorin tapahtuma on jo käsitelty edellisellä yhteydellä tai ajolla
                        continue
                    if m.get("kind") == "commit":
                        cm = m["commit"]
                        rec = cm.get("record") or {}
                        if cm.get("operation") == "create":
                            buf.append({"uri": f"at://{m['did']}/app.bsky.feed.post/{cm['rkey']}",
                                        "did": m["did"], "time_us": t, "vastaus": "reply" in rec,
                                        "text": rec.get("text", ""),
                                        "linkit": linkit(rec)})
                    viimeisin = t
                    if len(buf) >= 5000:
                        flush()
                        epaonnistuneet = 0
            raise OSError("palvelin sulki yhteyden")
        except StopAsyncIteration:
            flush()
            break
        except (websockets.ConnectionClosed, OSError, asyncio.TimeoutError) as e:
            flush()
            epaonnistuneet += 1
            loki(f"  yhteys katkesi ({e!r}), jatketaan kursorista {kasitelty}")
            if epaonnistuneet > 5:
                break
            await asyncio.sleep(2)
    loki(f"  keruu: {tapahtumia} tapahtumaa, {len(uudet)} uutta ehdokasta, {(time.time() - alku) / 60:.1f} min")
    return uudet, kasitelty


# --- API ---

def lainaus(p: dict) -> dict | None:
    """Lainattu postaus getPosts-vastauksesta (recordWithMedia-upotuksessa yhtä tasoa syvemmällä)."""
    r = (p.get("embed") or {}).get("record") or {}
    r = r.get("record", r)
    return r if isinstance(r.get("value"), dict) else None


def aiheteksti(p: dict) -> str:
    """Postauksen teksti, linkkikortti ja lainattu postaus. Ei tallenneta."""
    osat = [p["record"].get("text", "")]
    embed = p.get("embed") or {}
    for e in (embed, embed.get("media") or {}):
        if kortti := e.get("external"):
            osat.append(f"{kortti.get('title', '')} {kortti.get('description', '')[:150]}")
    osat.append(((lainaus(p) or {}).get("value") or {}).get("text", ""))
    return " ".join(osat)


def get(method: str, params: list[tuple[str, str]]) -> dict:
    req = urllib.request.Request(f"{API}{method}?{urllib.parse.urlencode(params)}", headers={"User-Agent": UA})
    for yritys in range(5):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            loki(f"  {method} virhe {e!r}, yritys {yritys + 1}")
            time.sleep(2 ** yritys)
    raise RuntimeError(f"{method} epäonnistui")


def hae_postaukset(uris: list[str]) -> dict[str, dict]:
    tulos = {}
    for i in range(0, len(uris), 25):
        for p in get("app.bsky.feed.getPosts", [("uris", u) for u in uris[i:i + 25]])["posts"]:
            tulos[p["uri"]] = {"likes": p.get("likeCount", 0), "labels": [l["val"] for l in p.get("labels", [])],
                               "teksti": aiheteksti(p), "lainauksen_linkit": linkit((lainaus(p) or {}).get("value") or {})}
    return tulos


def hae_profiilit(dids: list[str]) -> dict[str, dict]:
    tulos = {}
    for i in range(0, len(dids), 25):
        for p in get("app.bsky.actor.getProfiles", [("actors", d) for d in dids[i:i + 25]])["profiles"]:
            tulos[p["did"]] = {"followers": p.get("followersCount", 0),
                               "labels": [l["val"] for l in p.get("labels", [])]}
    return tulos


def hae_estolista() -> set[str]:
    dids, cursor = set(), None
    while True:
        params = [("list", ESTOLISTA), ("limit", "100")] + ([("cursor", cursor)] if cursor else [])
        r = get("app.bsky.graph.getList", params)
        dids |= {i["subject"]["did"] for i in r.get("items", [])}
        cursor = r.get("cursor")
        if not cursor or not r.get("items"):
            return dids


# --- pisteytys ---

def pisteet(likes: int, followers: int, ika_h: float, eksponentti: float = SEURAAJAEKSPONENTTI) -> float:
    return likes / (followers + SEURAAJATASOITUS) ** eksponentti / (ika_h + 2) ** PAINOVOIMA


def jarjesta(ehdokkaat: list[dict], postit: dict, profiilit: dict, estetyt: set[str], nyt_us: int,
             altistus: dict[str, int] | None = None, eksponentti: float = SEURAAJAEKSPONENTTI,
             tililta: int = 1, tau: float = ALTISTUS_TAU) -> list[dict]:
    altistus = altistus or {}
    tulos = []
    nahdyt_linkit = set()
    for e in sorted(ehdokkaat, key=lambda x: x["time_us"]):  # vanhin ensin: linkin ensimmäinen jakaja saa kunnian
        p, a = postit.get(e["uri"]), profiilit.get(e["did"])
        if p is None or a is None or e["did"] in estetyt:
            continue
        if p["likes"] < MIN_TYKKAYKSET or HUONOT_LABELIT & set(p["labels"] + a["labels"]):
            continue
        omat = set(e.get("linkit", []))
        if omat & nahdyt_linkit:
            continue
        nahdyt_linkit |= omat
        ika_h = (nyt_us - e["time_us"]) / 3600e6
        tulos.append({**e, "likes": p["likes"], "followers": a["followers"],
                      "pisteet": pisteet(p["likes"], a["followers"], ika_h, eksponentti)
                      * math.exp(-altistus.get(e["uri"], 0) / tau)})
    tulos.sort(key=lambda x: x["pisteet"], reverse=True)
    tilit = Counter()
    lista = []
    for x in tulos:  # tililtä parhaat postaukset
        if tilit[x["did"]] < tililta:
            tilit[x["did"]] += 1
            lista.append(x)
    return lista[:LISTAN_PITUUS]


def paivita_altistus(altistus: dict[str, int], lista: list[dict], ehdokkaat: list[dict]) -> dict[str, int]:
    """ADR-004: ensimmäisellä sivulla olevien n kasvaa yhdellä, ikkunasta pudonneet karsitaan."""
    uudet = dict(altistus)
    for x in lista[:SIVU]:
        uudet[x["uri"]] = uudet.get(x["uri"], 0) + 1
    mukana = {e["uri"] for e in ehdokkaat}
    return {u: n for u, n in uudet.items() if u in mukana}


# --- julkaisu ---

def kirjoita_sivusto(site: Path, lista: list[dict], meta: dict, did: str = SERVICE_DID,
                     endpoint: str = SERVICE_ENDPOINT, feed_uri: str = FEED_URI) -> None:
    (site / ".well-known").mkdir(parents=True, exist_ok=True)
    (site / "xrpc").mkdir(parents=True, exist_ok=True)
    (site / ".well-known" / "did.json").write_text(json.dumps({
        "@context": ["https://www.w3.org/ns/did/v1"], "id": did,
        "service": [{"id": "#bsky_fg", "type": "BskyFeedGenerator", "serviceEndpoint": endpoint}],
    }), encoding="utf-8")
    (site / "xrpc" / "app.bsky.feed.describeFeedGenerator").write_text(json.dumps({
        "did": did, "feeds": [{"uri": feed_uri}]}), encoding="utf-8")
    (site / "xrpc" / "app.bsky.feed.getFeedSkeleton").write_text(json.dumps({
        "feed": [{"post": x["uri"]} for x in lista[:SIVU]]}), encoding="utf-8")
    (site / "tila.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    (site / "_headers").write_text(
        "/xrpc/*\n  Content-Type: application/json; charset=utf-8\n  Access-Control-Allow-Origin: *\n",
        encoding="utf-8")


def kirjoita_listat(listat: Path, lista: list[dict], nyt_us: int) -> None:
    """ADR-005: koko lista sivutusta varten. Vanhat listat säilyvät, jotta selaus jatkuu julkaisun yli."""
    listat.mkdir(parents=True, exist_ok=True)
    ajo = f"{datetime.fromtimestamp(nyt_us / 1e6, timezone.utc):%Y%m%d%H%M}"
    sisalto = json.dumps({"ajo": ajo, "feed": [x["uri"] for x in lista]})
    (listat / f"{ajo}.json").write_text(sisalto, encoding="utf-8")
    (listat / "uusin.json").write_text(sisalto, encoding="utf-8")
    for vanha in sorted(listat.glob("[0-9]*.json"))[:-LISTOJA]:
        vanha.unlink()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tila", type=Path, default=JUURI / "data" / "tila.json")
    ap.add_argument("--site", type=Path, default=JUURI / "site")
    ap.add_argument("--site-rento", type=Path, help="syötteen Suhteellisen rennot hakemisto")
    ap.add_argument("--data", type=Path, help="data-haaran hakemisto analytiikkakoosteille (ADR-003)")
    ap.add_argument("--max-min", type=float, default=40, help="keruun aikakatto minuutteina")
    args = ap.parse_args()

    nyt_us = int(time.time() * 1e6)
    raja_us = nyt_us - int(IKKUNA_H * 3600e6)
    tila = json.loads(args.tila.read_text(encoding="utf-8")) if args.tila.exists() else {}
    cursor = max(tila.get("cursor") or 0, raja_us)
    loki(f"keruu {datetime.fromtimestamp(cursor / 1e6, timezone.utc):%Y-%m-%d %H:%M} UTC alkaen")

    alku_us = cursor
    kooste = Kooste(tila, loki) if args.data else None
    uudet, cursor = asyncio.run(keraa(cursor, nyt_us, args.max_min, kooste))
    nahdyt = set()
    ehdokkaat = []
    for e in tila.get("ehdokkaat", []) + uudet:
        if e["time_us"] >= raja_us and e["uri"] not in nahdyt:
            nahdyt.add(e["uri"])
            ehdokkaat.append(e)
    args.tila.parent.mkdir(parents=True, exist_ok=True)
    kooste_tila = {}
    if kooste is not None:
        try:
            rivit = kooste.rivit(alku_us, cursor)
            kirjoita(rivit, args.data)
            kooste_tila = kooste.tila()
            loki(f"kooste: {len(rivit)} riviä")
        except Exception as e:  # noqa: BLE001  ADR-003: koosteen virhe ei kaada syötettä
            loki(f"kooste epäonnistui: {e!r}")
    altistus = tila.get("altistus", {})
    altistus_rento = tila.get("altistus_rento", {})
    uusi_tila = {"cursor": cursor, "ehdokkaat": ehdokkaat, **kooste_tila, "altistus": altistus,
                 "altistus_rento": altistus_rento}
    args.tila.write_text(json.dumps(uusi_tila), encoding="utf-8")
    loki(f"ehdokkaita {len(ehdokkaat)}, tila tallennettu")

    try:
        postit = hae_postaukset([e["uri"] for e in ehdokkaat])
        profiilit = hae_profiilit(sorted({e["did"] for e in ehdokkaat}))
        estetyt = hae_estolista()
    except RuntimeError as e:
        sys.exit(f"API-haku epäonnistui, site/ jää ennalleen: {e}")
    lista = jarjesta(ehdokkaat, postit, profiilit, estetyt, nyt_us, altistus)

    meta = {"ajettu": datetime.fromtimestamp(nyt_us / 1e6, timezone.utc).isoformat(timespec="seconds"),
            "kursori": datetime.fromtimestamp(cursor / 1e6, timezone.utc).isoformat(timespec="seconds"),
            "ehdokkaita": len(ehdokkaat), "listalla": len(lista), "estolistalla": len(estetyt)}
    kirjoita_sivusto(args.site, lista, meta)
    kirjoita_listat(args.tila.parent / "listat", lista, nyt_us)
    uusi_tila["altistus"] = paivita_altistus(altistus, lista, ehdokkaat)
    args.tila.write_text(json.dumps(uusi_tila), encoding="utf-8")
    loki(json.dumps(meta, ensure_ascii=False))
    for x in lista[:10]:
        loki(f"  {x['likes']:4d} {x['followers']:6d} {(nyt_us - x['time_us']) / 3600e6:5.1f} h  {x['uri']}")

    if args.site_rento:
        try:
            sys.path.append(str(JUURI / "suhteellisen-rennot"))
            import rento
            uusi_tila["altistus_rento"] = rento.julkaise(ehdokkaat, postit, profiilit, estetyt, nyt_us, altistus_rento,
                                                         args.site_rento, args.tila.parent / "listat-rento", meta)
            args.tila.write_text(json.dumps(uusi_tila), encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            loki(f"rento epäonnistui, edellinen lista jää voimaan: {e!r}")


if __name__ == "__main__":
    main()
