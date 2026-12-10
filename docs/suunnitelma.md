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

- **Keruu:** Jetstream v2:n WebSocket (`/subscribe?wantedCollections=app.bsky.feed.post&cursor=...`) toistaa tapahtumat cursorista ilman tunnistautumista ([docs](https://bsky.network/docs/jetstream/), [OpenAPI](https://endpoints.bsky.app/openapi.jetstream.json)), joten jatkuvaa palvelinta ei tarvita. *Korjattu 2026-12-10: alun perin kirjattu HTTP-replay on erillinen segmenttiarkisto, joka vaatii tunnistautumisen. Sitä ei tarvita.* Kieltä ei voi suodattaa palvelimella, joten koko postausvirta luetaan ja suodatetaan ajossa. Tykkäysvirtaa ei tarvita: tykkäysmäärä tulee getPostsista.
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

## Mitattu 2026-12-10

Skripti [scripts/mittaa.py](../scripts/mittaa.py), us-east, 36 h replay.

1. **`["fi"]`-postauksia:** vuorokaudessa (9.12. 04–10.12. 04 UTC) 2 852 alkuperäistä ja 4 511 vastausta, 955 eri postaajaa alkuperäisissä. Huippu noin 450–520 tunnissa iltaisin, yöllä 55–110. Sekakielisiä (`fi` + muu) vain noin 1 % fi-postauksista. API-kutsuja per ajo noin 115 getPosts + enintään 40 getProfiles.
2. **Replayn nopeus:** 0,7–1,5 h toistettua dataa per minuutti (noin 6 000 tapahtumaa/s, permessage-deflate). Tunnin ajo vie 1–2 min, koko 24 h alle 20 min.
3. **Takaisinulottuma:** 36,6 h (OpenAPI: oletus 36 h, vanhempi cursor leikkautuu alarajaan). Jos ajo jää välistä yli 36 h, aukko jää dataan. Hyväksyttävää reunaehtojen mukaan.
   - Huomio: asiakkaan keepalive-ping katkaisee yhteyden replayn aikana (pong jää jonoon). Ping pois päältä, ja katkoksen jälkeen jatketaan cursorista.

## Avoimet

4. Hyväksyykö AppView staattisen vastauksen, joka ohittaa `limit`- ja `cursor`-parametrit.
