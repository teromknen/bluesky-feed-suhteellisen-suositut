---
status: accepted
date: 2026-12-12
decision-makers: ylläpitäjä
consulted: Claude (selvitys)
informed: "-"
---

# Tuntiajon käynnistää cron-job.org eikä GitHubin oma ajastin

## Context and Problem Statement

Keruu- ja julkaisuajo ([.github/workflows/tuntiajo.yml](../../.github/workflows/tuntiajo.yml)) on tarkoitus ajaa tunnin välein GitHub Actionsin `schedule`-ajastimella. Ajastin ei ole lauennut kertaakaan 2026-12-11 klo 21:11 (workflow luotu) ja 2026-12-12 klo 10:39 välillä, eli noin 13 ajastettua kohtaa jäi väliin. Käsin käynnistys (`workflow_dispatch`) toimii.

Selvitetty ja kunnossa: workflow on oletushaarassa ja tilassa `active`, cron-lauseke on oikein, repo on julkinen eikä fork, ja Actions on sallittu. Tiedoston muokkaus ja uudelleennimeäminen (uusi workflow-id) eivät auttaneet. Syy on GitHubin päässä eikä selvinnyt. Repo on luotu 2026-12-11.

Syötteellä on käyttäjiä, joten syöte ei voi päivittyä vain käsin.

Mikä käynnistää ajon tunnin välein?

## Decision Drivers

Järjestys 2026-12-12:

1. **Kriittisten projektien ilmaisrajat eivät ole vaarassa.** Samoilla Cloudflare- ja Supabase-tileillä on muita tuotannossa olevia projekteja. Cloudflaren Workers-rajat ovat tilikohtaisia (100 000 pyyntöä vuorokaudessa, 5 ajastinta), ja osa näistä projekteista ajetaan Workereina.
2. **Ilmainen myös, kun Bluesky-feedejä ja -analyysejä tulee useita.**
3. **Luotettavuus:** syötteellä on käyttäjiä. Takuuta ei anneta, mutta päivitys ei saa riippua siitä, onko jokin kone päällä.
4. **Ylläpito kevyt** (reunaehto, [suunnitelma](../suunnitelma.md)).

## Considered Options

- A: cron-job.org kutsuu GitHubin `workflow_dispatch`-rajapintaa
- B: ylläpitäjän kotikoneen Windows Task Scheduler ajaa `gh workflow run`
- C: Cloudflare Workerin Cron Trigger kutsuu `workflow_dispatch`-rajapintaa
- D: Google Cloud Scheduler tai Azure Functions
- E: odotetaan, että GitHubin ajastin alkaa toimia

## Decision Outcome

Valitaan A. Se on ainoa vaihtoehto, joka täyttää kaikki neljä ajuria. Se on täysin erillään Cloudflaresta ja Supabasesta (ajuri 1), ilmainen ja yhdellä tilillä voi ajastaa useita feedejä (ajuri 2), eikä se riipu ylläpitäjän koneesta (ajuri 3). Ylläpitoon (ajuri 4) tulee yksi token, joka uusitaan vanhetessaan.

### Consequences

- Hyvä: syöte päivittyy ilman ylläpitäjän konetta ja koskematta kriittisten projektien kiintiöihin.
- Hyvä: seuraava feed on uusi ajastus samalla tilillä.
- Huono: uusi ulkoinen palvelu ja uusi salaisuus. Token rajataan tähän repoon ja Actions-oikeuteen. Vuotanut token voi käynnistää ja perua ajoja, mutta ei pääse koodiin eikä salaisuuksiin.
- Neutraali: token luotiin ilman vanhenemisaikaa (2026-12-12). Uusimistyötä ei tule, mutta vuotanut token on voimassa, kunnes se poistetaan GitHubista.
- Neutraali: GitHubin oma ajastin poistetaan workflow'sta. Jos se jäisi ja alkaisi toimia, syöte päivittyisi kahdesti tunnissa ja Pages-julkaisuja tulisi kaksinkertaisesti.

## Implementation Plan

