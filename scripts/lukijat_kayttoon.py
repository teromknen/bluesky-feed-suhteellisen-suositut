"""Ottaa lukijoiden laskennan käyttöön syötteiden Cloudflare-tilillä (ADR-006).

Kysyy D1-tunnuksen, luo tietokannan ja taulun, antaa haun tunnukset hakurepolle ja käynnistää
sen ajastuksen. Viimeisenä lisää sidoksen ja muuttujan Pages-projektiin: laskenta alkaa
seuraavasta julkaisusta. Voi ajaa uudelleen. Tulostaa tunnuksen pituuden, ei arvoa.

  uv run scripts/lukijat_kayttoon.py --hakurepo <omistaja>/<repo>
"""
import argparse
import getpass
import json
import subprocess
import sys
import urllib.error
import urllib.request

from koe_skeleton import CF_ENV, CF_SYOTTEET_ENV, JUURI, lue_env

TIETOKANTA = "syotteet-lukijat"
PROJEKTI = "suhteellisen-suositut-sivut"
SYOTE = "suhteellisen-suositut"
OMAT = ("d1_databases", "env_vars")


def cf(metodi: str, tili: str, polku: str, tunnus: str, data: dict | None = None):
    req = urllib.request.Request(
        f"https://api.cloudflare.com/client/v4/accounts/{tili}/{polku}", method=metodi,
        data=None if data is None else json.dumps(data).encode(),
        headers={"Authorization": f"Bearer {tunnus}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)["result"]
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{metodi} {polku}: HTTP {e.code} {e.read().decode(errors='replace')[:300]}") from None


def paasee(tili: str, tunnus: str) -> bool:
    try:
        cf("GET", tili, "d1/database", tunnus)
        return True
    except RuntimeError:
        return False


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--hakurepo", required=True)
    hakurepo = ap.parse_args().hakurepo

    muut = lue_env(CF_ENV, ["CLOUDFLARE_ACCOUNT_ID"])["CLOUDFLARE_ACCOUNT_ID"]
    env = lue_env(CF_SYOTTEET_ENV, ["CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID"])
    tili, julkaisu = env["CLOUDFLARE_ACCOUNT_ID"], env["CLOUDFLARE_API_TOKEN"]

    tunnus = getpass.getpass("D1-tunnus (ei näy ruudulla): ").strip()
    print(f"  pituus {len(tunnus)}")
    if not tunnus:
        sys.exit("Tunnus on tyhjä. Mitään ei muutettu.")
    if not paasee(tili, tunnus):
        sys.exit("Tunnus ei pääse syötteiden tilin D1:een. Mitään ei muutettu.")
    if paasee(muut, tunnus):
        sys.exit("Tunnus pääsee myös muiden palveluiden tilille. Rajaa se syötteiden tiliin. Mitään ei muutettu.")

    kannat = [k for k in cf("GET", tili, f"d1/database?name={TIETOKANTA}", tunnus) if k["name"] == TIETOKANTA]
    kanta = (kannat or [cf("POST", tili, "d1/database", tunnus, {"name": TIETOKANTA})])[0]["uuid"]
    sql = (JUURI / "sivutus" / "lukijat.sql").read_text(encoding="utf-8")
    cf("POST", tili, f"d1/database/{kanta}/query", tunnus, {"sql": sql})
    print(f"  tietokanta {TIETOKANTA} ja taulu valmiina")

    for nimi, arvo in [("CLOUDFLARE_D1_TOKEN", tunnus), ("CLOUDFLARE_ACCOUNT_ID", tili), ("D1_DATABASE_ID", kanta)]:
        subprocess.run(["gh", "secret", "set", nimi, "-R", hakurepo], input=arvo, text=True, check=True)
    subprocess.run(["gh", "workflow", "enable", "lukijat.yml", "-R", hakurepo], check=True)
    subprocess.run(["gh", "workflow", "run", "lukijat.yml", "-R", hakurepo], check=True)
    print("  haku käytössä, ensimmäinen ajo käynnistetty")

    projekti = f"pages/projects/{PROJEKTI}"
    ennen = cf("GET", tili, projekti, julkaisu)["deployment_configs"]["production"]
    cf("PATCH", tili, projekti, julkaisu, {"deployment_configs": {"production": {
        "d1_databases": {"LUKIJAT": {"id": kanta}},
        "env_vars": {"SYOTE": {"type": "plain_text", "value": SYOTE}}}}})
    jalkeen = cf("GET", tili, projekti, julkaisu)["deployment_configs"]["production"]
    if "LUKIJAT" not in (jalkeen.get("d1_databases") or {}) or "SYOTE" not in (jalkeen.get("env_vars") or {}):
        sys.exit("Sidos tai muuttuja ei tallentunut Pages-projektiin.")
    muuttuneet = [k for k in ennen.keys() | jalkeen.keys() if k not in OMAT and ennen.get(k) != jalkeen.get(k)]
    if muuttuneet:
        sys.exit(f"Huom: myös muita asetuksia muuttui, tarkista ne: {muuttuneet}")
    print("Valmis. Laskenta alkaa seuraavasta julkaisusta.")


if __name__ == "__main__":
    main()
