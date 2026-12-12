"""Päivittää syötteen kuvauksen ja aikaleiman "sääntöä tuunattu viimeksi".

Ajetaan käsin vain, kun syötteen sääntö muuttuu merkittävästi (mittari, suodattimet).
Aikaleima on scripts/ajo.py:n viimeisimmän commitin aika koneen paikallisessa ajassa (Suomen aika).
Tietueen muut kentät, myös createdAt, säilyvät.

  uv run scripts/kuvaus.py --kuiva   # näytä teksti, älä julkaise
  uv run scripts/kuvaus.py           # julkaise
"""
import argparse
import subprocess
import sys
from datetime import datetime

from koe_skeleton import JUURI, PDS, RKEY, http, kirjaudu

KUVAUS = ("Suomenkieliset postaukset, jotka ovat suosittuja suhteessa postaajan seuraajamäärään. "
          "Tarkoitus on löytää uusia kiinnostavia tilejä. "
          "Syöte on kehitysvaiheessa ja sen sääntöjä muutetaan. Päivittyy tunnin välein. "
          "Syötteen sääntöä tuunattu viimeksi {aika}")


def saanto_muutettu() -> str:
    iso = subprocess.run(["git", "log", "-1", "--format=%cI", "--", "scripts/ajo.py"], cwd=JUURI,
                         capture_output=True, text=True, check=True).stdout.strip()
    t = datetime.fromisoformat(iso).astimezone()
    return f"{t.day}.{t.month}.{t:%y %H.%M}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kuiva", action="store_true")
    args = ap.parse_args()
    teksti = KUVAUS.format(aika=saanto_muutettu())
    print(f"{len(teksti)} merkkiä: {teksti}")
    if len(teksti) > 300:
        sys.exit("Yli 300 merkkiä")
    if args.kuiva:
        return
    did, token = kirjaudu()
    vanha = http("GET", f"{PDS}/xrpc/com.atproto.repo.getRecord?repo={did}"
                        f"&collection=app.bsky.feed.generator&rkey={RKEY}", token=token)
    r = http("POST", f"{PDS}/xrpc/com.atproto.repo.putRecord", {
        "repo": did, "collection": "app.bsky.feed.generator", "rkey": RKEY,
        "record": {**vanha["value"], "description": teksti}, "swapRecord": vanha["cid"],
    }, token)
    print(f"  julkaistu: {r['uri']}")


if __name__ == "__main__":
    main()
