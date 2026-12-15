import math

from ajo import ALTISTUS_KARKI, jarjesta, kelpaa_tekstina, linkit, normalisoi_linkki, paivita_altistus, pisteet

H = 3600 * 10**6


def ehdokas(n, did="did:a", ika_h=1, linkit=()):
    return {"uri": f"at://{did}/p/{n}", "did": did, "time_us": 100 * H - ika_h * H, "linkit": list(linkit)}


def test_samalla_suhteella_pieni_tili_voittaa():
    assert pisteet(5, 200, 3) > pisteet(30, 1200, 3)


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
    assert not kelpaa_tekstina("haluan tuntea vetovoiman #nylons #horny #kinksky")
    assert not kelpaa_tekstina("#cum")
    assert not kelpaa_tekstina("taidetta #furrynsfw")             # osa tagista
    assert kelpaa_tekstina("Temp: -6,1 C #CumulusMX")             # tarkka, ei alkuosuma
    assert kelpaa_tekstina("#gay #pride Helsinki")                # yleissana ei ole listalla
    assert kelpaa_tekstina("hevostalli #horse #bed #fat")
    assert kelpaa_tekstina("lounas #foodporn")                    # porn vain tarkkana
    assert not kelpaa_tekstina("#porn")


def test_linkin_normalisointi():
    assert normalisoi_linkki("https://www.Yle.fi/a/74-123/?utm_source=bsky#x") == "yle.fi/a/74-123"
    assert normalisoi_linkki("http://yle.fi/a/74-123") == "yle.fi/a/74-123"
    assert normalisoi_linkki("https://youtube.com/watch?v=abc&si=xyz") == "youtube.com/watch?v=abc"
    assert normalisoi_linkki("mailto:a@b.fi") is None
    assert normalisoi_linkki("https://yle.fi/a/74-1?origin=rss") == "yle.fi/a/74-1"
    assert normalisoi_linkki("https://www.hs.fi/art-1.html?giftLinkToken=a.b") == "hs.fi/art-1.html"
    assert normalisoi_linkki("https://suomenkuvalehti.fi/x?mi=1&shared=2-3") == "suomenkuvalehti.fi/x"
    assert normalisoi_linkki("https://youtu.be/abc?is=xyz") == "youtu.be/abc"
    assert normalisoi_linkki("https://a.fi/lehti?page=1") != normalisoi_linkki("https://a.fi/lehti?page=2")
    assert normalisoi_linkki("https://static.klipy.com/ii/x.gif?hh=1") is None
    assert normalisoi_linkki("https://media.tenor.com/x.gif") is None


def test_linkit_tietueesta():
    rec = {"facets": [{"features": [{"$type": "app.bsky.richtext.facet#link", "uri": "https://a.fi/x"}]},
                      {"features": [{"$type": "app.bsky.richtext.facet#tag", "tag": "t"}]}],
           "embed": {"$type": "app.bsky.embed.external", "external": {"uri": "https://www.a.fi/x/"}}}
    assert linkit(rec) == ["a.fi/x"]
    rec = {"embed": {"$type": "app.bsky.embed.recordWithMedia", "media": {"external": {"uri": "https://b.fi"}}}}
    assert linkit(rec) == ["b.fi"]
    assert linkit({"text": "ei linkkiä"}) == []


def profiilit(*dids):
    return {d: {"followers": 100, "labels": []} for d in dids}


def test_sama_linkki_vain_vanhimmalta_rajan_ylittaneelta():
    botti = ehdokas(1, did="did:botti", ika_h=3, linkit=["yle.fi/x"])
    a = ehdokas(2, did="did:a", ika_h=2, linkit=["yle.fi/x"])
    b = ehdokas(3, did="did:b", ika_h=1, linkit=["yle.fi/x", "c.fi"])
    postit = {botti["uri"]: {"likes": 1, "labels": []},   # alle rajan, ei estä
              a["uri"]: {"likes": 6, "labels": []},
              b["uri"]: {"likes": 50, "labels": []}}
    lista = jarjesta([b, a, botti], postit, profiilit("did:botti", "did:a", "did:b"), set(), 100 * H)
    assert [x["uri"] for x in lista] == [a["uri"]]


def test_tililta_vain_paras():
    e = [ehdokas(1, ika_h=1), ehdokas(2, ika_h=1), ehdokas(3, did="did:b", ika_h=1)]
    postit = {e[0]["uri"]: {"likes": 10, "labels": []}, e[1]["uri"]: {"likes": 20, "labels": []},
              e[2]["uri"]: {"likes": 5, "labels": []}}
    lista = jarjesta(e, postit, profiilit("did:a", "did:b"), set(), 100 * H)
    assert [x["uri"] for x in lista] == [e[1]["uri"], e[2]["uri"]]


def test_vanha_ehdokas_ilman_linkkikenttaa():
    e = ehdokas(1)
    del e["linkit"]
    assert len(jarjesta([e], {e["uri"]: {"likes": 5, "labels": []}}, profiilit("did:a"), set(), 100 * H)) == 1


def test_altistus_pudottaa_kauemmin_nakyneen():
    a, b = ehdokas(1, did="did:a"), ehdokas(2, did="did:b")
    postit = {a["uri"]: {"likes": 10, "labels": []}, b["uri"]: {"likes": 10, "labels": []}}
    lista = jarjesta([a, b], postit, profiilit("did:a", "did:b"), set(), 100 * H, {a["uri"]: 2})
    assert [x["uri"] for x in lista] == [b["uri"], a["uri"]]


def test_altistuskerroin():
    a = ehdokas(1)
    postit = {a["uri"]: {"likes": 10, "labels": []}}
    perus = jarjesta([a], postit, profiilit("did:a"), set(), 100 * H)[0]["pisteet"]
    vaimennettu = jarjesta([a], postit, profiilit("did:a"), set(), 100 * H, {a["uri"]: 3})[0]["pisteet"]
    assert math.isclose(vaimennettu, perus * math.exp(-1))


def test_ilman_altistusta_kuten_ennen():
    a = ehdokas(1)
    postit = {a["uri"]: {"likes": 10, "labels": []}}
    assert jarjesta([a], postit, profiilit("did:a"), set(), 100 * H)[0]["pisteet"] == pisteet(10, 100, 1)


def test_altistus_kasvaa_vain_karjessa_ja_karsitaan():
    e = [ehdokas(i, did=f"did:{i}") for i in range(ALTISTUS_KARKI + 2)]
    lista = [{"uri": x["uri"]} for x in e]
    tulos = paivita_altistus({e[0]["uri"]: 2, "at://did:vanha/p/0": 5}, lista, e)
    assert tulos[e[0]["uri"]] == 3
    assert all(tulos[x["uri"]] == 1 for x in e[1:ALTISTUS_KARKI])
    assert e[ALTISTUS_KARKI]["uri"] not in tulos
    assert "at://did:vanha/p/0" not in tulos
