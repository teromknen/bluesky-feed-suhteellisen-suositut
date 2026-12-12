---
status: accepted
date: 2026-12-12
decision-makers: ylläpitäjä
consulted: Claude (selvitys)
informed: "-"
---

# Tuntiajo laskee suomenkielisen Blueskyn koostetilastot ja tallentaa ne datahaaraan

## Context and Problem Statement

Erillinen analytiikkaprojekti seuraa suomenkielisen Bluesky-yhteisön kehitystä: montako postausta, vastausta ja eri postaajaa päivässä, ja mihin domaineihin linkataan. Kyse on kokeilusta. Jos data osoittautuu kiinnostavaksi, laatuvaatimuksia nostetaan ja mittareita lisätään (laskurisummat, teemat).

Tämän syötteen tuntiajo lukee jo koko Jetstream-virran ja tunnistaa suomenkieliset postaukset ([ADR-001](ADR-001-kielirajaus-tekstin-tunnistuksella.md)). Postausten tekstit ovat saatavilla vain keruun hetkellä, eikä niitä tallenneta.

Missä koostetilastot lasketaan ja mihin ne tallennetaan?

## Decision Drivers

Vahvistettu 2026-12-12:

1. **Ylläpito.** Keruu on kevyt ja helppo poistaa, jos kokeilu lopetetaan. Syötteen ajo ei saa monimutkaistua eikä hidastua merkittävästi.

Reunaehdot:

- **Yksityisyys:** ei henkilörekisteriä. Datahaarassa vain koostelukuja, ei tunnisteita, tekstejä eikä postausosoitteita.
- **Hinta 0 €** eikä kilpailua Cloudflare-tilin ilmaiskapasiteetista ([suunnitelma](../suunnitelma.md)).
- **Luotettavuus:** aukot sallitaan, mutta niiden pitää näkyä datassa.

## Considered Options

- A: tuntiajo laskee koosteet, avoimen päivän tunnisteet `tila.json`:ssa, tulokset tämän repon `data`-haaraan
- A2: kuten A, mutta eri postaajat HyperLogLog-luonnoksina tunneittain
- B: tuntiajo pushaa koosteet analytiikkaprojektin private-repoon tokenilla
- C: analytiikkaprojektilla oma kerääjä, ajetaan kerran vuorokaudessa Jetstreamin 36 h replaylla

## Decision Outcome

Valitaan A. Se lisää vähiten osia (ajuri 1): ei uutta riippuvuutta, ei tokenia eikä toista Jetstream-lukijaa, ja keruun voi poistaa poistamalla yhden moduulin ja yhden workflow-askeleen. Luvut ovat tarkkoja.

Yksityisyys: avoimen päivän tilitunnisteet ovat `tila.json`:ssa, joka sisältää jo nyt ehdokkaiden tunnisteet ja linkit ja kirjoitetaan joka ajolla kokonaan uudelleen (`tila`-haara force-pushataan ilman historiaa). Tunnisteita ei siis kerry. Pysyvään `data`-haaraan kirjoitetaan vain luvut.

### Consequences

- Hyvä: analytiikka saa aikasarjan ilman uutta infraa.
- Hyvä: kokeilun lopetus on yksi poistettava moduuli ja workflow-askel, data jää haaraan.
- Huono: vastaukset pitää ajaa kielentunnistuksen läpi, mikä lisää laskentaa. Jos ajoaika kasvaa liikaa, vastaukset tunnistetaan pelkällä `langs`-merkinnällä ja ero kirjataan.
- Huono: kielentunnistuksen muutos syötteessä (ADR-001) katkaisee aikasarjan. Muutos kirjataan analytiikkaprojektiin.
- Neutraali: `data`-haara on julkinen. Se sopii, koska siinä on vain koosteita.

## Implementation Plan

- **Affected paths:**
  - [scripts/ajo.py](../../scripts/ajo.py) `keraa()`: vastaukset jäävät talteen kielentunnistukseen asti. Laskenta erotellaan: alkuperäiset menevät ehdokkaiksi kuten ennen, vastaukset vain koosteeseen. Koosteeseen lasketaan kielentunnistuksen jälkeen, ennen aikuistagisuodatinta ja muita syötteen suodattimia.
  - uusi `scripts/kooste.py`: tunti- ja päiväkoosteiden kerryttäminen ja tiedostoon kirjoitus. Kaikki analytiikka tähän moduuliin, `ajo.py`:hyn vain kutsut.
  - [.github/workflows/tuntiajo.yml](../../.github/workflows/tuntiajo.yml): uusi askel "Tallenna kooste" ennen "Tallenna tila".
  - testit `tests/test_kooste.py`.
