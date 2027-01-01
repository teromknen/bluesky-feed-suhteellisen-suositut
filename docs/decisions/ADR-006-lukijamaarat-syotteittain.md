---
status: accepted
date: 2027-01-01
decision-makers: ylläpitäjä
consulted: Claude (selvitys)
informed: "-"
---

# Sivutusfunktio laskee syötteen päivittäiset lukijat D1-tietokantaan

## Context and Problem Statement

Ylläpitäjä haluaa tietää, montako eri käyttäjää kullakin syötteellä on päivässä. Luvun pitää olla vain suuntaa antava, eikä lukijoista haluta tietää muuta.

Bluesky ei kerro lukua syötteen tekijälle. Jokainen syötteen pyyntö kulkee kuitenkin sivutusfunktion läpi ([ADR-005](ADR-005-sivutus-uudella-cloudflare-tililla.md)), ja kirjautuneen lukijan pyynnössä on `Authorization`-otsake, jonka `iss`-kenttä on lukijan DID-tunniste ([getFeed.ts](https://github.com/bluesky-social/atproto/blob/83c6d6c/packages/bsky/src/api/app/bsky/feed/getFeed.ts)). ADR-005 rajasi otsakkeen lukemisen ja tietokannan pois, joten laskenta vaatii uuden päätöksen.

Kaikki pyynnöt eivät tule katsojilta. Blueskyn puhelinsovellus lataa etusivulla myös näkyvän syötteen viereiset syötteet valmiiksi ([FeedPage.tsx](https://github.com/bluesky-social/social-app/blob/f48f479098a5b3d0c9d038343a30c838c7feedcd/src/view/com/feeds/FeedPage.tsx), `shouldPrefetch`). Uusia postauksia se kysyy vain näkyvissä olevaan syötteeseen, minuutin välein ja arvolla `limit=1`.

Missä ja miten eri käyttäjät lasketaan?

## Decision Drivers

Vahvistettu 2027-01-01, tärkein ensin:

1. **Ylläpito.** Vähän osia, ei säännöllisiä käsitöitä, helppo poistaa.
2. **Syötteen häiriöttömyys.** Laskennan vika ei katkaise eikä hidasta syötettä.
3. **Yksityisyys.** Lukijoista ei kerätä muuta kuin laskentaan tarvittava. Tunnisteen tai sen yksisuuntaisen tiivisteen tallennus on hyväksyttävää.

Reunaehto: hinta 0 € ([suunnitelma](../suunnitelma.md)).

## Considered Options

- A: tiiviste lukijan tunnisteesta D1-tietokantaan
- B: kuten A, mutta tunniste sellaisenaan
- C: kuten A, mutta tiiviste päivittäin vaihtuvalla avaimella
- D: lokerolaskenta D1:ssä, ei lukijakohtaista riviä
- E: Workers KV tai Analytics Engine D1:n sijaan
- F: arvio Cloudflaren pyyntömääristä, ei omaa laskentaa

## Decision Outcome

Valitaan A. Siinä on yksi taulu ja yksi kirjoituskysely, ei avainta eikä arviointikaavaa (ajuri 1). Kirjoitus tehdään vastauksen jälkeen, joten sen hitaus tai virhe ei näy lukijalle (ajuri 2). Tiiviste vaatii yhden rivin enemmän kuin tunniste sellaisenaan, eikä kantaan synny selväkielistä listaa lukijoista (ajuri 3).

Lukuja on kaksi:

- **ladanneet:** eri käyttäjät, joiden sovellus haki syötteen. Mukana ovat myös viereisen syötteen esilataukset, joten luku on todellista katsojamäärää suurempi.
- **katsoneet:** näistä ne, joiden sovellus kysyi uusia postauksia (`limit=1`) tai haki seuraavan sivun (`cursor`). Alle minuutin vilkaisu voi jäädä pois.

### Rajaukset

- Ei käyntikertoja, kellonaikoja, selauksen pituutta, kieltä eikä laitetta.
- Ei lukijoiden seurantaa päivästä toiseen. Tiivisteessä on mukana päivä ja syöte, joten saman lukijan tiiviste on joka päivä eri.
- Pyynnön allekirjoitusta ei tarkisteta. Se vaatisi ulkoisen haun jokaisesta uudesta lukijasta. Lukua voi siis paisuttaa tekaistuilla pyynnöillä, mikä hyväksytään suuntaa antavassa luvussa.
- Kirjautumattomia ei lasketa, eikä syötettä rajata kirjautuneille.

### Consequences

- Hyvä: laskennan saa pois päältä poistamalla tietokantasidoksen projektin asetuksista. Koodiin ei tarvitse koskea.
- Hyvä: uusi syöte käyttää samaa tietokantaa ja samaa funktiota.
- Huono: tiiviste on henkilötietoa. Bluesky-tunnisteet ovat julkisia, joten tietokantaan pääsevä voi laskea tietyn tilin tiivisteen ja tarkistaa, onko se päivän taulussa.
- Huono: rivit poistetaan, kun päivän luku on haettu, mutta D1 säilyttää palautuspisteet [7 päivää](https://developers.cloudflare.com/d1/reference/time-travel/). Dokumentaatio ei kerro tapaa kytkeä niitä pois.
- Huono: jos haku lakkaa toimimasta, tiivisteet jäävät kantaan, kunnes haku korjataan.
- Huono: README:n lause "Se ei lue eikä tallenna tietoja lukijoista" ei pidä enää paikkaansa, ja se korjataan samassa muutoksessa.
- Neutraali: kun D1:n päiväkiintiö täyttyy, laskenta loppuu siltä päivältä ja luku jää vajaaksi. Syöte toimii normaalisti.

## Implementation Plan

### Affected paths

- [sivutus/_worker.js](../../sivutus/_worker.js): laskenta omaan funktioonsa, kutsu `fetch`-käsittelijästä. Alun kommentti "Ei lue Authorization-otsaketta" korvataan viittauksella tähän päätökseen.
- [tests/sivutus.test.mjs](../../tests/sivutus.test.mjs): uudet testit.
- uusi `sivutus/lukijat.sql`: taulun luonti.
- uusi [scripts/lukijat_kayttoon.py](../../scripts/lukijat_kayttoon.py): luo tietokannan, antaa tunnukset haulle ja lisää sidoksen ja muuttujan. Ajetaan kerran käsin.
- [README.md](../../README.md): laskennasta kertova lause. Syötteen kuvaus ja CHANGELOG eivät muutu.
- [ADR-005](ADR-005-sivutus-uudella-cloudflare-tililla.md): päivätty huomautus, että tämä päätös kumoaa rajauksen "ei tietokantaa, ei Authorization-otsaketta" laskennan osalta. Muut rajaukset jäävät voimaan.

Ei uusia riippuvuuksia. Tuntiajo ja `_routes.json` eivät muutu.

### Tietokanta

Yksi D1-tietokanta `syotteet-lukijat` syötteiden omalla Cloudflare-tilillä, yhteinen kaikille syötteille.

```sql
CREATE TABLE lukijat (
  paiva  TEXT NOT NULL,     -- Suomen päivä, 2027-01-10
  syote  TEXT NOT NULL,     -- suhteellisen-suositut
  lukija TEXT NOT NULL,     -- tiiviste
  katsoi INTEGER NOT NULL,  -- 0 = vain ladannut, 1 = katsonut
  PRIMARY KEY (paiva, syote, lukija)
) WITHOUT ROWID;
```

Kirjoitus, joka muuttaa riviä enintään kahdesti päivässä lukijaa kohti:

```sql
INSERT INTO lukijat VALUES (?, ?, ?, ?)
ON CONFLICT DO UPDATE SET katsoi = 1 WHERE katsoi < excluded.katsoi;
```

### Funktio

- Pages-projektin asetuksiin lisätään D1-sidos `LUKIJAT` ja muuttuja `SYOTE` (syötteen tunnus, `suhteellisen-suositut`). Jos jompikumpi puuttuu, mitään ei lasketa. Koodiin ei tule syötekohtaisia arvoja.
- Asetukset tehdään projektille, ei `wrangler`-asetustiedostoon. Repon juuressa oleva tiedosto koskisi myös vanhan projektin julkaisua.
- Pyyntö lasketaan vain, jos `feed`-parametri päättyy merkkijonoon `/app.bsky.feed.generator/<SYOTE>`.
- Tunniste: `Authorization: Bearer <jwt>`, jwt:n keskimmäinen osa base64url-purettuna, kenttä `iss`, `#`-merkistä alkava osa pois. Arvon pitää alkaa `did:`. Jos jokin vaihe epäonnistuu, pyyntöä ei lasketa.
- `lukija` = SHA-256 merkkijonosta `<paiva>|<syote>|<did>` heksana (`crypto.subtle.digest`).
- `paiva` = Suomen päivä: `Intl.DateTimeFormat("sv-SE", { timeZone: "Europe/Helsinki" })`.
- `katsoi` = 1, jos pyynnössä on `cursor` tai `limit` on 1, muuten 0.
- Kirjoitus kutsulla `ctx.waitUntil(...)`, ja kaikki laskennan virheet otetaan kiinni. Vastaus ei odota laskentaa.

**Patterns to avoid:** älä kirjaa tunnistetta tai otsaketta lokiin, älä tee laskennasta ehtoa vastaukselle, älä lisää julkista osoitetta lukujen lukemiseen.

### Lukujen haku

Erillinen analytiikkaprojekti hakee luvut kerran päivässä D1:n REST-rajapinnasta omalla tunnuksellaan (oikeus vain D1: Edit, vain syötteiden tili). Lukuja ei kirjoiteta tähän repoon, koska se on julkinen.

1. Lue päättyneet päivät: `SELECT paiva, syote, COUNT(*) AS ladanneet, SUM(katsoi) AS katsoneet FROM lukijat WHERE paiva < <kuluva Suomen päivä> GROUP BY paiva, syote`.
2. Lisää rivit projektin omaan tiedostoon ja tallenna se versionhallintaan. Päivä ja syöte, jotka ovat jo tiedostossa, ohitetaan.
3. Poista haettujen päivien rivit vasta, kun tallennus on onnistunut.

Rivin muoto: `{"tyyppi": "lukijat", "paiva": "2027-01-10", "syote": "suhteellisen-suositut", "ladanneet": 240, "katsoneet": 130}`. Puuttuva päivä on aukko, ei nolla.

Väliin jäänyt haku ei hukkaa lukuja, koska rivit odottavat seuraavaa hakua.

### Järjestys

1. Tietokanta ja taulu.
2. Koodi, testit ja README tuotantoon. Laskenta ei ole vielä päällä.
3. Sidos ja muuttuja projektin asetuksiin. Laskenta alkaa seuraavasta julkaisusta.
4. Haku analytiikkaprojektiin viimeistään seuraavana päivänä.

**Paluu:** sidos pois asetuksista ja uusi julkaisu. Lopuksi tietokanta poistetaan.

## Verification

Yksikkötestit (`node --test tests/sivutus.test.mjs`):

- [x] Nykyiset testit menevät läpi muuttamatta, kun `LUKIJAT` ja `SYOTE` puuttuvat.
- [x] Sama lukija kahdesti samana päivänä on yksi rivi. Eri päivinä ja eri syötteissä tiiviste on eri.
- [x] `limit=30` ilman cursoria antaa arvon `katsoi` 0, `limit=1` ja `cursor` antavat arvon 1, eikä arvo palaa nollaan.
- [x] Puuttuva tai rikkinäinen otsake ja väärä `feed` eivät kirjoita mitään, ja vastaus on sama kuin ennen.
- [x] Tietokannan virhe ja vastaamaton tietokanta eivät muuta eivätkä viivästytä vastausta.
- [x] Päivä vaihtuu Suomen keskiyöllä, ei UTC-keskiyöllä.

Tuotannossa:

- [ ] Oma käynti sovelluksessa näkyy taulussa yhtenä rivinä, ja yli minuutin katselu muuttaa arvon `katsoi` ykköseksi.
- [ ] Sidos ja muuttuja ovat tallella seuraavan tuntiajon julkaisun jälkeen.
- [ ] Toistuva kirjoitus, joka ei muuta riviä: `meta.rows_written` on kirjattu tähän. Jos se ei ole 0, tarkista kiintiöarvio.
- [ ] `koe_skeleton.py selaa`: hitain sivu on enintään 2 s, kuten ennen laskentaa.
- [ ] Ensimmäisen haun jälkeen päättyneiden päivien rivit ovat poistuneet taulusta.

## Pros and Cons of the Options

Ilmaisrajat on tarkistettu 2027-01-01.

### A: tiiviste D1:ssä

- Hyvä: tarkka määrä eri tunnisteita yhdellä kyselyllä.
- Hyvä: [ilmaisraja](https://developers.cloudflare.com/d1/platform/pricing/) on 100 000 kirjoitettua ja 5 miljoonaa luettua riviä vuorokaudessa. Arvioitu käyttö on noin 7 000 pyyntöä vuorokaudessa (ADR-005) ja enintään kaksi kirjoitusta lukijaa kohti.
- Huono: tiiviste on purettavissa kokeilemalla julkisia tunnisteita.

### B: tunniste sellaisenaan

- Hyvä: yksinkertaisin, yksi rivi koodia vähemmän.
- Huono: kannassa on luettava lista siitä, ketkä syötettä lukevat. Säästö on liian pieni siihen nähden.

### C: tiiviste päivän avaimella

- Hyvä: tiivistettä ei voi purkaa, kun avain on poistettu.
- Huono: avain on luotava, säilytettävä ja poistettava joka päivä.
- Huono: jos avain on D1:ssä, senkin voi palauttaa 7 päivän ajan, joten hyöty tulee viiveellä.

### D: lokerolaskenta

Lukijan tiiviste muutetaan luvuksi 0–1023, ja kantaan jää vain tieto täyttyneistä lokeroista. Määrä arvioidaan kaavalla `−1024 · ln(1 − täydet/1024)`.

- Hyvä: paras yksityisyys, koska samaan lokeroon osuu suuri joukko tilejä. Kirjoitusten määrällä on katto.
- Huono: luku on arvio (virhe noin 2 % 200 lukijalla), ja kaava on selitettävä jokaiselle, joka lukee dataa. Ajurin 3 kannalta A riittää.

### E: Workers KV tai Analytics Engine

- Hyvä: KV-rivit voivat vanhentua itsestään. Analytics Engine ei vaadi taulua.
- Huono (KV): [1 000 kirjoitusta vuorokaudessa](https://developers.cloudflare.com/kv/platform/limits/) kaikille syötteille yhteensä, eikä määrää saa yhdellä kyselyllä.
- Huono (Analytics Engine): jokaisesta pyynnöstä jää rivi aikaleimoineen [kolmeksi kuukaudeksi](https://developers.cloudflare.com/analytics/analytics-engine/limits/), eli enemmän tietoa kuin tarvitaan.

### F: arvio pyyntömääristä

- Hyvä: ei mitään rakennettavaa eikä ylläpidettävää. Ajurin 1 kannalta paras.
- Huono: ei vastaa kysymykseen. Sovellus tekee pyynnön minuutin välein, joten yksi syötettä tunnin auki pitävä näyttää samalta kuin kymmenet vilkaisijat.

## More Information

- 2027-01-01: hyväksytty. Koodi ja testit tehty. Paikallisessa Cloudflare-ajoympäristössä (`wrangler pages dev`) lukijasta syntyi yksi rivi, ja syöte vastasi normaalisti myös silloin, kun taulu puuttui. Laskenta alkaa, kun tietokanta on luotu ja sidos lisätty.
- Kumoaa osan ADR-005:n rajauksista, ks. Affected paths.
- Katsomisen tunnistus perustuu Blueskyn oman sovelluksen toimintaan. Muut sovellukset voivat toimia toisin, ja sovelluksen päivitys voi muuttaa lukua `katsoneet`. `ladanneet` ei riipu tästä.
- Tarkastellaan uudelleen, jos luvut alkavat ohjata päätöksiä (silloin allekirjoitus on tarkistettava) tai laskenta kuluttaa yli puolet D1:n päiväkiintiöstä.
