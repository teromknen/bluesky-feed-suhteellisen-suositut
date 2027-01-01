# Suunnitelma

## Tarkoitus

Miten löydän uusia kiinnostavia tilejä muiden tykkäysten avulla? Ylläpitäjän toisessa syötteessä, Skyfeedin "Suositut suomeksi", isot tilit dominoivat, koska se järjestää raakojen tykkäysten mukaan. Tämä syöte nostaa tilejä, joiden postaus on kerännyt tykkäyksiä suhteessa yleisön kokoon. Parametrit valitaan tätä tarkoitusta vasten.

## Reunaehdot

Linjaukset 2026-12-10:

- **Hinta 0 €.** Maksuttomuus koskee nimenomaan skeleton-kyselyitä: niiden määrä ei saa vaikuttaa hintaan.
- **Ylläpito kevyt.** Rikkoutuminen on sallittua ja korjataan myöhemmin. Ei valvontaa eikä hälytyksiä.
- **Ei kilpailua ilmaiskapasiteetista (2026-12-12).** Syöte ei saa kuluttaa saman Cloudflare-tilin ilmaistasoa, jota tilin muut palvelut tarvitsevat. Jos jokin ilmaisraja tulee vastaan, julkaisutiheys lasketaan sen alle. Nykytila 2027-01-01 alkaen: sivutusfunktio on omalla Cloudflare-tilillään ([ADR-005](decisions/ADR-005-sivutus-uudella-cloudflare-tililla.md)). Muiden palveluiden tilillä Pages-julkaisu on suora wrangler-lataus ilman Functionsia. Se ei tiettävästi kuluta Pagesin 500 buildin kuukausirajaa (dokumentaatio ei kerro, yhteisövastaus ja käytännön testi kertovat) eikä Workers-pyyntökiintiötä.
- **Kielirajaus:** [ADR-001](decisions/ADR-001-kielirajaus-tekstin-tunnistuksella.md). Korvasi alkuperäisen linjauksen `langs` tasan `["fi"]`.

Johdettu linjauksista, ei erillisiä päätöksiä:

- Lista lasketaan valmiiksi ja tarjoillaan staattisina tiedostoina. Muutettu 2027-01-01 ([ADR-005](decisions/ADR-005-sivutus-uudella-cloudflare-tililla.md)): funktio jakaa listan sivuiksi. Kyselyjen määrä ei vaikuta hintaan, mutta kiintiön täyttyessä lista lyhenee 30 postaukseen.
- Ei personointia, koska se vaatisi kyselykohtaista laskentaa.
- Julkaistaan ilman takuuta.

Arkkitehtuuriin tai näihin reunaehtoihin vaikuttava muutos tehdään ADR:llä, jossa ylläpitäjä tekee päätöksen.

## Mittari

rank = tykkäykset suhteessa postaajan seuraajamäärään, 24 h ikkuna. Raaka suhdeluku on epävakaa (pienet jakajat räjähtävät), joten käytetään tasoitusta, esim. `likes / (followers + k)` tai `likes / followers^a`, sekä vähimmäistykkäysrajaa. Parametrit viritetään mittausdatalla. Kandidaatit rajataan tekstistä tunnistetun kielen mukaan ([ADR-001](decisions/ADR-001-kielirajaus-tekstin-tunnistuksella.md)). Mukana vain alkuperäiset postaukset, ei vastauksia (oletus, muutettavissa).

Päätetty 2026-12-11: `likes / followers` ilman tasoitusta (k=0, tykkäysrenkaat ratkaistaan myöhemmin), vähimmäisraja 5 tykkäystä, ei tilikattoa. Aikapainotus Hacker Newsin kaavalla: `rank = likes / followers / (T + 2)^G`, T = ikä tunteina. G = 2,7 kuten ylläpitäjän Skyfeed-syötteessä "Suositut suomeksi". Ehdokkaat enintään 16 h vanhoja: aamulla mukana edellinen ilta, 12 h olisi pudottanut iltapäivän. Listalla 30 postausta (sovelluksen sivukoko, mittaus 8).