- **Tuntikooste:** rivi jokaisesta UTC-tunnin osasta, jonka ajo käsitteli: `{"tyyppi": "tunti", "tunti": "2026-12-12T14", "postaukset": n, "vastaukset": n}`. Ajon raja halkaisee tunnin, joten samalla tunnilla voi olla useita rivejä, jotka summataan. Aika on Jetstreamin `time_us`, ei postauksen `createdAt`.
- **Päiväkooste:** Suomen ajan päivä. `tila.json`:iin avaimet `paiva` (pvm), `postaajat` ja `postaajat_alkup` (tunnistejoukot: kaikki ja vain alkuperäisten postaajat) sekä `domainit` (domain → tunnistejoukko ja postausmäärä). Kun keruu ohittaa päivän rajan, kirjoitetaan `{"tyyppi": "paiva", "paiva": "2026-12-12", "postaajat": n, "postaajat_alkup": n, "domainit": {"yle.fi": {"postaukset": n, "tilit": n}}}`, ja joukot tyhjennetään. Domain mukaan vain, jos `tilit >= 5`. Domain on `normalisoi_linkki()`:n host. Domainit lasketaan alkuperäisistä ja vastauksista.
- **Kattavuus:** ajon rivi kertoo käsitellyn aikavälin: `{"tyyppi": "ajo", "alku": iso, "loppu": iso}`. Tunti, jota mikään ajo ei kattanut, on aukko, ei nolla.
- **Tiedostot:** `data`-haarassa `YYYY/YYYY-MM-DD.jsonl` rivin päivän mukaan (tuntirivit UTC-päivä, päivärivit Suomen päivä). Askel hakee haaran (`git fetch origin data --depth=1`, tai luo sen), lisää rivit ja tekee tavallisen commitin ja pushin, ei force-pushia.
- **Virheet:** koosteen laskennan virhe kirjataan lokiin, eikä se kaada syötteen julkaisua. "Tallenna kooste" -askeleella `continue-on-error: true`. Epäonnistunut push hukkaa sen ajon rivit (aukko näkyy kattavuusriveistä).
- **Patterns to avoid:** ei tunnisteita, postausosoitteita tai tekstejä `data`-haaraan. Ei uusia riippuvuuksia.

### Verification

- [ ] `data`-haaraan syntyy päivätiedosto, jossa on tunti-, ajo- ja vuorokauden vaihteen jälkeen päivärivi.
- [x] `data`-haarassa ei ole merkkijonoa `did:` eikä `at://` (`git grep` haarassa).
- [x] Koosteen laskennan virhe (testissä pakotettu) ei estä `site/`:n kirjoitusta.
- [ ] Ajoaika kasvaa päiväajoissa alle minuutin (`gh run list`, vertailu ennen ja jälkeen).
- [ ] Vuorokauden postausmäärä on samaa kokoluokkaa kuin suunnitelman mittaus 1 (noin 2 900 alkuperäistä, 4 500 vastausta, ja tekstitunnistuksella noin 20 % enemmän).

## Pros and Cons of the Options

### A: datahaara, päivän tunnisteet tilassa

- Hyvä: yksinkertaisin, tarkat luvut, ei tokenia eikä riippuvuutta.
- Huono: tunnisteet ovat julkisessa `tila`-haarassa avoimen päivän ajan. Ne ovat siellä jo nyt ehdokkaiden osalta.

### A2: HyperLogLog

- Hyvä: tunnisteita ei säilytetä missään.
- Huono: oma toteutus tai raskas riippuvuus, 1–3 % virhe, ja domainikohtaiset luonnokset kasvattavat dataa satoihin kilotavuihin päivässä.

### B: push private-repoon

- Hyvä: data ei ole julkista.
- Huono: uusi token ylläpidettäväksi. Koosteissa ei ole salattavaa.

### C: oma kerääjä

- Hyvä: projektit täysin erillään.
- Huono: toinen Jetstream-lukija ja kielentunnistus, private-repon Actions-minuutit rajaavat ajon kerran vuorokaudessa, ja vuorokauden replay on nykyistä ajoa raskaampi.

## More Information

- Analytiikan mittarit ja niiden tarkoitus ovat analytiikkaprojektin suunnitelmassa. Datan muoto on rajapinta: muutos kenttiin tehdään molempiin projekteihin samaan aikaan, ja olemassa olevia kenttiä ei muuteta, vain lisätään.
- Tarkastellaan uudelleen, jos kokeilusta tulee pysyvä: silloin luotettavuus (laskurisummat, ei aukkoja) ja teemaluokittelu omaan ADR:ään.
- **Katko 2026-12-13:** [ADR-001](ADR-001-kielirajaus-tekstin-tunnistuksella.md):n päivitys (vaihtoehto D) poisti `["fi"]`-merkinnän varamenetelmän lyhyiltä teksteiltä. Suomenkielisten postausten määrä laskee noin 16 % (mittaus ADR-001:ssä), ja muutos näkyy koosteissa muutoksen commitin jälkeisestä ajosta alkaen. Consequences-kohdan varasuunnitelma tunnistaa vastaukset pelkällä `langs`-merkinnällä ei ole enää käytettävissä, koska merkintä ei kerro kielestä.