- **Affected paths:** [.github/workflows/tuntiajo.yml](../../.github/workflows/tuntiajo.yml): `schedule` pois, `workflow_dispatch` jää. [docs/suunnitelma.md](../suunnitelma.md): arkkitehtuurikaavion käynnistäjä ja Ilmaisuuden rajat -taulukko.
- **Token (GitHub):** Settings → Developer settings → Fine-grained tokens. Repository access: vain `bluesky-feed-suhteellisen-suositut`. Permissions: Actions = Read and write. Vanhenemisaika: ei vanhene.
- **Ajastus (cron-job.org):**
  - URL: `https://api.github.com/repos/teromknen/bluesky-feed-suhteellisen-suositut/actions/workflows/tuntiajo.yml/dispatches`
  - Metodi `POST`, runko `{"ref":"main"}`
  - Otsakkeet: `Authorization: Bearer <token>`, `Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2026-03-10`
  - Aikataulu: `53 6-23 * * *` eli minuutti 53, tunnit 6–23, aikavyöhyke Europe/Helsinki. Yötauko 00–06: yöllä postauksia on vähän, ja aamun ajo lukee aukon noin kuudessa minuutissa (mitattu 2026-12-12, 9 h aukko).
  - Onnistunut vastaus on HTTP 200 (API-versio 2026-03-10; versiolla 2022-11-28 HTTP 204, tuki päättyy 2028-03-10).
- **Patterns to avoid:** älä anna tokenille repo-tason sisältöoikeuksia (Contents) tai pääsyä muihin repoihin.

### Verification

- [ ] cron-job.org:n historiassa näkyy HTTP 200.
- [ ] `gh run list` näyttää `workflow_dispatch`-ajoja tunnin välein klo 6–23 ilman käsikäynnistystä.
- [ ] Syötteen skeletonin aikaleima on enintään noin tunnin vanha päivällä.

## Pros and Cons of the Options

### A: cron-job.org

- Hyvä: ilmainen, erillään kriittisistä alustoista, ei riipu ylläpitäjän koneesta.
- Huono: uusi palvelu ja token.

### B: kotikone

- Hyvä: ei uutta palvelua eikä uutta salaisuutta, `gh` on jo kirjautunut.
- Huono: syöte ei päivity, kun kone on kiinni tai lepotilassa. Ajuri 3 ei täyty, koska syötteellä on käyttäjiä.

### C: Cloudflare Worker

- Hyvä: Cloudflare on jo käytössä, ja yksi ajastin riittäisi kaikille feedeille.
- Huono: kuluttaa samaa tilikohtaista Workers-kiintiötä kuin muut tuotantoprojektit. Ajuri 1 ei täyty.

### D: Google tai Azure

- Huono: vaatii laskutustilin ja luottokortin, vaikka käyttö mahtuisi ilmaisosuuteen. Laskutusta on vaikea ennakoida. Ei tuo mitään, mitä A ei tee.

### E: odotetaan

- Hyvä: ei mitään uutta.
- Huono: syy ei ole tiedossa, joten korjautumista ei voi ennustaa. Siihen asti syöte päivittyy vain käsin.

## More Information

- Avoin, ei vaikuta tähän päätökseen: Cloudflare Pagesin ilmaistasossa on 500 buildia kuukaudessa. Dokumentaatio ei kerro, lasketaanko suorat julkaisut (`wrangler pages deploy`) siihen. Ajot klo 6–23 tekevät noin 540 julkaisua kuukaudessa. Muut tuotantoprojektit eivät käytä Pagesia, joten ylitys koskisi vain feedejä. Tarkistetaan Cloudflaren käyttönäkymästä.
- Repo pysyy julkisena myös tämän päätöksen jälkeen. Julkisuutta ei tarvita ajastukseen vaan laskentaan: Actions-minuutit ovat rajattomat vain julkisessa repossa. Yksityisessä repossa kiintiö on 2 000 min/kk, ja jo yksi feed kuluttaa noin 18 ajoa × 30 päivää × 3–6 min ≈ 1 600–3 200 min.
- Palataan asiaan, jos GitHubin ajastin alkaa toimia luotettavasti (silloin A voidaan purkaa), tai jos cron-job.org muuttuu maksulliseksi tai epäluotettavaksi.
