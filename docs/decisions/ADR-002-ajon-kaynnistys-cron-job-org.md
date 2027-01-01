---
status: accepted
date: 2026-12-12
---

# Tuntiajon käynnistää cron-job.org

## Tausta

Syöte päivitetään tunnin välein GitHub Actionsissa. GitHubin oma ajastin ei käynnistänyt ajoa luotettavasti.

## Päätös

Ajon käynnistää ulkoinen ajastuspalvelu cron-job.org klo 6–23 Suomen aikaa. Se on ilmainen eikä riipu siitä, onko jokin oma kone päällä.

## Seuraukset

- Syöte päivittyy tasaisesti tunnin välein.
- Yksi ulkoinen palvelu lisää. Jos se ei toimi, lista ei päivity.
- Yöllä ei ajeta. Aamun ensimmäinen ajo lukee yön postaukset.
