import pytest

from kieli import on_suomea, on_suomea_erä

# Tapaukset mittausdatasta 2026-12-10, 2026-12-13 ja 2026-12-28, ks. ADR-001 Verification.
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
    # koko tekstinä suomea ≥ 0,98, osissa ei
    ("Sardi mein nahana 5 minute ka kaam hai. Baqi 55 minute himmat jama karne ke.", False),
    ("Fortnite Collabs I wanna see:\n\nSonic Wave 2\nMega Man Wave 2\nFNAF Wave 2\nHazbin Wave 2\nHelluva Boss\n"
     "Sailor Moon", False),
    # suomea, osissa matala varmuus (0,4–0,5)
    ("Tää on kova!\n\nPutin sanoi, et he mokasi. (Tai sit on vuosisadan bluffaus).", True),
    ("Air fryerin testaan ensi kertaa. Lihapullaperunat tulossa.", True),
]


@pytest.mark.parametrize("text,odotettu", TAPAUKSET)
def test_on_suomea(text, odotettu):
    assert on_suomea(text) is odotettu


def test_erä_vastaa_yksittäistä():
    assert on_suomea_erä([t for t, _ in TAPAUKSET]) == [o for _, o in TAPAUKSET]
