"""Kielirajaus: onko postaus suomea.

ADR: docs/decisions/ADR-001-kielirajaus-tekstin-tunnistuksella.md
Tekstistä tunnistettu kieli ratkaisee. Liian lyhyt teksti ei ole suomea (päivitys 2026-12-13).
Koko tekstistä suomeksi tunnistettu tarkistetaan vielä osissa (päivitys 2026-12-28).
"""
import re

from lingua import Language, LanguageDetectorBuilder

KYNNYS = 0.8  # lingua-varmuus suomelle
MIN_PITUUS = 15  # siivotun tekstin vähimmäispituus tunnistukselle
OSIEN_KYNNYS = 0.2  # osien varmuuksien pituuspainotettu keskiarvo
OSAN_MIN_PITUUS = 8

_SIIVOUS = re.compile(r"(https?://\S+|\S+\.\S+/\S*|[#@]\S+)")
_OSARAJA = re.compile(r"[\n.!?:]+")
_detektori = LanguageDetectorBuilder.from_all_languages().with_preloaded_language_models().build()


def siivoa(text: str) -> str:
    return _SIIVOUS.sub("", text).strip()


def osien_varmuus(siivottu: str) -> float:
    """Suomen varmuus riveittäin ja virkkeittäin tunnistettuna, pituudella painotettu keskiarvo.

    Linguan tuntematon kieli (esim. tamili latinalaisin kirjaimin) voi näyttää pitkänä tekstinä suomelta,
    mutta sen osat eivät. Jos yksikään osa ei ole tarpeeksi pitkä, palauttaa 1.
    """
    osat = [o for o in _OSARAJA.split(siivottu) if len(o.strip()) >= OSAN_MIN_PITUUS]
    if not osat:
        return 1.0
    summa = sum(_detektori.compute_language_confidence(o, Language.FINNISH) * len(o) for o in osat)
    return summa / sum(map(len, osat))


def on_suomea(text: str) -> bool:
    s = siivoa(text)
    if len(s) < MIN_PITUUS:
        return False
    return (_detektori.compute_language_confidence(s, Language.FINNISH) >= KYNNYS
            and osien_varmuus(s) >= OSIEN_KYNNYS)


def on_suomea_erä(tekstit: list[str]) -> list[bool]:
    """Sama kuin on_suomea, mutta tunnistus rinnakkain koko erälle."""
    siivotut = [siivoa(t) for t in tekstit]
    tunnistettavat = [s for s in siivotut if len(s) >= MIN_PITUUS]
    varmuudet = iter(_detektori.compute_language_confidence_in_parallel(tunnistettavat, Language.FINNISH))
    return [
        next(varmuudet) >= KYNNYS and osien_varmuus(s) >= OSIEN_KYNNYS if len(s) >= MIN_PITUUS else False
        for s in siivotut
    ]
