---
status: accepted
date: 2026-12-12
decision-makers: ylläpitäjä
consulted: Claude (mittaukset ja simulaatiot)
informed: "-"
---

# Kärjessä näkyneen postauksen pisteet vaimenevat altistuksen mukaan

## Context and Problem Statement

Mittari on `likes / followers^1,3 / (T + 2)^1,5` ([suunnitelma](../suunnitelma.md#mittari), [scripts/ajo.py](../../scripts/ajo.py)). Osa postauksista pysyy listan kärjessä tuntikausia. Tuntisimulaatiossa (2026-12-12, 9 ajoa, 8 h) kymmenen postausta oli top 10:ssä vähintään 4 ajoa ja pisimmät 9 ajoa, eli koko simuloidun jakson.

Kellujia on kahta tyyppiä, ja ne jakautuivat noin puoliksi:

1. **Isojen jakajien nostamat.** 42–74 tykkäystä, ja 4–10 yli 1 000 seuraajan tiliä on uudelleenpostannut postauksen. Tykkäykset tulevat jakajan yleisöltä, mutta nimittäjänä on kirjoittajan oma seuraajamäärä. Uudelleenpostaus tuo tykkäyksiä tasaisesti tuntien ajan eikä yhtenä piikkinä.
2. **Hyvin pienten tilien postaukset ilman isoja jakajia.** 5–18 tykkäystä ja 48–160 seuraajaa. Pieni nimittäjä pitää pisteet korkeina.

Pisteet laskevat nyt vain iän mukaan, eivät sen mukaan, kauanko postaus on jo ollut näkyvillä. Kärki vaihtuu hitaasti, mikä on ristiriidassa syötteen tarkoituksen kanssa: tarkoitus on tuoda esiin uusia tilejä.

Miten kauan näkyvillä ollut postaus väistyy muiden tieltä?

**Päivitys 2026-12-28:** vaimennus laajennettiin top 10:stä koko listalle, ja τ laskettiin 3:sta 2:een. Alkuperäinen sääntö korjasi kärjen, mutta sijoilla 11–30 postaus sai olla 8–9 ajoa ilman sakkoa. Simulaatiossa vähintään 6 ajoa listalla olleita oli 17 ennen ja 5 jälkeen muutoksen, joka sisälsi myös uuden seuraajapainotuksen ([suunnitelma, mittaus 11](../suunnitelma.md)). Alla oleva teksti kuvaa alkuperäistä päätöstä, ellei kohdassa lue päivitystä.

**Päivitys 2027-01-01:** lista pitenee sivutuksen takia 300 postaukseen ([ADR-005](ADR-005-sivutus-uudella-cloudflare-tililla.md)). Vaimennus koskee yhä vain 30 ensimmäistä, joten ensimmäisen sivun järjestys ei muutu.

## Decision Drivers

Järjestys 2026-12-12:

1. **Tarkoitus:** uusien tilien löytäminen. Kärki kiertää, eikä yksi postaus peitä muita tuntikausia.
2. **Ennustettavuus:** sääntö on selitettävissä syötteen käyttäjälle eikä tee hyppäyksiä.
3. **Ylläpidettävyys:** ei uusia API-kutsuja eikä riippuvuuksia. Muutos rajautuu yhteen kaavaan ja yhteen laskuriin.

## Considered Options

- A: vaimennus altistuksen mukaan, `pisteet · e^(−n/τ)`, τ = 3
- B: kova raja: postaus pois listalta, kun se on ollut top 10:ssä 3 ajoa
- C: altistus vanhentaa: `likes / followers^1,3 / (T + 2 + k·n)^1,5`
- D: suhteen katto: `min(likes / followers^1,3, c) / (T + 2)^1,5`
- E: tykkäysnopeus: viimeisen 2–3 tunnin tykkäykset kumulatiivisten sijaan
- F: tehollinen yleisö: nimittäjään lisätään uudelleenpostaajien seuraajat

n on niiden aiempien ajojen määrä, joissa postaus on ollut top 10:ssä (2026-12-28 alkaen listalla).

## Decision Outcome

Valitaan A, τ = 3 (2026-12-28 alkaen τ = 2 ja koko lista). Se on ainoa vaihtoehto, joka lyhentää kaikkien kellujien aikaa kärjessä tekemättä syötteestä toista. Pisin aika top 10:ssä lyheni 9:stä 6 ajoon, ja eri postauksia oli top 10:ssä 46 eikä 25 (ajuri 1). Sakko riippuu näkyvyydestä eikä iästä, joten se kohtelee vanhaa ja tuoretta kellujaa samoin. Postaus väistyy asteittain eikä katoa kerralla (ajuri 2). Laskuri on tila.json-tiedostossa, eikä uusia API-kutsuja tarvita (ajuri 3).

Kerroin altistuksen mukaan:

| n | 0 | 1 | 2 | 3 | 4 | 6 | 9 |
|---|---|---|---|---|---|---|---|
| e^(−n/3) | 1,00 | 0,72 | 0,51 | 0,37 | 0,26 | 0,14 | 0,05 |

Postaus menettää noin 28 % pisteistään jokaista top 10:ssä vietettyä ajoa kohti. Sijoilla 11–30 olevat postaukset vanhenevat entiseen tahtiin. Jos postauksen peruspisteet ovat kolminkertaiset kymmenenteen sijaan verrattuna, se pysyy kärjessä noin neljä ajoa. Kymmenkertaisilla pisteillä aika on noin seitsemän ajoa, ja käytännössä vähemmän, koska myös peruspisteet laskevat iän myötä.

### Consequences

- Hyvä: kärki kiertää lähes kaksi kertaa nopeammin, ja simulaatiossa top 30:stä 23/30 pysyi ennallaan. Muutos kohdistuu siis kärjen kiertoon eikä listan koostumukseen.
- Hyvä: poikkeuksellisen suosittu postaus saa pysyä kärjessä pidempään kuin tavallinen, mutta ei koko päivää.
- Huono: top 30:n tykkäysmediaani laski simulaatiossa 24:stä 19:ään, koska tilalle nousee vähemmän tykättyjä postauksia.
- Huono: tila.json saa uuden kentän, jonka puuttuminen tai nollautuminen palauttaa vanhan järjestyksen yhdeksi ajoksi. Tämä on haitaton, koska laskuri alkaa vain alusta.
- Neutraali: tämä ei kohdistu nimenomaan isojen jakajien nostamiin postauksiin. Niiden aika kärjessä lyhenee samassa suhteessa kuin muiden kellujien.
- Neutraali: n lasketaan ajoina eikä tunteina. Klo 23:53 julkaistu lista näkyy aamuun asti, mutta yö ei kerrytä altistusta. Yöllä lukijoita on vähän. Jos ajoväli muuttuu ([ADR-002](ADR-002-ajon-kaynnistys-cron-job-org.md)), τ pitää arvioida uudelleen.

## Implementation Plan

- **Affected paths:**
  - [scripts/ajo.py](../../scripts/ajo.py): vakiot, `jarjesta`, `main`.
  - [tests/test_ajo.py](../../tests/test_ajo.py): uudet testit.
  - [docs/suunnitelma.md](../suunnitelma.md): Mittari-osio ja Mitattu-osion kohta 10.
  - [CHANGELOG.md](../../CHANGELOG.md): uusi pääversio, ja aja `uv run scripts/kuvaus.py`.
- **Vakiot:** `ALTISTUS_TAU = 2` (2026-12-28 asti 3). `ALTISTUS_KARKI = 10` poistettu 2026-12-28.
- **Pisteytys:** `jarjesta` saa parametrin `altistus: dict[str, int]` (uri → n, puuttuva = 0) ja kertoo pisteet kertoimella `math.exp(-n / ALTISTUS_TAU)`. Kertoin lasketaan ennen järjestystä ja tilikohtaista karsintaa, jotta tililtä valitaan paras postaus lopullisilla pisteillä.
- **Tila:** `altistus` on tila.json-tiedoston kenttä `{uri: n}`. Se luetaan muiden kenttien kanssa. Kun `lista` on laskettu ja `kirjoita_sivusto` onnistunut, kaikkien listan postausten n kasvaa (2026-12-28 asti vain top 10:n) yhdellä, ja kenttä karsitaan uri-tunnisteisiin, jotka ovat yhä `ehdokkaat`-listalla. Sen jälkeen tila.json kirjoitetaan uudelleen. Ensimmäinen kirjoitus (kursori ja ehdokkaat ennen API-hakua) säilyttää edellisen ajon `altistus`-kentän sellaisenaan.
- **API-virhe:** jos haku epäonnistuu (`sys.exit` ennen julkaisua), altistus ei kasva.
- **Hyväksytty rajoite:** workflow tallentaa tilan ennen Pages-julkaisua ([.github/workflows/tuntiajo.yml](../../.github/workflows/tuntiajo.yml)). Jos pelkkä julkaisu epäonnistuu, altistus on kasvanut yhdellä ajolla, jota käyttäjät eivät nähneet. Vaikutus on yhden ajon sakko, joten järjestystä ei muuteta.
- **Suunnitelman korjaus samassa muutoksessa:** Mittari-osio sanoo G = 1, mutta koodissa on 1,5 (commit 4d8c907, CHANGELOG 2026.4.0). Päivitä kaava muotoon `likes / followers^1,3 / (T + 2)^1,5 · e^(−n/3)`.
- **Patterns to follow:** kommentti `# ADR-004` vakioiden kohdalle, kuten ADR-003:n kohdalla.
- **Patterns to avoid:** älä laske n:ää tunteina. (Kielto kasvattaa n:ää sijoille 11–30 kumottiin 2026-12-28.) Älä poista postausta listalta kovalla rajalla.

### Verification

- [x] Testi: kahdesta muuten samanlaisesta postauksesta se, jonka n on suurempi, sijoittuu alemmas.
- [x] Testi: kun n = 3, pisteet ovat `e^(−1)` kertaa peruspisteet.
- [x] Testi: tila.json ilman `altistus`-kenttää toimii kuten ennen (kaikki n = 0).
- [x] Testi: koko listan n kasvaa, ja ikkunasta pudonneet uri-tunnisteet karsitaan.
- [x] Tuotannossa tila-haaran tila.json sisältää `altistus`-kentän, ja sen koko pysyy ehdokkaiden määrän alapuolella.
- [x] Vuorokauden ajojen jälkeen mikään postaus ei ole ollut top 10:ssä yli noin 6 ajoa. Tarkistettu 2026-12-28: ei täyttynyt, kaksi postausta oli top 10:ssä 7 ja 8 ajoa. Johti päivitykseen.
- [ ] Päivityksen jälkeen vuorokauden ajoista enintään muutama postaus on ollut listalla yli 6 ajoa (`altistus`-arvot tila.json-tiedostossa).

## Pros and Cons of the Options

Luvut ovat simulaatiosta, jonka kuvaus on kohdassa More Information. Sarakkeet: eri postauksia top 10:ssä, pisin aika top 10:ssä ajoina, tykkäysten mediaani top 30:ssä, top 30:stä samoja kuin nykyisellä mittarilla.

| | Eri top 10:ssä | Pisin | Mediaani | Samoja |
|---|---|---|---|---|
| nykyinen | 25 | 9 | 24 | 30 |
| A τ = 3 | 46 | 6 | 19 | 23 |
| A τ = 2 | 54 | 5 | 16 | 19 |
| B 3 ajoa | 40 | 3 | 19 | 16 |
| C k = 2 | 44 | 9 | 21 | 24 |
| C k = 4 | 56 | 7 | 18 | 21 |
| D katto p50 | 42 | 4 | 21 | 20 |
| E 2 h | 35 | 9 | 19 | 19 |

### A: vaimennus

- Hyvä: lyhentää kaikkien kellujien aikaa, ja postaus väistyy asteittain.
- Hyvä: τ = 3 säilyttää top 30:n parhaiten niistä vaihtoehdoista, jotka lyhentävät pisintä aikaa.
- Huono: vaatii tilaa ajojen välillä.

### B: kova raja

- Hyvä: täysin ennustettava, eikä mikään postaus ole kärjessä yli 3 ajoa.
- Huono: postaus on kärjessä täysillä pisteillä ja katoaa sitten kerralla. Se kohtelee poikkeuksellista ja tavallista postausta samoin. Ajuri 2 täyttyy huonosti, koska tulos hyppää.
- Huono: muuttaa top 30:stä lähes puolet.

### C: altistus vanhentaa

- Hyvä: sopii luontevimmin nykyiseen kaavaan, koska sakko on vain uusi aikatermi.
- Huono: tehoaa huonosti juuri pahimpiin kellujiin. Potenssilakimuotoisessa aikavaimennuksessa muutama lisätunti muuttaa 8 tunnin ikäisen postauksen pisteitä vain vähän. Kun k = 2, pisin aika pysyy 9 ajossa.

### D: suhteen katto

- Hyvä: ei tarvitse tilaa.
- Huono: katto p50 on matala. 300 seuraajan tilillä se täyttyy noin 11 tykkäyksellä, jolloin järjestyksen ratkaisee käytännössä ikä. Katto p75 ei lyhentänyt kellumista juuri lainkaan (pisin aika 7 ajoa, ja ≥ 4 ajoa kärjessä olleita oli 10).

### E: tykkäysnopeus

- Huono: ei toimi. Uudelleenpostaus tuo tykkäyksiä tasaisesti tuntien ajan, joten isojen jakajien nostamat postaukset kelluvat edelleen 9 ajoa.

### F: tehollinen yleisö

- Hyvä: korjaa suoraan sen, että jakajien yleisön tykkäykset jaetaan kirjoittajan seuraajamäärällä.
- Huono: kertoimella 0,1–1,0 top 30:stä putosi 11–16 postausta, ja tilalle nousi tuoreita postauksia, joilla oli 5–15 tykkäystä eikä yhtään jakoa. Useimmat jakajat ovat tavallisia 2 000–4 000 seuraajan suomalaisia tilejä, joten myös aitoa leviämistä rangaistaan.
- Huono: syöte lähestyisi ylläpitäjän toista syötettä "Suositut suomeksi" (raakatykkäykset, painovoima 2,7). Top 30:n päällekkäisyys sen sadan kärjen kanssa kasvoi 15:stä 17–18:aan, ja pudonneista postauksista noin puolet ei ollut siellä.
- Huono: noin 100 lisäkutsua (`getRepostedBy`, `getProfiles`) ajoa kohden.

## More Information

- **Simulaatio (2026-12-12):** ehdokkaat ovat tila-haaran tila.json-tiedostosta (noin 2 000 ehdokasta, joista 456 läpäisi suodattimet). Tykkäysten aikaleimat haettiin `app.bsky.feed.getLikes`-kutsulla (`indexedAt`), ja niistä rakennettiin tykkäysmäärät 9 tunneittaiseen ajoon 8 tunnin ajalta. Seuraajamäärät ovat simulointihetken lukuja.
- **Rajoitteet:** tila-haarassa on vain yksi commit, joten historiaa ei ollut. Ensimmäisistä simuloiduista ajoista puuttuvat yli 8 tunnin ikäiset postaukset. Kyse on yhden päivän otoksesta.
- **F:n mittaus:** tehty samana päivänä erikseen yhdellä hetkellä: 100 kärkiehdokasta ja niiden kaikki uudelleenpostaajat.
- **Palataan asiaan,** jos kärki kiertää tuotannossa niin nopeasti, että selvästi suositut postaukset näkyvät vain 1–2 ajoa (kokeile τ = 4), tai jos isojen jakajien nostamat postaukset ovat edelleen ongelma. Silloin F tai sen kevyempi muoto, jossa vaimennetaan vain yli 5 000 seuraajan jakajat, voidaan arvioida uudelleen omana päätöksenään.
