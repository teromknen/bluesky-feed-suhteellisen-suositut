"""Avoin kohta 4: hyväksyykö AppView staattisen getFeedSkeleton-vastauksen.

Vaiheet (aja järjestyksessä):
  uv run scripts/koe_skeleton.py tarkista   # tunnukset löytyvät, kirjautuminen toimii
  uv run scripts/koe_skeleton.py sivusto    # generoi site/ (did.json, skeleton, describe)
  uv run scripts/koe_skeleton.py deploy     # wrangler pages deploy
  uv run scripts/koe_skeleton.py tietue     # putRecord app.bsky.feed.generator
  uv run scripts/koe_skeleton.py testaa     # getFeedGenerator + getFeed AppView'n kautta
  uv run scripts/koe_skeleton.py poista     # deleteRecord, toimii vain testisyötteelle
  uv run scripts/koe_skeleton.py pituus     # skeletoniin 300 postausta (data/viritys.json), sitten deploy
  uv run scripts/koe_skeleton.py pituustesti  # getFeed eri limit-arvoilla

Testisyöte sivutukselle (ADR-005): oma tietue ja oma did.json, pyynnöt sivutusprojektiin.
  uv run scripts/koe_skeleton.py <vaihe> testi   # sivusto, deploy, tietue, testaa, selaa, poista
  uv run scripts/koe_skeleton.py selaa           # koko syöte cursor kerrallaan AppView'n kautta

Tunnukset:
  C:/Tools/.secrets/bluesky-feed.env             BLUESKY_HANDLE, BLUESKY_APP_PASSWORD
  C:/Tools/.secrets/bluesky-feed-cloudflare.env  CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID
  C:/Tools/.secrets/bluesky-syotteet-cloudflare.env  samat, syötteiden oma tili (ADR-005)
"""

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

JUURI = Path(__file__).resolve().parent.parent
SITE = JUURI / "site"
DATA = JUURI / "data" / "fi-posts.jsonl"

PAGES_PROJEKTI = "suhteellisen-suositut"
HOST = f"{PAGES_PROJEKTI}.pages.dev"
SERVICE_DID = f"did:web:{HOST}"
RKEY = "suhteellisen-suositut"
PDS = "https://bsky.social"

BSKY_ENV = Path("C:/Tools/.secrets/bluesky-feed.env")
CF_ENV = Path("C:/Tools/.secrets/bluesky-feed-cloudflare.env")
CF_SYOTTEET_ENV = Path("C:/Tools/.secrets/bluesky-syotteet-cloudflare.env")
SIVUTUS = "https://suhteellisen-suositut-sivut.pages.dev"
TUOTANTO_RKEY = RKEY


def testisyote() -> None:
    """Vaihtaa kohteen testisyötteeksi, jotta mikään vaihe ei koske tuotantoon."""
    global SITE, PAGES_PROJEKTI, HOST, SERVICE_DID, RKEY, CF_ENV
    SITE = JUURI / "data" / "site-testi"
    PAGES_PROJEKTI = "suhteellisen-suositut-testi"
    HOST = f"{PAGES_PROJEKTI}.pages.dev"
    SERVICE_DID = f"did:web:{HOST}"
    RKEY = "sivutus-testi"
    CF_ENV = CF_SYOTTEET_ENV


def on_testi() -> bool:
    return RKEY != TUOTANTO_RKEY


def lue_env(polku: Path, avaimet: list[str]) -> dict[str, str]:
    if not polku.exists():
        sys.exit(f"Puuttuu: {polku}")
    arvot = {}
    for rivi in polku.read_text(encoding="utf-8").splitlines():
        rivi = rivi.strip()
        if rivi and not rivi.startswith("#") and "=" in rivi:
            k, v = rivi.split("=", 1)
            arvot[k.strip()] = v.strip().strip('"').strip("'")
    for k in avaimet:
        pituus = len(arvot.get(k, ""))
        print(f"  {polku.name}: {k} pituus {pituus}")
        if pituus == 0:
            sys.exit(f"Tyhjä arvo: {k}")
    return arvot


def http(metodi: str, url: str, data: dict | None = None, token: str | None = None) -> dict:
    otsakkeet = {"Content-Type": "application/json", "User-Agent": "suhteellisen-suositut/0.1"}
    if token:
        otsakkeet["Authorization"] = f"Bearer {token}"
    runko = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=runko, headers=otsakkeet, method=metodi)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            sisalto = r.read()
            return json.loads(sisalto) if sisalto else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code} {url.split('?')[0]}: {e.read().decode(errors='replace')}")