Muutettu 2026-12-12 (mittaus 9): `rank = likes / followers^1,3 / (T + 2)^1`, tililtä enintään yksi postaus, ja sama linkki näytetään vain vanhimmasta postauksesta, joka ylittää tykkäysrajan. G=2,7 oli lainattu raakoja tykkäyksiä järjestävästä syötteestä. Suhdeluvulle se on liian jyrkkä, koska tuoreus ratkaisi järjestyksen ja kärkeen pääsi se, joka ylitti viiden tykkäyksen rajan nopeimmin, eli isompi tili. Eksponentti 1,3 tarkoittaa, että kaksi kertaa isomman tilin pitää saada 2,5 kertaa enemmän tykkäyksiä. Tarkoitus on löytää tilejä, joten se on haluttu kallistus. Vertailu rajan ylittäneiden kesken siksi, ettei uutisbotin vähän tykätty ensimmäinen jako pudota ihmisen kommentoimaa jakoa. Linkki luetaan tietueen `facets`-linkeistä ja `embed.external.uri`:sta, ja se normalisoidaan (skeema, `www.`, seurantaparametrit kuten `utm_*` ja `origin=rss`, ankkuri, loppukauttaviiva). GIF-palveluiden linkit (tenor, klipy, giphy) eivät ole jakoja, joten ne ohitetaan. Vähimmäisraja 5 jää ennalleen, vaikka se rajaa pieniä tilejä eniten, koska se on ainoa suoja tykkäysrenkaita vastaan.

Muutettu 2026-12-12: G = 1,5 (commit 4d8c907). Arvolla 1 sama postaus saattoi pysyä kärjessä koko päivän.

Muutettu 2026-12-12 ([ADR-004](decisions/ADR-004-altistusvaimennus.md)): `rank = likes / followers^1,3 / (T + 2)^1,5 · e^(−n/3)`, n = niiden aiempien ajojen määrä, joissa postaus on ollut top 10:ssä. Laskuri on tila.json-tiedostossa. Kärjessä näkynyt postaus menettää noin 28 % pisteistään ajoa kohti, joten mikään postaus ei kellu kärjessä tuntikausia.

Muutettu 2026-12-28 (mittaus 11, [ADR-004](decisions/ADR-004-altistusvaimennus.md)): `rank = likes / (followers + 100)^2,3 / (T + 2)^1,5 · e^(−n/2)`, n = niiden aiempien ajojen määrä, joissa postaus on ollut listan 30 ensimmäisen joukossa. Suurempi eksponentti nostaa pieniä tilejä. Tasoitus 100 estää sen, että muutaman kymmenen seuraajan tili pysyy kärjessä muutamalla tykkäyksellä. Listalla näkynyt postaus menettää noin 39 % pisteistään ajoa kohti.

