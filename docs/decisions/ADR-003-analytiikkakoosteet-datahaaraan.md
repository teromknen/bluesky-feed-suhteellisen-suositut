---
status: accepted
date: 2026-12-12
---

# Tuntiajo laskee suomenkielisen Blueskyn koostetilastot

## Tausta

Tuntiajo lukee jo kaikki uudet postaukset ja tunnistaa suomenkieliset. Samalla voi laskea, montako postausta, vastausta ja postaajaa päivässä on ja mihin sivustoihin linkataan.

## Päätös

Tuntiajo laskee koosteet ja tallentaa ne tämän repon `data`-haaraan. Haarassa on vain lukuja, ei postauksia, tekstejä eikä tunnisteita. Sivusto on mukana vain, jos vähintään viisi eri tiliä linkkasi siihen päivän aikana.

## Seuraukset

- Erillistä keruuta ei tarvita.
- Päivän eri postaajien laskemiseen tarvitaan tilien tunnisteet. Ne ovat ajojen välisessä tilassa vain kuluvan päivän.
- Kielentunnistuksen muutos katkaisee aikasarjan.
- Koosteen virhe ei estä syötteen päivittymistä.
