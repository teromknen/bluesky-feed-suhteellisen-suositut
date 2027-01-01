"""Tallentaa syötteiden Cloudflare-tilin julkaisutunnuksen (ADR-005).

Kysyy tunnuksen ja tilin ID:n, tarkistaa ne Cloudflaresta ja tallentaa ne paikalliseen
tiedostoon ja GitHub-salaisuuksiin. Tulostaa arvojen pituudet, ei arvoja.

  uv run scripts/tunnukset_sivutus.py
"""
import getpass
import json
import subprocess
import sys
import urllib.error
import urllib.request

from koe_skeleton import CF_ENV, CF_SYOTTEET_ENV, lue_env


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    nykyinen = lue_env(CF_ENV, ["CLOUDFLARE_ACCOUNT_ID"])["CLOUDFLARE_ACCOUNT_ID"]
    print("Liitä arvot. Ne eivät näy ruudulla.")
    tili = getpass.getpass("Uuden tilin Account ID: ").strip()
    tunnus = getpass.getpass("API-tunnus: ").strip()
    print(f"  pituudet: tili {len(tili)}, tunnus {len(tunnus)}")
    if len(tili) != 32 or not tunnus:
        sys.exit("Account ID on 32 merkkiä pitkä eikä tunnus saa olla tyhjä. Mitään ei tallennettu.")
    if tili == nykyinen:
        sys.exit("Tämä on nykyinen tili, ei uusi. Mitään ei tallennettu.")

    def pages(tilin_id: str) -> bool:
        req = urllib.request.Request(f"https://api.cloudflare.com/client/v4/accounts/{tilin_id}/pages/projects",
                                     headers={"Authorization": f"Bearer {tunnus}"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return bool(json.load(r).get("success"))
        except urllib.error.HTTPError:
            return False

    if not pages(tili):
        sys.exit("Tunnus ei pääse uuden tilin Pages-projekteihin. Mitään ei tallennettu.")
    if pages(nykyinen):
        sys.exit("Tunnus pääsee myös nykyiselle tilille. Rajaa se vain uuteen tiliin. Mitään ei tallennettu.")
    print("  tunnus toimii uudella tilillä eikä pääse nykyiselle")

    CF_SYOTTEET_ENV.write_text(f"CLOUDFLARE_API_TOKEN={tunnus}\nCLOUDFLARE_ACCOUNT_ID={tili}\n", encoding="utf-8")
    print(f"  tallennettu: {CF_SYOTTEET_ENV}")
    for nimi, arvo in [("CLOUDFLARE_SYOTTEET_API_TOKEN", tunnus), ("CLOUDFLARE_SYOTTEET_ACCOUNT_ID", tili)]:
        subprocess.run(["gh", "secret", "set", nimi], input=arvo, text=True, check=True)
    print("Valmis.")


if __name__ == "__main__":
    main()