Skyfeed-syötteestä opittua (asetukset 2026-12-11): kieliasetus ei riitä, joten siinä suodatetaan englannin sanoilla ja pornohashtageilla (#porn, #nsfw ym.). Lisäksi poistetaan Bluesky-moderoinnin adult- ja nudity-labelit sekä ylläpitäjän estolistan tilit (`at://did:plc:kngtwmwjqyzzhcjqeftlcbzb/app.bsky.graph.list/3lersgwki7d2a`).

Hashtag-suodatus laajennettu 2026-12-12: Skyfeedin alkuosumasuodatin (#gay, #cum ym.) pudotti myös tavallisia postauksia (#CumulusMX-säähavainnot, #gayart). Tilalle tarkka osuma listaan [scripts/aikuistagit.txt](../scripts/aikuistagit.txt) (searchdaimon/adult-words ilman yleissanoja, Instagramin sensuurilistan poiminnat, Blueskyn aikuistagit) ja muutama yksiselitteinen tagin osa (nsfw, hentai, onlyfans, fansly, afterdark; porn vain tarkkana, koska osana se pudottaisi slangitagit kuten #foodporn). Tekstin sanoja ei suodateta: englanninkielinen kiroilu ja yleissanat ("asian", "ass", "bed") osuivat aineistossa satoihin tavallisiin postauksiin. Mittaus 14 613 postauksella: vanha pudotti 27 (10 väärin), uusi 31 (ei havaittuja vääriä).

Riski julkisena: suhdeluku palkitsee pieniä tilejä, joten tykkäysrenkaat voivat pelata sitä. Vähimmäisraja ja moderointilabelien suodatus alusta asti.

## Arkkitehtuuri

```mermaid
flowchart LR
  Z[cron-job.org<br>1 h välein klo 6–23] -->|workflow_dispatch| A[GitHub Actions]
  A -->|replay cursorista| B[Jetstream v2<br>app.bsky.feed.post]
  B -->|tunnistettu suomi| C[Kandidaatit 24 h]
  C -->|getPosts, getProfiles<br>25 kpl/kutsu| D[Bluesky public API]
  D --> E[Rankkaus]
  E --> F[skeleton.json + did.json]
  F -->|did.json| G[Cloudflare Pages]
  F -->|listat| I[Cloudflare Pages + funktio<br>syötteiden oma tili]
  H[Bluesky AppView] -->|GET did.json| G
  H -->|GET getFeedSkeleton<br>limit, cursor| I
```

- **Keruu:** Jetstream v2:n WebSocket (`/subscribe?wantedCollections=app.bsky.feed.post&cursor=...`) toistaa tapahtumat cursorista ilman tunnistautumista ([docs](https://bsky.network/docs/jetstream/), [OpenAPI](https://endpoints.bsky.app/openapi.jetstream.json)), joten jatkuvaa palvelinta ei tarvita. *Korjattu 2026-12-10: alun perin kirjattu HTTP-replay on erillinen segmenttiarkisto, joka vaatii tunnistautumisen. Sitä ei tarvita.* Kieltä ei voi suodattaa palvelimella, joten koko postausvirta luetaan ja suodatetaan ajossa. Tykkäysvirtaa ei tarvita: tykkäysmäärä tulee getPostsista.
- **Tila ajojen välissä:** kursori ja kandidaattilista pienenä JSON-tiedostona (esim. oma repohaara). Ei tietokantaa.
- **Tarjoilu:** Cloudflare Pages, staattiset pyynnöt ja kaista rajattomia ilmaistasossa. `_headers` asettaa content-typen. Skeletonissa aikaleima viimeisestä onnistuneesta ajosta.
- **Kertaluonteinen:** `app.bsky.feed.generator`-tietue ylläpitäjän repoon, did:web Pages-domainiin.

## Ilmaisuuden rajat

| Kohta | Raja |
|---|---|
| GitHub Actions | Rajaton vain julkisessa repossa. Yksityisessä 2000 min/kk ei riitä tunnin välein ajoon. |
| Actions cron | Ei lauennut tässä repossa kertaakaan, siksi käynnistäjä on cron-job.org ([ADR-002](decisions/ADR-002-ajon-kaynnistys-cron-job-org.md)). |
| cron-job.org | Ilmainen. Käynnistystoken ei vanhene, rajattu tähän repoon ja Actions-oikeuteen. |
| Ajon kesto | Max 6 h. |
| Public API | Rajat eivät tiedossa, mitataan. |
| Tarjoilu | 100 000 funktiopyyntöä/vrk, yhteinen syötteiden omalle Cloudflare-tilille. Ylityksen jälkeen staattinen 30 postauksen lista, jolla ei ole rajaa. |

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
   - Token: oma Pages: Edit -token, säilytetään repon ulkopuolella.

7. **Mittarin virittely** ([scripts/viritys_hae.py](../scripts/viritys_hae.py), [scripts/viritys.py](../scripts/viritys.py), 2026-12-11). 24 h ikkuna 9.12. 17–10.12. 17 UTC, 3 292 alkuperäistä, kun labeloidut (porn, sexual, nudity, graphic-media, spam) ja `bot`-tilit karsittu. Tykkäykset lopullisia (1–2 vrk vanhoja).
   - Seuraajajakauma on matala: mediaani 366, 99. persentiili 9 900, suurin 18 200. Raakatykkäysten top 30:n seuraajamediaani on 3 000, eli suomenkielisessä Blueskyssa "isot tilit" ovat kohtuullisen kokoisia.
   - 56 % postauksista ei saa yhtään tykkäystä. 90. persentiili 20, suurin 287.
   - `k` siirtää listaa pienempiin tileihin: top 30:n seuraajamediaani k=50: 520, k=200: 810, k=1000: 1 580. `a=0.5` käyttäytyy kuten k=1000, `a=0.7` kuten k=200.
   - Vähimmäistykkäysraja 0–10 ei muuta top 50:tä millään k:n arvolla (pienin top 50:n tykkäysmäärä 11–42). Tasoitus hoitaa pienet jakajat, joten raja on vain suoja tykkäysrenkaita vastaan.
   - Sama tili esiintyy top 50:ssä enimmillään 5–7 kertaa. Tarvitaan tilikohtainen katto.
   - getPosts vei noin 1,2 s kutsulta, 2 kutsua aikakatkaistiin ja onnistui uusinnalla. Tuntiajon noin 115 kutsua vie siis noin 2–3 min.
   - 17 % postauksista (962/5 571) on tileiltä, joilla on `!no-unauthenticated`. Ei estä syötettä, koska AppView näyttää sen kirjautuneille.

8. **Skeletonin pituus** ([scripts/koe_skeleton.py](../scripts/koe_skeleton.py) `pituus`, `pituustesti`, 2026-12-11): staattisessa skeletonissa 300 postausta. AppView katkaisee listan `limit`iin eikä hylkää sitä: `limit=30` antoi 30 ja `limit=100` antoi 87 (13 pudonnut, syy ei selvitetty: poistettu, esto tai katsojan moderointi). Cursoria ei palaudu, joten sovellus ei hae toista sivua. Näkyvän listan pituus on siis sovelluksen ensimmäisen pyynnön `limit`: Bluesky-sovelluksessa 30 (testisyöte selattu 2026-12-11). Skeletoniin riittää 30 postausta. Staattinen tiedosto ei voi sivuttaa, koska Pages ei erottele kyselyparametreja.

9. **Isojen tilien yliedustus tuotannossa** (2026-12-12, yksi otos, 1 500 ehdokasta 16 h ikkunasta). Kaavalla `likes / followers / (T + 2)^2,7` top 30:sta 20 oli yli 1 000 seuraajan tileiltä, vaikka niiden osuus postaajista on 24 %. Listan ikämediaani oli 1,3 h. Vähimmäisrajan 5 ylitti alle 300 seuraajan tilien postauksista 12/725, 1 000–3 000 seuraajan tilien noin puolet. Kohdan 7 päätelmä "raja ei muuta top 50:tä" koski tasoitettua mittaria ilman aikapainotusta eikä päde valitulle. Top 30 seuraajaryhmittäin (<300 / 300–1k / 1k–3k / 3k+):

   | Kaava | Jakauma | Seuraajamediaani |
   |---|---|---|
   | G=2,7, a=1 | 2 / 8 / 18 / 2 | 1 118 |
   | G=1, a=1 | 4 / 12 / 14 / 0 | 940 |
   | G=1, a=1,3 | 8 / 12 / 10 / 0 | 544 |
   | G=1, `likes / (followers − 100)` | 9 / 11 / 10 / 0 | 544 |

   Negatiivinen k hylättiin: jakaja on nolla tai negatiivinen juuri pienimmille tileille, ja heti rajan yläpuolella pisteet räjähtävät. Arvoilla G=1, a=1,3 top 30:ssa oli 30 eri tiliä. 10 minuutin näytteessä 16/28 ehdokkaasta sisälsi linkin.

10. **Kelluminen kärjessä** (2026-12-12, tuntisimulaatio 9 ajoa / 8 h, tykkäysten aikaleimat `getLikes`-kutsusta). Nykyisellä mittarilla 10 postausta oli top 10:ssä ≥ 4 ajoa ja pisimmät 9 ajoa. Noin puolet oli isojen jakajien nostamia, puolet hyvin pienten tilien postauksia. Vaihtoehtojen vertailu: [ADR-004](decisions/ADR-004-altistusvaimennus.md).

11. **Kelluminen listan alaosassa ja pienten tilien painotus** (2026-12-28, tuntisimulaatio 19 ajoa, ensimmäiset 7 ajoa ennen niitä esilämmitystä, Jetstream-replay 35,5 h ja tykkäysten aikaleimat `getLikes`-kutsusta). Simulaatio toisti tuotannon listasta 29/30. Koko listan ajat, ei vain top 10:

   | Kaava | ≥ 6 ajoa listalla | Pisin | ≥ 1 000 seuraajaa / 30 | Seuraajamediaani | Tykkäysmediaani | Uusia / ajo |
   |---|---|---|---|---|---|---|
   | a=1,3, τ=3 top 10 (vanha) | 17 | 9 | 8,6 | 634 | 17 | 11,8 |
   | sama, τ=3 koko lista | 4 | 8 | 9,2 | 656 | 13 | 15,6 |
   | a=1,7, τ=2 koko lista | 4 | 7 | 7,5 | 605 | 10 | 16,8 |
   | k=100, a=2, τ=2 koko lista | 4 | 6 | 7,1 | 605 | 10 | 16,4 |
   | **k=100, a=2,3, τ=2 koko lista** | 5 | 7 | 5,7 | 535 | 10 | 15,9 |
   | k=100, a=2,3, τ=3 koko lista | 9 | 8 | 4,5 | 470 | 10 | 13,7 |

   Nopeampi kierto ja pienten tilien painotus vetävät eri suuntiin: kun sakko kasvaa, tilalle nousee isompia tilejä. Siksi ne muutettiin yhdessä. Seuraajamäärät ovat mittaushetken lukuja, ja otos on alle kaksi vuorokautta.

   Samalla mitattiin, voisiko "Suositut suomeksi" -syötteen sadan kärjen jättää pois. Listan postauksista 20,8/30 on myös siellä. Pysyvä poisto nosti ikämediaanin 2,3 tunnista 6,0 tuntiin ja vähintään 6 ajoa listalla olleiden määrän 17:stä 37:ään. Jos poisto ei ole pysyvä, postaus palaa listalle vasta vanhentuneena. Top 30:n poisto toimi paremmin. Lykätty. Toinen syöte laskettiin itse, ja tulos vastasi oikeaa 70/100, joten luvut ovat suuntaa antavia.

## Avoimet

Ei avoimia mittauksia.
