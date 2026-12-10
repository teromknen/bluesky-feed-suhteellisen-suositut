import pytest

from kieli import on_suomea, on_suomea_erä

# Tapaukset mittausdatasta 2026-12-10, ks. ADR-001 Verification.
TAPAUKSET = [
    ("Ei vaan te ette näy mulle fiidissä. En tiedä mitä on tapahtunut.", ["en"], True),
    ("Mistä tuo oikeuskansleri haki tuon määritelmän jääviydelle?", ["sv"], True),
    ("Linja 70 - lähtö 15:50. Eskolantietä pohjoiseen kello 16.37. Ei ylinopeutta.", None, True),
    ("Europe could not withstand more than a week: Estonia doubts NATO will be ready", ["fi"], False),
    ("Moi!", ["fi"], True),
    ("Moi!", ["en"], False),
    ("Moi!", None, False),
    ("youtu.be/t2X8K7-4kys?... #Bluesky", ["fi"], True),
    ("youtu.be/t2X8K7-4kys?... #Bluesky", ["ja"], False),
]


@pytest.mark.parametrize("text,langs,odotettu", TAPAUKSET)
def test_on_suomea(text, langs, odotettu):
    assert on_suomea(text, langs) is odotettu


def test_erä_vastaa_yksittäistä():
    assert on_suomea_erä([(t, l) for t, l, _ in TAPAUKSET]) == [o for *_, o in TAPAUKSET]
