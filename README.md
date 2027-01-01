# Suhteellisen suositut

Bluesky-syöte, joka tuo esille pienten tilien suomenkielisiä postauksia. Postaukset järjestetään sen mukaan, miten paljon tykkäyksiä ne ovat saaneet suhteessa postaajan seuraajamäärään. Syötteen kautta voi löytää uusia kiinnostavia tilejä muiden tykkäysten avulla.

**Syöte Blueskyssa:** [Suhteellisen suositut](https://bsky.app/profile/did:plc:kngtwmwjqyzzhcjqeftlcbzb/feed/suhteellisen-suositut)

Syöte on nuori, ja sen sääntöjä muutetaan. Se julkaistaan ilman takuuta, joten päivitys voi välillä jäädä väliin.

## Miten lista syntyy

- Mukana ovat viimeisen 16 tunnin suomenkieliset postaukset. Vastaukset eivät ole mukana. Kieli tunnistetaan postauksen tekstistä, ei postaajan kielivalinnasta.
- Postauksella pitää olla vähintään viisi tykkäystä.
- Järjestyksen ratkaisevat tykkäykset suhteessa seuraajamäärään. Isoja tilejä painotetaan alas: esimerkiksi 2 000 seuraajan tilin pitää saada noin 4,4 kertaa niin paljon tykkäyksiä kuin 1 000 seuraajan tilin päästäkseen samalle viivalle. Tuoreempi postaus painaa enemmän, ja listalla jo näkynyt postaus väistyy vähitellen.
- Samalta tililtä näkyy enintään yksi postaus.
- Kun useampi jakaa saman linkin, listalla näkyy ensimmäinen jakaja, jonka postaus on saanut vähintään viisi tykkäystä.
- Aikuissisällöksi merkityt postaukset ja tilit sekä estolistan tilit eivät ole mukana.
- Listalla ovat kaikki ehdot täyttävät postaukset, päiväsaikaan yleensä noin 200 ja enintään 300. Lista päivittyy tunnin välein klo 6–23 Suomen aikaa.

Muutokset: [CHANGELOG.md](CHANGELOG.md).

## Toteutus

Syöte maksaa 0 € riippumatta siitä, montako lukijaa sillä on. Siksi lista lasketaan valmiiksi kerran tunnissa, ja pieni funktio jakaa sen sivuiksi. Jos funktion ilmaiskiintiö täyttyy, syöte näyttää loppupäivän vain 30 ensimmäistä postausta.

- [GitHub Actions](.github/workflows/tuntiajo.yml) ajaa [scripts/ajo.py](scripts/ajo.py):n tunnin välein. Ajon käynnistää cron-job.org ([ADR-002](docs/decisions/ADR-002-ajon-kaynnistys-cron-job-org.md)).
- Ajo lukee uudet postaukset Blueskyn Jetstream-virrasta, hakee tykkäys- ja seuraajamäärät Blueskyn julkisesta rajapinnasta ja kirjoittaa listan Cloudflare Pagesiin.
- Sivut palauttaa [sivutus/_worker.js](sivutus/_worker.js) ([ADR-005](docs/decisions/ADR-005-sivutus-uudella-cloudflare-tililla.md)). Samalla se laskee, montako eri käyttäjää syötteellä on päivässä ([ADR-006](docs/decisions/ADR-006-lukijamaarat-syotteittain.md)). Lukijan tunnisteesta tallennetaan vain yksisuuntainen tiiviste, joka poistetaan, kun päivän luku on laskettu. Muuta lukijoista ei tallenneta.
- Ajojen välinen tila on repon haarassa `tila`.

Suunnitelma, mittaukset ja perustelut: [docs/suunnitelma.md](docs/suunnitelma.md). Päätökset: [docs/decisions/](docs/decisions/).

Testit: `uv run pytest` ja `node --test tests/sivutus.test.mjs`