def kirjaudu() -> tuple[str, str]:
    env = lue_env(BSKY_ENV, ["BLUESKY_HANDLE", "BLUESKY_APP_PASSWORD"])
    s = http("POST", f"{PDS}/xrpc/com.atproto.server.createSession",
             {"identifier": env["BLUESKY_HANDLE"], "password": env["BLUESKY_APP_PASSWORD"]})
    print(f"  kirjautunut: {s['handle']} ({s['did']})")
    return s["did"], s["accessJwt"]


def feed_uri(did: str) -> str:
    return f"at://{did}/app.bsky.feed.generator/{RKEY}"


def tarkista() -> None:
    kirjaudu()
    lue_env(CF_ENV, ["CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID"])


def sivusto() -> None:
    if on_testi():
        (SITE / ".well-known").mkdir(parents=True, exist_ok=True)
        (SITE / ".well-known" / "did.json").write_text(json.dumps({
            "@context": ["https://www.w3.org/ns/did/v1"], "id": SERVICE_DID,
            "service": [{"id": "#bsky_fg", "type": "BskyFeedGenerator", "serviceEndpoint": SIVUTUS}],
        }), encoding="utf-8")
        print(f"  testisyötteen did.json generoitu: {SERVICE_DID} -> {SIVUTUS}")
        return
    did, _ = kirjaudu()
    postit = []
    for r in DATA.read_text(encoding="utf-8").splitlines():
        try:
            postit.append(json.loads(r))
        except json.JSONDecodeError:
            pass  # keruun katkaisema rivi
    alkup = [p for p in postit if not p["reply"]]
    # Kolme viimeisintä alkuperäistä: tunnistaa syötteestä helposti.
    valitut = alkup[-3:]
    (SITE / ".well-known").mkdir(parents=True, exist_ok=True)
    (SITE / "xrpc").mkdir(parents=True, exist_ok=True)
    (SITE / ".well-known" / "did.json").write_text(json.dumps({
        "@context": ["https://www.w3.org/ns/did/v1"],
        "id": SERVICE_DID,
        "service": [{"id": "#bsky_fg", "type": "BskyFeedGenerator",
                     "serviceEndpoint": f"https://{HOST}"}],
    }, indent=2), encoding="utf-8")
    (SITE / "xrpc" / "app.bsky.feed.getFeedSkeleton").write_text(json.dumps({
        "feed": [{"post": p["uri"]} for p in valitut],
    }, indent=2), encoding="utf-8")
    (SITE / "xrpc" / "app.bsky.feed.describeFeedGenerator").write_text(json.dumps({
        "did": SERVICE_DID, "feeds": [{"uri": feed_uri(did)}],
    }, indent=2), encoding="utf-8")
    (SITE / "_headers").write_text(
        "/xrpc/*\n  Content-Type: application/json; charset=utf-8\n"
        "  Access-Control-Allow-Origin: *\n", encoding="utf-8")
    print(f"  site/ generoitu, skeletonissa {len(valitut)} postausta:")
    for p in valitut:
        print(f"    {p['uri']}")


def deploy() -> None:
    env = lue_env(CF_ENV, ["CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID"])
    npx = shutil.which("npx")
    if not npx:
        sys.exit("npx puuttuu")
    ymp = {**os.environ,
           "CLOUDFLARE_API_TOKEN": env["CLOUDFLARE_API_TOKEN"],
           "CLOUDFLARE_ACCOUNT_ID": env["CLOUDFLARE_ACCOUNT_ID"]}
    luo = subprocess.run([npx, "--yes", "wrangler@latest", "pages", "project", "create",
                          PAGES_PROJEKTI, "--production-branch", "main", "--force"],
                         env=ymp, capture_output=True, text=True)
    print("  project create:", "ok" if luo.returncode == 0 else luo.stderr.strip()[-300:])
    tulos = subprocess.run([npx, "--yes", "wrangler@latest", "pages", "deploy", str(SITE),
                            "--project-name", PAGES_PROJEKTI, "--branch", "main",
                            "--commit-dirty=true", "--force"], env=ymp)
    if tulos.returncode != 0:
        sys.exit("deploy epäonnistui")
    for polku in [".well-known/did.json"] + ([] if on_testi() else [
            "xrpc/app.bsky.feed.getFeedSkeleton?feed=x&limit=30", "xrpc/app.bsky.feed.describeFeedGenerator"]):
        req = urllib.request.Request(f"https://{HOST}/{polku}", headers={"User-Agent": "suhteellisen-suositut/0.1"})
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"  {r.status} {r.headers.get('Content-Type')} /{polku}")


