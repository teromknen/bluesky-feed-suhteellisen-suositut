# Suunnitelma

## Mittari

rank = tykkäykset suhteessa postaajan seuraajamäärään, 24 h ikkuna. Raaka suhdeluku on epävakaa (pienet jakajat räjähtävät), joten käytetään tasoitusta, esim. `likes / (followers + k)` tai `likes / followers^a`, sekä vähimmäistykkäysrajaa. Parametrit viritetään mittausdatalla. Kandidaatit rajataan tekstistä tunnistetun kielen mukaan ([ADR-001](decisions/ADR-001-kielirajaus-tekstin-tunnistuksella.md)). Mukana vain alkuperäiset postaukset, ei vastauksia (oletus, muutettavissa).

Riski julkisena: suhdeluku palkitsee pieniä tilejä, joten tykkäysrenkaat voivat pelata sitä. Vähimmäisraja ja moderointilabelien suodatus alusta asti.

## Arkkitehtuuri

```mermaid
flowchart LR
  A[GitHub Actions cron<br>1 h välein] -->|replay cursorista| B[Jetstream v2<br>app.bsky.feed.post]
  B -->|tunnistettu suomi| C[Kandidaatit 24 h]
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

5. **`langs`-merkinnän osuvuus** ([scripts/mittaa_kieli.py](../scripts/mittaa_kieli.py), 6 h 10.12. klo 11–17 UTC, kielentunnistus linguan avulla). Kun linkit, tunnisteet ja maininnat poistetaan ja vaaditaan varma tunnistus (≥ 0,8), ja botit (> 20 postausta / 6 h) karsitaan, ohi menee noin 340 aitoa suomenkielistä postausta noin 130 tililtä: 195 `["en"]`, 109 ilman merkintää, 37 muu. Tämä on noin 20 % lisää `["fi"]`-määrään verrattuna. Merkinnättömät ovat pääosin botteja (312 postausta). Toiseen suuntaan: `["fi"]`-merkityistä alkuperäisistä 11 % (350/3 211) on varmasti englantia, 18 % epävarmoja ja 10 % liian lyhyitä tunnistettaviksi.

6. **Staattinen skeleton** ([scripts/koe_skeleton.py](../scripts/koe_skeleton.py), 2026-12-11): AppView hyväksyy Cloudflare Pagesin staattisen tiedoston, joka ohittaa `limit`- ja `cursor`-parametrit. `getFeedGenerator` antoi `isOnline=True isValid=True`, ja `getFeed` palautti skeletonin kolme postausta ilman cursoria. Avoin kohta 4 on suljettu.
   - Wrangler 4.173 ohjaa uudet Pages-projektit Workersiin ("strongly recommend using Workers"). Piilotettu `--force` ohittaa ohjauksen `pages project create`- ja `pages deploy` -komennoissa. Riski: Pages voi poistua tai lippu kadota, ja silloin vaihtoehto on Workersin staattiset assetit.
   - Cloudflare palauttaa 403:n Pythonin oletus-User-Agentille (`Python-urllib`). AppView ei saanut estoa.
   - Token: oma Pages: Edit -token (vain Teron tili), C:\Tools\.secrets\bluesky-feed-cloudflare.env.

## Avoimet

Ei avoimia mittauksia.
