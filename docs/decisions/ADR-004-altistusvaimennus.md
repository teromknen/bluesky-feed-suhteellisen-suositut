---
status: accepted
date: 2026-12-12
---

# Listalla näkynyt postaus väistyy vähitellen

## Tausta

Syötteen tarkoitus on tuoda esiin uusia tilejä, mutta sama postaus saattoi pysyä kärjessä koko päivän.

## Päätös

Postauksen pisteet kerrotaan luvulla `e^(−n/2)`, missä n on niiden aiempien ajojen määrä, joissa postaus on ollut 30 ensimmäisen joukossa. Jokainen ajo vähentää pisteitä noin 39 %.

Kova raja hylättiin, koska postaus katoaisi listalta kerralla. Nyt poikkeuksellisen suosittu postaus pysyy esillä tavallista pidempään.

## Seuraukset

- Lista vaihtuu nopeammin, ja esille pääsee useampi tili.
- Listalla on enemmän vähän tykättyjä postauksia.

## Muutokset

- 2026-12-28: vaimennus koskee 30 ensimmäistä, aiemmin kymmentä, ja se on jyrkempi.
