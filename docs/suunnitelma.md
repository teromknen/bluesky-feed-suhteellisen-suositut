# Suunnitelma

## Mittari

rank = tykkäykset suhteessa postaajan seuraajamäärään, 24 h ikkuna. Raaka suhdeluku on epävakaa (pienet jakajat räjähtävät), joten käytetään tasoitusta, esim. `likes / (followers + k)` tai `likes / followers^a`, sekä vähimmäistykkäysrajaa. Parametrit viritetään mittausdatalla. Mukana vain alkuperäiset postaukset, ei vastauksia (oletus, muutettavissa).

Riski julkisena: suhdeluku palkitsee pieniä tilejä, joten tykkäysrenkaat voivat pelata sitä. Vähimmäisraja ja moderointilabelien suodatus alusta asti.

## Arkkitehtuuri

```mermaid
flowchart LR
  A[GitHub Actions cron<br>1 h välein] -->|replay cursorista| B[Jetstream v2<br>app.bsky.feed.post]
  B -->|langs tasan fi| C[Kandidaatit 24 h]
  C -->|getPosts, getProfiles<br>25 kpl/kutsu| D[Bluesky public API]
  D --> E[Rankkaus]
  E --> F[skeleton.json + did.json]
  F --> G[Cloudflare Pages]
  H[Bluesky AppView] -->|GET getFeedSkeleton| G
```

- **Keruu:** Jetstream v2 tukee HTTP-replayta kursorista ([docs](https://bsky.network/docs/jetstream/)), joten jatkuvaa palvelinta ei tarvita. Kieltä ei voi suodattaa palvelimella, joten koko postausvirta luetaan ja suodatetaan ajossa. Tykkäysvirtaa ei tarvita: tykkäysmäärä tulee getPostsista.
- **Tila ajojen välissä:** kursori ja kandidaattilista pienenä JSON-tiedostona (esim. oma repohaara). Ei tietokantaa.
- **Tarjoilu:** Cloudflare Pages, staattiset pyynnöt ja kaista rajattomia ilmaistasossa. `_headers` asettaa content-typen. Skeletonissa aikaleima viimeisestä onnistuneesta ajosta.
- **Kertaluonteinen:** `app.bsky.feed.generator`-tietue Teron repoon, did:web Pages-domainiin.

## Ilmaisuuden rajat

| Kohta | Raja |
|---|---|
| GitHub Actions | Rajaton vain julkisessa repossa. Yksityisessä 2000 min/kk ei riitä tunnin välein ajoon. |
| Actions cron | Pysähtyy 60 päivän repo-toimettomuuden jälkeen. Ajot voivat myöhästyä. |
| Ajon kesto | Max 6 h. |
| Public API | Rajat eivät tiedossa, mitataan. |
| Tarjoilu | Ei rajaa niin kauan kuin vastaus on staattinen tiedosto. |

## Avoimet, mitataan ennen rakentamista

1. `["fi"]`-postauksia tunnissa ja vuorokaudessa (määrää API-kutsut per ajo).
2. Replayn nopeus ja kesto tunnin datalle Actions-tyyppisessä ajossa.
3. Replayn takaisinulottuma (dokumentaatio ei kerro).
4. Hyväksyykö AppView staattisen vastauksen, joka ohittaa `limit`- ja `cursor`-parametrit.
