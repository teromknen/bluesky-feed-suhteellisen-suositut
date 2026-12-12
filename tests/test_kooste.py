import json
from datetime import datetime, timezone

import ajo
from kooste import Kooste, kirjoita, suomen_paiva, tiedosto


def us(iso: str) -> int:
    return int(datetime.fromisoformat(iso).replace(tzinfo=timezone.utc).timestamp() * 1e6)


def test_suomen_paiva_talvi_ja_kesa():
    assert suomen_paiva(us("2026-12-12T21:59")) == "2026-12-12"   # UTC+2
    assert suomen_paiva(us("2026-12-12T22:00")) == "2026-12-13"
    assert suomen_paiva(us("2026-07-01T20:59")) == "2026-07-01"   # UTC+3
    assert suomen_paiva(us("2026-07-01T21:00")) == "2026-07-02"
    assert suomen_paiva(us("2026-03-29T00:59")) == "2026-03-29"   # kesäaika alkaa 29.3. klo 01 UTC


def test_tunnit_ja_ajo():
    k = Kooste({})
    k.lisaa(us("2026-12-12T14:10"), "did:a", False, ["yle.fi/a"])
    k.lisaa(us("2026-12-12T14:20"), "did:b", True, [])
    k.lisaa(us("2026-12-12T15:05"), "did:a", True, [])
    rivit = k.rivit(us("2026-12-12T13:53"), us("2026-12-12T15:10"))
    assert rivit == [
        {"tyyppi": "tunti", "tunti": "2026-12-12T14", "postaukset": 1, "vastaukset": 1},
        {"tyyppi": "tunti", "tunti": "2026-12-12T15", "postaukset": 0, "vastaukset": 1},
        {"tyyppi": "ajo", "alku": "2026-12-12T13:53:00+00:00", "loppu": "2026-12-12T15:10:00+00:00"},
    ]


def test_paiva_suljetaan_rajalla_ja_tila_jatkuu():
    k = Kooste({})
    for i in range(6):
        k.lisaa(us("2026-12-12T20:00"), f"did:{i}", i % 2 == 1, ["yle.fi/x", "yle.fi/y?id=1"] + (["pieni.fi/z"] if i < 2 else []))
    k2 = Kooste(json.loads(json.dumps(k.tila())))  # tila.json:n kautta seuraavaan ajoon
    k2.lisaa(us("2026-12-12T21:00"), "did:0", False, [])
    k2.lisaa(us("2026-12-12T22:30"), "did:9", False, [])  # Suomessa jo 13.12.
    paiva = [r for r in k2.rivit(us("2026-12-12T20:53"), us("2026-12-12T22:53")) if r["tyyppi"] == "paiva"]
    assert paiva == [{"tyyppi": "paiva", "paiva": "2026-12-12", "postaajat": 6, "postaajat_alkup": 3,
                      "domainit": {"yle.fi": {"postaukset": 6, "tilit": 6}}}]  # pieni.fi alle 5 tilin
    assert k2.tila()["paiva"] == "2026-12-13" and k2.tila()["postaajat"] == ["did:9"]


def test_koosteen_virhe_ei_esta_ehdokkaita(monkeypatch):
    import kooste

    def rikki(_):
        raise RuntimeError("pakotettu")

    monkeypatch.setattr(ajo, "on_suomea_erä", lambda xs: [True] * len(xs))
    monkeypatch.setattr(kooste, "suomen_paiva", rikki)
    k = Kooste({})
    buf = [{"uri": "at://did:a/p/1", "did": "did:a", "time_us": 1, "vastaus": False, "langs": ["fi"],
            "text": "moi", "linkit": []}]
    assert [u["uri"] for u in ajo.kasittele_era(buf, k)] == ["at://did:a/p/1"]
    assert k.rikki and k.rivit(0, 10) == []


def test_vastaus_vain_koosteeseen(monkeypatch):
    monkeypatch.setattr(ajo, "on_suomea_erä", lambda xs: [True] * len(xs))
    k = Kooste({})
    buf = [{"uri": "at://did:a/p/1", "did": "did:a", "time_us": us("2026-12-12T14:00"), "vastaus": True,
            "langs": ["fi"], "text": "moi", "linkit": []}]
    assert ajo.kasittele_era(buf, k) == []
    assert k.rivit(0, us("2026-12-12T15:00"))[0]["vastaukset"] == 1


def test_tiedostot_ja_ei_tunnisteita(tmp_path):
    k = Kooste({})
    for i in range(5):
        k.lisaa(us("2026-12-12T21:00"), f"did:plc:{i}", False, ["yle.fi/a"])
    k.lisaa(us("2026-12-12T22:30"), "did:plc:x", False, [])
    rivit = k.rivit(us("2026-12-12T20:53"), us("2026-12-12T22:53"))
    assert {tiedosto(r) for r in rivit} == {"2026/2026-12-12.jsonl"}
    kirjoita(rivit, tmp_path)
    sisalto = (tmp_path / "2026" / "2026-12-12.jsonl").read_text(encoding="utf-8")
    assert "did:" not in sisalto and "at://" not in sisalto
    assert '"tyyppi": "paiva"' in sisalto
