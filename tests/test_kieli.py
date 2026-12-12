import pytest

from kieli import on_suomea, on_suomea_erä

# Tapaukset mittausdatasta 2026-12-10 ja 2026-12-13, ks. ADR-001 Verification.
# langs-merkintä ei vaikuta tulokseen, joten se ei ole syöte.
TAPAUKSET = [
    ("Ei vaan te ette näy mulle fiidissä. En tiedä mitä on tapahtunut.", True),
    ("Mistä tuo oikeuskansleri haki tuon määritelmän jääviydelle?", True),
    ("Linja 70 - lähtö 15:50. Eskolantietä pohjoiseen kello 16.37. Ei ylinopeutta.", True),
    ("Europe could not withstand more than a week: Estonia doubts NATO will be ready", False),
    ("Moi!", False),
    ("", False),
    ("😴😴😴😴", False),
    ("#LightAPR #ffxivap", False),
    ("Team sofa!\n\n#LightAPR #Gpose #Gposers #GRSnaps", False),
    ("youtu.be/t2X8K7-4kys?... #Bluesky", False),
]


@pytest.mark.parametrize("text,odotettu", TAPAUKSET)
def test_on_suomea(text, odotettu):
    assert on_suomea(text) is odotettu


def test_erä_vastaa_yksittäistä():
    assert on_suomea_erä([t for t, _ in TAPAUKSET]) == [o for _, o in TAPAUKSET]
