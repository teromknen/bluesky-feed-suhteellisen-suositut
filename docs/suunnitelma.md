# Suunnitelma

## Tarkoitus

Syöte auttaa löytämään uusia kiinnostavia tilejä muiden tykkäysten avulla. Kun postaukset järjestetään pelkkien tykkäysten mukaan, isot tilit hallitsevat listaa. Tämä syöte vertaa tykkäyksiä postaajan seuraajamäärään.

## Reunaehdot

- Hinta 0 €. Lukijoiden määrä ei vaikuta hintaan.
- Ylläpito on kevyttä. Syöte julkaistaan ilman takuuta.
- Ei personointia.

## Mittari

`pisteet = tykkäykset / (seuraajat + 100)^2,3 / (T + 2)^1,5 · e^(−n/2)`

- T on postauksen ikä tunteina, enintään 16.
- n on niiden aiempien ajojen määrä, joissa postaus on ollut 30 ensimmäisen joukossa ([ADR-004](decisions/ADR-004-altistusvaimennus.md)).
- Postauksella on vähintään 5 tykkäystä, ja tililtä näkyy enintään yksi postaus.
- Sama linkki näkyy vain ensimmäisestä postauksesta, joka ylittää tykkäysrajan.

Arvot on valittu mittaamalla. Suuri eksponentti nostaa pieniä tilejä, ja seuraajiin lisättävä 100 estää sen, että muutaman kymmenen seuraajan tili pysyy kärjessä muutamalla tykkäyksellä. Muutosten historia on [muutoslokissa](../CHANGELOG.md).

## Arkkitehtuuri

```mermaid
flowchart LR
  Z[cron-job.org<br>tunnin välein klo 6–23] --> A[GitHub Actions]
  B[Jetstream<br>uudet postaukset] --> A
  D[Bluesky API<br>tykkäykset, seuraajat] --> A
  A -->|valmis lista| I[Cloudflare Pages<br>ja sivutusfunktio]
  H[Bluesky-sovellus] -->|syötteen sivu| I
```

- **Keruu:** ajo lukee edellisen ajon jälkeen julkaistut postaukset Jetstream-virrasta ja tunnistaa niistä suomenkieliset ([ADR-001](decisions/ADR-001-kielirajaus-tekstin-tunnistuksella.md)).
- **Pisteytys:** tykkäys- ja seuraajamäärät haetaan Blueskyn julkisesta rajapinnasta.
- **Tila:** ajojen välinen tila on repon haarassa `tila`.
- **Tarjoilu:** funktio jakaa valmiin listan sivuiksi ([ADR-005](decisions/ADR-005-sivutus-pages-funktiolla.md)).
