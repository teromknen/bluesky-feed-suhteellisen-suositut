---
status: accepted
date: 2027-01-01
---

# Syöte sivutetaan Cloudflare Pages -funktiolla

## Tausta

Syöte oli yksi staattinen tiedosto. Se ei voi palauttaa seuraavaa sivua, joten selaus päättyi 30 postaukseen.

## Päätös

Pieni funktio lukee pyynnöstä sivun paikan ja palauttaa sen valmiiksi lasketusta listasta. Lista lasketaan edelleen kerran tunnissa. Ratkaisu on ilmainen, eikä palvelinta tarvitse ylläpitää.

## Seuraukset

- Syötettä voi selata koko listan verran, enintään 300 postausta.
- Selaus jatkuu samasta listasta, vaikka uusi julkaistaan kesken selauksen.
- Jos funktion ilmaiskiintiö täyttyy, syöte näyttää loppupäivän vain 30 ensimmäistä postausta.
- Ei personointia: kaikki näkevät saman listan.
