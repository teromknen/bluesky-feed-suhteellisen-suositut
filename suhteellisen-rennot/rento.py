"""Syöte Suhteellisen rennot: samat ehdokkaat kuin ajo.py:ssä, aiheen mukaan rajattuna ja omilla painoilla."""
from pathlib import Path

import ajo

KYNNYS = 0.3  # pienempi karsii enemmän
SEURAAJAEKSPONENTTI = 1.7  # pienempi suosii pieniä tilejä vähemmän
TILILTA = 2  # postauksia enintään tililtä
ALTISTUS_TAU = 1  # pienempi vaihtaa ensimmäistä sivua nopeammin
ESTETYT_DOMAINIT = ("is.fi", "iltalehti.fi", "seiska.fi")

HOST = "suhteellisen-rennot.pages.dev"
SERVICE_DID = f"did:web:{HOST}"
SERVICE_ENDPOINT = f"https://{HOST}"
FEED_URI = "at://did:plc:kngtwmwjqyzzhcjqeftlcbzb/app.bsky.feed.generator/suhteellisen-rennot"


def estetty_linkki(linkit: list[str]) -> bool:
    hostit = {l.split("/", 1)[0].split("?", 1)[0] for l in linkit}
    return any(h == d or h.endswith("." + d) for h in hostit for d in ESTETYT_DOMAINIT)


def rennot(ehdokkaat: list[dict], postit: dict, kovuus) -> list[dict]:
    mukana = [e for e in ehdokkaat if (p := postit.get(e["uri"])) and p["likes"] >= ajo.MIN_TYKKAYKSET
              and not estetty_linkki(e.get("linkit", []) + p["lainauksen_linkit"])]
    arvot = kovuus([postit[e["uri"]]["teksti"] for e in mukana])
    return [e for e, arvo in zip(mukana, arvot, strict=True) if arvo < KYNNYS]


def julkaise(ehdokkaat: list[dict], postit: dict, profiilit: dict, estetyt: set[str], nyt_us: int,
             altistus: dict[str, int], site: Path, listat: Path, meta: dict) -> dict[str, int]:
    """Kirjoittaa rennon listan ja palauttaa sen päivitetyt altistuslaskurit."""
    from aihe import kovuus

    karsitut = rennot(ehdokkaat, postit, kovuus)
    lista = ajo.jarjesta(karsitut, postit, profiilit, estetyt, nyt_us, altistus, SEURAAJAEKSPONENTTI, TILILTA,
                         ALTISTUS_TAU)
    meta = {**meta, "ehdokkaita": len(karsitut), "listalla": len(lista)}
    ajo.kirjoita_listat(listat, lista, nyt_us)
    ajo.kirjoita_sivusto(site, lista, meta, SERVICE_DID, SERVICE_ENDPOINT, FEED_URI)
    ajo.loki(f"rento: ehdokkaita {len(karsitut)}, listalla {len(lista)}")
    return ajo.paivita_altistus(altistus, lista, ehdokkaat)
