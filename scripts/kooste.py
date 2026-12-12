"""Analytiikkakoosteet suomenkielisestä virrasta (ADR-003).

Datan muoto: bluesky-fi-analytiikka/docs/datamuoto.md. data-haaraan vain luvut, ei tunnisteita.
Avoimen päivän tunnistejoukot kulkevat tila.json:ssa (avaimet paiva, postaajat, postaajat_alkup, domainit).
Virhe ei saa kaataa syötettä: lisaa() merkitsee koosteen rikkinäiseksi, ja rikkinäinen ajo ei kirjoita rivejä.
"""
import json
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

DOMAIN_MIN_TILIT = 5
TILAN_AVAIMET = ("paiva", "postaajat", "postaajat_alkup", "domainit")


def _utc(time_us: int) -> datetime:
    return datetime.fromtimestamp(time_us / 1e6, timezone.utc)


def _viimeinen_sunnuntai(vuosi: int, kk: int) -> date:
    d = date(vuosi, kk, 31)
    return d - timedelta(days=(d.weekday() + 1) % 7)


def suomen_paiva(time_us: int) -> str:
    """Suomen ajan päivä. EU:n kesäaika: maaliskuun viimeinen su klo 01 UTC – lokakuun viimeinen su klo 01 UTC."""
    t = _utc(time_us)
    alku = datetime.combine(_viimeinen_sunnuntai(t.year, 3), time(1), timezone.utc)
    loppu = datetime.combine(_viimeinen_sunnuntai(t.year, 10), time(1), timezone.utc)
    return (t + timedelta(hours=3 if alku <= t < loppu else 2)).date().isoformat()


class Kooste:
    def __init__(self, tila: dict, loki=print):
        self.loki = loki
        self.rikki = False
        self.tunnit: Counter = Counter()  # (tunti, "postaukset" | "vastaukset") -> n
        self.paivarivit: list[dict] = []
        self.paiva = tila.get("paiva")
        self.postaajat = set(tila.get("postaajat", []))
        self.postaajat_alkup = set(tila.get("postaajat_alkup", []))
        self.domainit = {d: {"tilit": set(v["tilit"]), "postaukset": v["postaukset"]}
                         for d, v in tila.get("domainit", {}).items()}

    def lisaa(self, time_us: int, did: str, vastaus: bool, linkit: list[str]) -> None:
        if self.rikki:
            return
        try:
            paiva = suomen_paiva(time_us)
            if paiva != self.paiva:
                self._sulje_paiva()
                self.paiva = paiva
            self.tunnit[(_utc(time_us).strftime("%Y-%m-%dT%H"), "vastaukset" if vastaus else "postaukset")] += 1
            self.postaajat.add(did)
            if not vastaus:
                self.postaajat_alkup.add(did)
            for d in {l.split("/", 1)[0].split("?", 1)[0] for l in linkit}:
                dom = self.domainit.setdefault(d, {"tilit": set(), "postaukset": 0})
                dom["tilit"].add(did)
                dom["postaukset"] += 1
        except Exception as e:  # noqa: BLE001
            self.rikki = True
            self.loki(f"  kooste rikki, tämän ajon rivit jäävät pois: {e!r}")

    def _sulje_paiva(self) -> None:
        if self.paiva is not None:
            domainit = {d: {"postaukset": v["postaukset"], "tilit": len(v["tilit"])}
                        for d, v in sorted(self.domainit.items()) if len(v["tilit"]) >= DOMAIN_MIN_TILIT}
            self.paivarivit.append({"tyyppi": "paiva", "paiva": self.paiva, "postaajat": len(self.postaajat),
                                    "postaajat_alkup": len(self.postaajat_alkup), "domainit": domainit})
        self.postaajat, self.postaajat_alkup, self.domainit = set(), set(), {}

    def rivit(self, alku_us: int, loppu_us: int) -> list[dict]:
        """Tämän ajon rivit. Rikkinäinen kooste ei tuota mitään, jolloin aukko näkyy kattavuusriveistä."""
        if self.rikki or loppu_us <= alku_us:
            return []
        tunnit = sorted({t for t, _ in self.tunnit})
        return ([{"tyyppi": "tunti", "tunti": t, "postaukset": self.tunnit[(t, "postaukset")],
                  "vastaukset": self.tunnit[(t, "vastaukset")]} for t in tunnit]
                + self.paivarivit
                + [{"tyyppi": "ajo", "alku": _utc(alku_us).isoformat(timespec="seconds"),
                    "loppu": _utc(loppu_us).isoformat(timespec="seconds")}])

    def tila(self) -> dict:
        if self.rikki:
            return {}
        return {"paiva": self.paiva, "postaajat": sorted(self.postaajat),
                "postaajat_alkup": sorted(self.postaajat_alkup),
                "domainit": {d: {"tilit": sorted(v["tilit"]), "postaukset": v["postaukset"]}
                             for d, v in self.domainit.items()}}


def tiedosto(rivi: dict) -> str:
    """Tunti- ja ajorivit UTC-päivän mukaan (ajo alkuhetken), päivärivit Suomen päivän mukaan."""
    pvm = {"tunti": lambda r: r["tunti"][:10], "ajo": lambda r: r["alku"][:10],
           "paiva": lambda r: r["paiva"]}[rivi["tyyppi"]](rivi)
    return f"{pvm[:4]}/{pvm}.jsonl"


def kirjoita(rivit: list[dict], hakemisto: Path) -> None:
    for rivi in rivit:
        polku = hakemisto / tiedosto(rivi)
        polku.parent.mkdir(parents=True, exist_ok=True)
        with polku.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rivi, ensure_ascii=False) + "\n")
