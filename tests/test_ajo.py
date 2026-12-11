from ajo import jarjesta, kelpaa_tekstina, pisteet

H = 3600 * 10**6


def ehdokas(n, did="did:a", ika_h=1):
    return {"uri": f"at://{did}/p/{n}", "did": did, "time_us": 100 * H - ika_h * H}


def test_pienen_ja_ison_tilin_sama_suhde_on_tasoissa():
    assert pisteet(5, 200, 3) == pisteet(30, 1200, 3)


def test_painovoima_pudottaa_vanhan():
    assert pisteet(10, 100, 1) > pisteet(10, 100, 10)


def test_nolla_seuraajaa_ei_kaadu():
    assert pisteet(5, 0, 1) > 0


def test_suodattimet():
    e = [ehdokas(1), ehdokas(2), ehdokas(3), ehdokas(4, did="did:estetty"), ehdokas(5)]
    postit = {e[0]["uri"]: {"likes": 10, "labels": []},
              e[1]["uri"]: {"likes": 4, "labels": []},           # alle rajan
              e[2]["uri"]: {"likes": 10, "labels": ["porn"]},    # label
              e[3]["uri"]: {"likes": 10, "labels": []}}          # estolistalla; e[4] poistettu
    profiilit = {"did:a": {"followers": 100, "labels": []}, "did:estetty": {"followers": 100, "labels": []}}
    lista = jarjesta(e, postit, profiilit, {"did:estetty"}, 100 * H)
    assert [x["uri"] for x in lista] == [e[0]["uri"]]


def test_hashtagit():
    assert not kelpaa_tekstina("kuva #NSFW")
    assert kelpaa_tekstina("tavallinen postaus #politiikka")
