---
status: accepted
date: 2027-01-01
---

# Syötteen päivittäiset lukijat lasketaan

## Tausta

Bluesky ei kerro syötteen tekijälle, montako käyttäjää syötteellä on. Suuntaa antava luku riittää.

## Päätös

Sivutusfunktio laskee, montako eri käyttäjää syötteellä on päivässä. Lukijan tunnisteesta tallennetaan yksisuuntainen tiiviste, joka on joka päivä eri. Päivän luku lasketaan tiivisteistä, minkä jälkeen ne poistetaan. Lisäksi tallennetaan, oliko syöte näkyvissä vai latasiko sovellus sen vain valmiiksi.

## Seuraukset

- Käyntikertoja, kellonaikoja tai laitetta ei tallenneta, eikä lukijoita seurata päivästä toiseen.
- Poistetut tiivisteet säilyvät tietokannan palautuspisteissä vielä enintään 7 päivää.
- Laskennan virhe ei vaikuta syötteen toimintaan.
