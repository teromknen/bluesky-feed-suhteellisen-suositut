import pytest

import koe_skeleton


@pytest.fixture
def pyynnot(monkeypatch):
    """Ei verkkoa: kirjautuminen ja HTTP korvataan, pyynnöt kirjataan."""
    lahetetyt = []
    for nimi in ("SITE", "PAGES_PROJEKTI", "HOST", "SERVICE_DID", "RKEY", "CF_ENV"):
        monkeypatch.setattr(koe_skeleton, nimi, getattr(koe_skeleton, nimi))
    monkeypatch.setattr(koe_skeleton, "kirjaudu", lambda: ("did:x", "t"))
    monkeypatch.setattr(koe_skeleton, "http", lambda m, url, data=None, token=None: lahetetyt.append(data) or {})
    return lahetetyt


def test_poista_ei_koske_tuotantoon(pyynnot):
    with pytest.raises(SystemExit):
        koe_skeleton.poista()
    assert pyynnot == []


def test_poista_testisyote(pyynnot):
    koe_skeleton.testisyote()
    koe_skeleton.poista()
    assert [p["rkey"] for p in pyynnot] == ["sivutus-testi"]
