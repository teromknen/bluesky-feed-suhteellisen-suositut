---
status: accepted
date: 2027-01-01
decision-makers: ylläpitäjä
consulted: Claude (selvitys)
informed: "-"
---

# Syötteet sivutetaan Pages-funktiolla, joka ajetaan uudella Cloudflare-tilillä

## Context and Problem Statement

Syöte on yksi staattinen tiedosto Cloudflare Pagesissa. Bluesky-sovellus pyytää 30 postausta kerrallaan ja hakee seuraavan sivun vain, jos vastauksessa on `cursor`. AppView (Blueskyn palvelin sovelluksen ja syötteen välissä) leikkaa listan aina alusta ja poistaa cursorin, joka on sama kuin pyynnössä ([getFeed.ts](https://github.com/bluesky-social/atproto/blob/83c6d6c/packages/bsky/src/api/app/bsky/feed/getFeed.ts)). Staattinen tiedosto ei näe kyselyparametreja, joten syöte päättyy 30 postaukseen ([suunnitelma](../suunnitelma.md), mittaus 8).

Ylläpitäjä haluaa, että syötettä voi selata vähintään 200 postausta. Ratkaisun pitää sopia myös tuleviin syötteisiin.

Jonkin on luettava `cursor` ja `limit` jokaisesta pyynnöstä. Missä se tehdään maksutta ja vaarantamatta muita palveluita?

Termit: **Cloudflare-tili** on account, joita yhdellä kirjautumisella voi olla useita. **Identiteetti** on oma tunnus ja maksutapa. Tässä luodaan uusi tili, ei uutta identiteettiä.

## Decision Drivers

Sama järjestys kuin [ADR-002](ADR-002-ajon-kaynnistys-cron-job-org.md):ssa:

1. **Muiden palveluiden ilmaiskiintiöt eivät vaarannu.** Nykyisellä Cloudflare-tilillä on muita tuotantopalveluita, ja funktiopyyntöjen kiintiö (100 000/vrk) on tilikohtainen.
2. **Hinta 0 €**, myös kun syötteitä on useita.
3. **Luotettavuus:** kiintiön täyttyessä syöte lyhenee eikä katkea.
4. **Ylläpito kevyt**, ei valvontaa.

## Considered Options

- A: Pages-funktio uudella Cloudflare-tilillä
- B: Pages-funktio nykyisellä Cloudflare-tilillä
- C: Google Cloud Run nykyisellä identiteetillä
- D: AWS Lambda tai Azure Functions
- E: Vercel tai Netlify
- F: virtuaalikone (Oracle Always Free) tai Render, jota pidetään hereillä
- G: ei muutosta, 30 postausta

## Decision Outcome

Valitaan A, yksi Pages-projekti syötettä kohti. Syötteiden pyynnöt kuluttavat omaa kiintiötään (ajuri 1). Ilmaistilillä ei ole laskutusta (ajuri 2). Kun kiintiö täyttyy, Pages voi ohittaa funktion ja tarjoilla samassa polussa olevan staattisen 30 postauksen listan ([fail open](https://developers.cloudflare.com/pages/functions/routing/)), ja kiintiö nollautuu klo 00 UTC (ajuri 3). Julkaisutapa on sama kuin nyt (ajuri 4).

**Varavaihtoehto on C**, jos syötteiden käyttö ylittää toistuvasti 50 000 pyyntöä vuorokaudessa tai Cloudflare ei hyväksy tiliä. Siirto on `did.json`-tiedoston `serviceEndpoint`-osoitteen vaihto.

Tämä muuttaa suunnitelman johdettua linjausta "tarjoilu on staattinen tiedosto". Reunaehto pysyy: kyselyjen määrä ei vaikuta hintaan. Uutta on, että se voi vaikuttaa listan pituuteen.

### Rajaukset

- Ei personointia, tietokantaa eikä käyttäjätietojen tallennusta. Funktio ei lue eikä kirjaa `Authorization`-otsaketta, jossa on lukijan tunniste.
- Listalle pääsyn ehtoja ei muuteta. Jos ehdot täyttäviä postauksia on alle 200, lista on lyhyempi.
- Ei uutta identiteettiä eikä yhteistä palvelinta kaikille syötteille.

### Consequences

- Hyvä: muiden palveluiden kiintiöihin ei kosketa, eikä laskua voi tulla.
- Hyvä: syötteen osoite ja generator-tietue eivät muutu, joten tykkäysten ja kiinnitysten pitäisi säilyä.
- Hyvä: uusi syöte saa sivutuksen kopioimalla kaksi tiedostoa ja luomalla Pages-projektin samalle tilille.
- Huono: kaikki syötteet jakavat uuden tilin kiintiön. Jos yksi täyttää sen, kaikki lyhenevät 30 postaukseen vuorokauden loppuun.
- Huono: uusi tili ja julkaisutunnus hoidettavaksi.
- Huono: käyttöehdot kieltävät kiintiöiden kiertämisen ([2.2.1 c](https://www.cloudflare.com/terms/)). Cloudflare [tarjoaa lisätilejä](https://developers.cloudflare.com/fundamentals/account/create-account/), ja erillisen palvelun pitäminen omalla tilillä tulkitaan sallituksi. Cloudflaren kantaa ei ole, eikä ole selvitetty, voisiko uuden tilin sulkeminen vaikuttaa saman identiteetin muihin tileihin. Riski hyväksytään.
- Huono: näkyvä määrä on listaa pienempi. AppView jätti mittauksessa 8 sadasta postauksesta 13 näyttämättä.
- Neutraali: Wrangler ohjaa uusia projekteja Workersiin, joten Pages vaatii `--force`-lipun kuten nyt. Workersiin ei siirrytä, koska siellä kiintiön ylitys antaa [virheen 429](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/) eikä staattista listaa.

## Implementation Plan

### Rakenne

- `did.json` jää nykyiseen osoitteeseen `suhteellisen-suositut.pages.dev`. Vain `serviceEndpoint` vaihtuu uuteen projektiin. AppView lukee siitä isäntäosoitteen eikä vaadi sen olevan sama kuin DID:n ([agent.ts](https://github.com/bluesky-social/atproto/blob/83c6d6c/packages/lex/lex-rpc/src/agent.ts)).
- Nykyinen Pages-projekti julkaistaan edelleen joka ajolla. Siinä ei ole funktiota.
- Uuden syötteen `did.json` voi olla suoraan uuden tilin projektissa.

### Affected paths

- uusi `sivutus/_worker.js`: funktio, noin 40 riviä, ei riippuvuuksia, ei syötekohtaisia arvoja.
- uusi `sivutus/_routes.json`: `{"version": 1, "include": ["/xrpc/app.bsky.feed.getFeedSkeleton"], "exclude": []}`. Muut polut ovat staattisia eivätkä kuluta kiintiötä.
- [scripts/ajo.py](../../scripts/ajo.py): `LISTAN_PITUUS = 300`, uusi vakio `SIVU = 30`, listojen kirjoitus, `SERVICE_ENDPOINT` omaksi vakiokseen.
- [.github/workflows/tuntiajo.yml](../../.github/workflows/tuntiajo.yml): `listat/` mukaan `tila`-haaraan ja toinen julkaisuaskel.
- [scripts/koe_skeleton.py](../../scripts/koe_skeleton.py): testisyötteen tunnus parametriksi. Nyt `poista` poistaisi tuotantosyötteen tietueen.
- [ADR-004](ADR-004-altistusvaimennus.md), [suunnitelma](../suunnitelma.md), [README.md](../../README.md), [CHANGELOG.md](../../CHANGELOG.md).
- testit `tests/test_ajo.py` ja uusi `tests/sivutus.test.mjs` (`node --test`).

### Listat

- Ajo kirjoittaa tiedostot `listat/<ajo>.json` ja `listat/uusin.json`, muoto `{"ajo": "202701011253", "feed": ["at://...", ...]}`. `<ajo>` on ajon alkuhetki UTC-aikana, `YYYYMMDDHHMM`.
- 12 uusinta listaa säilytetään `tila`-haarassa, koska julkaisu korvaa koko sivuston. Vanhemmat poistetaan.
- Staattinen `xrpc/app.bsky.feed.getFeedSkeleton` sisältää `SIVU` ensimmäistä postausta ilman cursoria. Se on varalista molemmissa projekteissa.

### Funktio

- `limit`: kokonaisluku 1–100, oletus 50, muut arvot rajataan välille.
- Ilman cursoria luetaan `listat/uusin.json`. Cursor on `<ajo>:<kohta>`, tarkistus `^\d{12}:\d{1,4}$`, ja silloin luetaan `listat/<ajo>.json`. Tiedostot luetaan `env.ASSETS.fetch`-kutsulla.
- Vastaus: `{"feed": [{"post": uri}, ...], "cursor": "<ajo>:<kohta + limit>"}`. Cursor jätetään pois, kun lista loppuu.
- Virheellinen cursor tai poistunut lista: `{"feed": []}`, HTTP 200.
- Jos `listat/uusin.json` puuttuu, palautetaan staattinen varalista.
- Otsakkeet asetetaan koodissa (`Content-Type: application/json; charset=utf-8`, `Access-Control-Allow-Origin: *`), koska `_headers` ei koske funktion vastauksia.

### Altistus (muuttaa ADR-004:ää)

`paivita_altistus` saa vain listan `SIVU` ensimmäistä postausta. Muuten lähes jokainen ehdot täyttävä postaus menettäisi joka ajossa 39 % pisteistään, eikä sakko enää erottelisi nähtyjä. Ensimmäisen sivun järjestys pysyy nykyisenä.

### Julkaisu

- Uusi hakemisto `site-sivutus/`: kopio `site/`-hakemistosta sekä `_worker.js`, `_routes.json` ja `listat/`. Funktio ei saa päätyä `site/`-hakemistoon eikä repon juuren `functions/`-kansioon, koska silloin se julkaistaisiin myös nykyiselle tilille.
- Projekti `suhteellisen-suositut-sivut`. GitHub-salaisuudet `CLOUDFLARE_SYOTTEET_API_TOKEN` (oikeus vain Cloudflare Pages: Edit, vain uusi tili) ja `CLOUDFLARE_SYOTTEET_ACCOUNT_ID`.
- Projektin asetuksista valitaan "Fail open".

### Järjestys

1. Ylläpitäjä luo Cloudflare-tilin ja julkaisutunnuksen. [scripts/tunnukset_sivutus.py](../../scripts/tunnukset_sivutus.py) tarkistaa, että tunnus toimii vain uudella tilillä, ja tallentaa sen.
2. Koodi, testit ja julkaisu uuteen projektiin. `serviceEndpoint` ei vielä muutu.
3. Testisyöte: oma generator-tietue (`sivutus-testi`) ja `did.json` omassa Pages-projektissaan, `serviceEndpoint` uuteen projektiin. Testaa samalla, että osoitteet voivat erota.
4. Kun tarkistuslista on läpi, tuotannon `serviceEndpoint` vaihdetaan. Testisyöte poistetaan.

**Paluu:** `serviceEndpoint` takaisin. Osoitetieto voi olla välimuistissa vuorokauden ([memory-cache.ts](https://github.com/bluesky-social/atproto/blob/83c6d6c/packages/identity/src/did/memory-cache.ts)), joten uusi projekti pidetään toiminnassa sen ajan.

**Patterns to avoid:** älä lisää tietokantaa tai KV:tä, älä hae listoja toisesta palvelusta, älä palauta `limit`-arvoa pidempää sivua (AppView katkaisee sen ja ylimenevät katoavat).

## Verification

Ennen tuotantoa, testisyötteellä:

- [x] Yksikkötestit: sivut peräkkäin antavat koko listan ilman toistoja arvoilla `limit` 1, 10, 30 ja 100, viimeisellä sivulla ei ole cursoria, virheellinen ja vanhentunut cursor antavat tyhjän listan.
- [x] Yksikkötesti: altistus kasvaa vain sijoilla 1–30, ja ensimmäisen sivun järjestys on sama listan pituudella 30 ja 300.
- [x] `getFeed` AppView'n kautta cursor kerrallaan (`koe_skeleton.py selaa testi`): ei toistoja, ja vähintään 85 % listan postauksista palautuu. Tulos: 212/236 (90 %), ei toistoja.
- [x] Uusi julkaisu kesken selauksen: seuraava sivu jatkaa samaa listaa.
- [x] Funktio pois julkaisusta: ensimmäinen sivu näkyy ja selaus päättyy.
- [x] 50 peräkkäistä pyyntöä, kaikki alle 2 s (AppView'n raja on 5 s). Tulos: hitain 1,8 s, keskiarvo 1,2 s.
- [x] Testisyötteen kiinnitys ja tykkäys säilyvät, kun sen `serviceEndpoint` vaihdetaan toiseen osoitteeseen. Tulos: säilyivät, AppView siirtyi uuteen osoitteeseen noin 30 minuutissa.
- [x] Selaus puhelimen sovelluksessa jatkuu 30 postauksen jälkeen.
- [x] "Fail open" on valittuna projektin asetuksissa.

Tuotannossa:

- [ ] Nykyisen tilin funktiopyynnöissä ei näy syötteen projektia (`pagesFunctionsInvocationsAdaptiveGroups` on tyhjä).
- [x] Generator-tietueen tykkäysmäärä on sama ennen ja jälkeen.
- [ ] Uuden tilin pyyntömäärä viikon jälkeen on kirjattu suunnitelmaan.

## Pros and Cons of the Options

Ilmaisrajat on tarkistettu 2027-01-01.

### A: uusi Cloudflare-tili

- Hyvä: oma 100 000 pyynnön vuorokausikiintiö, ei laskutusta, varalista kiintiön täyttyessä.
- Huono: uusi tili ja tunnus, käyttöehtojen tulkinta.

### B: nykyinen Cloudflare-tili

- Hyvä: yksinkertaisin. Muut palvelut käyttävät kiintiöstä nyt noin 2 %.
- Huono: julkinen syöte voisi täyttää kiintiön ja katkaista muiden palveluiden rajapinnat vuorokauden loppuun. Ajuri 1 ei täyty varmasti.

### C: Google Cloud Run

- Hyvä: täysin erillään Cloudflaresta. [2 miljoonaa pyyntöä kuukaudessa](https://cloud.google.com/run/pricing) ja [kulukatto, joka pysäyttää palvelun](https://cloud.google.com/billing/docs/how-to/budgets-spend-caps).
- Huono: kiintiö on yhteinen laskutustilin muiden projektien kanssa. Katto ei toimi heti, ja ylitys laskutetaan. Katon täyttyessä syöte on kokonaan poikki. Käynnistysviive on mittaamatta.

### D: AWS Lambda tai Azure Functions

- Hyvä: Lambdassa miljoona pyyntöä kuukaudessa, sen jälkeen 0,20 dollaria miljoonalta.
- Huono: budjettihälytys ei pysäytä laskua. Azuren uuden mallin ilmaisosuus on 250 000 pyyntöä. C on molempia parempi.

### E: Vercel tai Netlify

- Hyvä: erillään Cloudflaresta, ei laskua.
- Huono: kiintiöt ovat pienempiä (Vercel miljoona pyyntöä kuukaudessa), ja ylitys pysäyttää projektit eikä lyhennä listaa.

### F: virtuaalikone tai Render

- Hyvä: ei pyyntökohtaista kiintiötä, ja täysin erillään Cloudflaresta.
- Hyvä (Oracle): sama kone voisi ajaa myös keruun ja uudet syötteet, jolloin GitHub Actionsia ja cron-job.orgia ei tarvittaisi.
- Huono: yksi kone ilman varalistaa. Jos se jää alas, kaikki syötteet ovat poikki, kunnes joku huomaa sen. Ajuri 3 täyttyy heikommin kuin A:ssa.
- Huono (Oracle): käyttöjärjestelmän päivitykset, palomuuri, varmenne ja isäntänimi hoidettavaksi. Suurimman osan voi automatisoida, mutta ajuri 4 täyttyy heikommin kuin A:ssa.
- Neutraali: uudelleenkäynnistys on lyhyt katko eikä vaikuta valintaan. Render pysyy hereillä ajastetulla kutsulla.
- Neutraali: Oracle voi ottaa [vajaakäyttöisen koneen](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm) pois, mutta vain jos kaikki ehdot täyttyvät 7 päivän ajan. Yhden rikkominen riittää, esimerkiksi A1-koneella yli 20 %:n muistinkäyttö tai ajastettu kuorma.

### G: ei muutosta

- Hyvä: ei ylläpidettävää. Kyselyjen määrällä ei ole rajaa.
- Huono: ei täytä tarvetta selata 200 postausta.

## More Information

- **Muutos 2027-01-01:** [ADR-006](ADR-006-lukijamaarat-syotteittain.md) kumoaa lukijamäärien laskennan osalta rajaukset "ei tietokantaa" ja "ei lue `Authorization`-otsaketta". Muut rajaukset ovat voimassa.
- 2027-01-01: hyväksytty. Koodi ja testit tehty. Paikallisessa Cloudflare-ajoympäristössä (`wrangler pages dev`) oikea 238 postauksen lista palautui kokonaan ja oikeassa järjestyksessä arvoilla `limit` 30 ja 100.
- 2027-01-01 klo 18:28: tuotantosyöte sivuttuu. AppView siirtyi uuteen osoitteeseen noin tunnissa. `koe_skeleton.py selaa`: listalla 234, näkyi 213 (91 %), ei toistoja, hitain sivu 1,8 s.
- Arvio käytöstä: muutaman sadan päivittäisen lukijan syöte tekee noin 7 000 pyyntöä vuorokaudessa (vertailukohtana [22 pyyntöä käyttäjää kohti](https://atproto.com/blog/serving-the-for-you-feed)). Sovellus kysyy näkyvissä olevasta syötteestä uusia postauksia minuutin välein.
- 2027-01-01 aamulla listalle pääsyn ehdot täytti 201 postausta. Hiljaisina tunteina niitä on vähemmän.
- Avoin: dokumentaatio ei kerro, lasketaanko suorat julkaisut Pagesin 500 buildin kuukausirajaan. Nykyinen projekti tekee noin 540 julkaisua kuukaudessa. Jos uusi tili rajoittaa niitä, julkaisutiheyttä lasketaan.
- Tarkastellaan uudelleen, jos käyttö ylittää 50 000 pyyntöä vuorokaudessa, Cloudflare poistaa Pagesin tai Blueskyn sivutus muuttuu.