def tietue() -> None:
    did, token = kirjaudu()
    r = http("POST", f"{PDS}/xrpc/com.atproto.repo.putRecord", {
        "repo": did, "collection": "app.bsky.feed.generator", "rkey": RKEY,
        "record": {
            "$type": "app.bsky.feed.generator",
            "did": SERVICE_DID,
            "displayName": "Sivutustesti" if on_testi() else "Suhteellisen suositut",
            "description": "Väliaikainen testi." if on_testi() else
            "Suomenkieliset postaukset, jotka ovat suosittuja suhteessa postaajan seuraajamäärään. Päivittyy tunnin välein.",
            "createdAt": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        },
    }, token)
    print(f"  julkaistu: {r['uri']}")


def testaa() -> None:
    did, token = kirjaudu()
    uri = urllib.parse.quote(feed_uri(did), safe="")
    g = http("GET", f"{PDS}/xrpc/app.bsky.feed.getFeedGenerator?feed={uri}", token=token)
    print(f"  isOnline={g.get('isOnline')} isValid={g.get('isValid')}")
    f = http("GET", f"{PDS}/xrpc/app.bsky.feed.getFeed?feed={uri}&limit=30", token=token)
    print(f"  getFeed: {len(f.get('feed', []))} postausta, cursor={f.get('cursor')!r}")
    for item in f.get("feed", []):
        print(f"    {item['post']['uri']}")


def pituus() -> None:
    """Mittaus 8: katkaiseeko AppView pitkän staattisen skeletonin limitiin vai hylkääkö sen."""
    rivit = [r for r in json.loads((JUURI / "data" / "viritys.json").read_text(encoding="utf-8"))
             if r.get("likes", 0) >= 5]
    rivit.sort(key=lambda r: r["likes"] / max(r["author"]["followers"], 1), reverse=True)
    (SITE / "xrpc" / "app.bsky.feed.getFeedSkeleton").write_text(json.dumps({
        "feed": [{"post": r["uri"]} for r in rivit[:300]],
    }), encoding="utf-8")
    print(f"  skeletonissa {min(300, len(rivit))} postausta")


def pituustesti() -> None:
    did, token = kirjaudu()
    uri = urllib.parse.quote(feed_uri(did), safe="")
    for limit in (30, 100):
        f = http("GET", f"{PDS}/xrpc/app.bsky.feed.getFeed?feed={uri}&limit={limit}", token=token)
        print(f"  limit={limit}: {len(f.get('feed', []))} postausta, cursor={f.get('cursor')!r}")


def selaa() -> None:
    """ADR-005: koko syöte cursor kerrallaan. Kertoo toistot, puuttuvat ja hitaimman pyynnön."""
    did, token = kirjaudu()
    uri = urllib.parse.quote(feed_uri(did), safe="")
    with urllib.request.urlopen(urllib.request.Request(
            f"{SIVUTUS}/listat/uusin.json", headers={"User-Agent": "suhteellisen-suositut/0.1"}), timeout=30) as r:
        lista = json.load(r)["feed"]
    nahdyt, ajat, cursor = [], [], None
    while True:
        alku = time.time()
        f = http("GET", f"{PDS}/xrpc/app.bsky.feed.getFeed?feed={uri}&limit=30"
                 + (f"&cursor={urllib.parse.quote(cursor)}" if cursor else ""), token=token)
        ajat.append(time.time() - alku)
        nahdyt += [i["post"]["uri"] for i in f.get("feed", [])]
        print(f"  {len(f.get('feed', []))} postausta, {ajat[-1]:.2f} s, cursor={f.get('cursor')!r}")
        cursor = f.get("cursor")
        if not cursor:
            break
    print(f"  listalla {len(lista)}, näkyi {len(nahdyt)}, toistoja {len(nahdyt) - len(set(nahdyt))}, "
          f"listan ulkopuolelta {len(set(nahdyt) - set(lista))}, hitain {max(ajat):.2f} s")


def poista() -> None:
    if not on_testi():
        sys.exit("Tämä poistaisi tuotantosyötteen tietueen. Testisyöte: koe_skeleton.py poista testi")
    did, token = kirjaudu()
    http("POST", f"{PDS}/xrpc/com.atproto.repo.deleteRecord",
         {"repo": did, "collection": "app.bsky.feed.generator", "rkey": RKEY}, token)
    print(f"  poistettu: {feed_uri(did)}")


if __name__ == "__main__":
    vaiheet = {f.__name__: f for f in [tarkista, sivusto, deploy, tietue, testaa, selaa, poista, pituus,
                                       pituustesti]}
    if len(sys.argv) not in (2, 3) or sys.argv[1] not in vaiheet or sys.argv[2:] not in ([], ["testi"]):
        sys.exit(f"Käyttö: koe_skeleton.py {{{'|'.join(vaiheet)}}} [testi]")
    if sys.argv[2:]:
        testisyote()
    vaiheet[sys.argv[1]]()
