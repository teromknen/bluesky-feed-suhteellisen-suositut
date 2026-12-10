"""Kielirajaus: onko postaus suomea.

ADR: docs/decisions/ADR-001-kielirajaus-tekstin-tunnistuksella.md
Tekstistä tunnistettu kieli ratkaisee; langs == ["fi"] vain liian lyhyille teksteille.
"""
import re

from lingua import Language, LanguageDetectorBuilder

KYNNYS = 0.8  # lingua-varmuus suomelle
MIN_PITUUS = 15  # siivotun tekstin vähimmäispituus tunnistukselle

_SIIVOUS = re.compile(r"(https?://\S+|\S+\.\S+/\S*|[#@]\S+)")
_detektori = LanguageDetectorBuilder.from_all_languages().with_preloaded_language_models().build()


def siivoa(text: str) -> str:
    return _SIIVOUS.sub("", text).strip()


def on_suomea(text: str, langs: list[str] | None) -> bool:
    s = siivoa(text)
    if len(s) < MIN_PITUUS:
        return langs == ["fi"]
    return _detektori.compute_language_confidence(s, Language.FINNISH) >= KYNNYS


def on_suomea_erä(postaukset: list[tuple[str, list[str] | None]]) -> list[bool]:
    """Sama kuin on_suomea, mutta tunnistus rinnakkain koko erälle."""
    siivotut = [siivoa(t) for t, _ in postaukset]
    tunnistettavat = [s for s in siivotut if len(s) >= MIN_PITUUS]
    varmuudet = iter(_detektori.compute_language_confidence_in_parallel(tunnistettavat, Language.FINNISH))
    return [
        next(varmuudet) >= KYNNYS if len(s) >= MIN_PITUUS else langs == ["fi"]
        for s, (_, langs) in zip(siivotut, postaukset)
    ]
