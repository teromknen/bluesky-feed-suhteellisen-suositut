---
status: accepted
date: 2026-12-10
decision-makers: ylläpitäjä
consulted: Claude (mittaukset)
informed: "-"
---

# Rajataan kieli tekstistä tunnistamalla eikä `langs`-merkinnällä

## Context and Problem Statement

Syöte näyttää suomenkielisiä postauksia. Alkuperäinen reunaehto (2026-12-10) hyväksyi vain postaukset, joiden `langs`-kenttä on tasan `["fi"]`. Bluesky-sovellus täyttää `langs`-kentän postauksen kieliasetuksesta, ja oletus tulee käyttöliittymän kielestä. Merkintä kertoo siis käyttäjän asetuksista, ei tekstin kielestä.

Mittaus 2026-12-10 ([suunnitelma, kohta 5](../suunnitelma.md), [scripts/mittaa_kieli.py](../../scripts/mittaa_kieli.py)) osoitti merkinnän epäluotettavaksi molempiin suuntiin:

- Ohi menee noin 20 % aidoista suomenkielisistä postauksista (6 h otoksessa noin 340 postausta ja 130 tiliä, botit karsittuina). Suurin osa on merkitty `["en"]`, osa on merkitty `["sv"]` tai jätetty ilman merkintää.
- `["fi"]`-merkityistä alkuperäisistä postauksista 11 % (350/3 211) on varmasti englantia, esimerkiksi uutisotsikoita, jotka suomalaisen käyttöliittymän käyttäjä on postannut englanniksi.

Miten syöte rajataan niin, että lukija saa suomenkielisiä postauksia?

**Päivitys 2026-12-13:** alkuperäinen päätös piti `["fi"]`-merkinnän varamenetelmänä lyhyille teksteille (vaihtoehto C). Syötteeseen nousi sen kautta postauksia, joissa ei ole suomea: pelkkiä emojeita, englanninkielisiä hashtageja (esim. #gpose, #LightAPR) ja tyhjiä kuvapostauksia tileiltä, joiden muissakaan postauksissa ei ole suomea. Merkintää käytetään joissain yhteisöissä ilman yhteyttä kieleen. Päätös muutettiin vaihtoehdoksi D. Mittaus kohdassa More Information.

**Päivitys 2026-12-28:** suomeksi tunnistettu teksti tarkistetaan vielä osissa. Syötteen top 10:ssä oli 8 ajoa tamilinkielinen postaus latinalaisin kirjaimin. Lingua ei tunne sitä kirjoitusasua ja antoi koko tekstille suomen varmuuden 0,98. Vaihtoehto D pysyy voimassa. Mittaus kohdassa More Information.

## Decision Drivers

1. **Syötteen osuvuus:** syötteessä on suomenkielisiä postauksia, ei englantia, eikä suomenkielisiä jää systemaattisesti pois.
2. **Hinta 0 €:** reunaehto ([suunnitelma](../suunnitelma.md)). Rajaus tehdään keruuajossa GitHub Actionsissa, ei maksullisessa palvelussa.
3. **Ylläpidettävyys:** toissijainen, ja tästä voidaan joustaa.

## Considered Options

- A: `langs` on tasan `["fi"]` (nykyinen)
- B: `langs` on tasan `["fi"]`, ja tunnistus karsii englanniksi tunnistetut
- C: tunnistettu kieli ratkaisee, ja `["fi"]`-merkintä on varalla liian lyhyille teksteille
- D: tunnistettu kieli ratkaisee, ja liian lyhyt teksti ei ole suomea (lisätty 2026-12-13)

## Decision Outcome

Valitaan D (2026-12-13, aiemmin C). Syöte on suomalaiselle yleisölle, joten postauksessa pitää olla niin paljon suomea, että tunnistus tunnistaa sen. Muuten se suodatetaan pois. C:n varamenetelmä toi syötteeseen muuta kuin suomea, koska `["fi"]`-merkintä ei kerro kielestä lyhyissäkään postauksissa.

Alkuperäinen perustelu C:lle A:n ja B:n sijaan pätee myös D:hen: C on ainoa vaihtoehto, joka korjaa osuvuuden (ajuri 1) molempiin suuntiin. B poistaa englannin mutta jättää 20 % suomenkielisistä edelleen pois. Hintaan (ajuri 2) C ei vaikuta: tunnistus vie noin 0,2 ms postausta kohden, eli noin 30 s tunnin dataa kohden Actionsissa. Ylläpidettävyydestä (ajuri 3) joustetaan, koska siihen tulee yksi riippuvuus ja kaksi viritettävää kynnysarvoa.

### Consequences

- Hyvä: lisää syötteeseen noin 20 % aitoja suomenkielisiä postauksia ja noin 130 tiliä, joiden käyttöliittymä on muun kuin suomen kielinen.
- Hyvä: poistaa noin 11 % `["fi"]`-merkityistä, jotka ovat englantia.
- Huono: uusi riippuvuus `lingua-language-detector`. Se on Rust-pohjainen ja toimitetaan valmiina wheeleinä, joten kääntämistä ei tarvita.
- Huono: tunnistus ajetaan kaikille postauksille (noin 150 000 tunnissa), ei vain `["fi"]`-merkityille. Keruuajon kesto kasvaa noin 1,5 minuutista noin 2–2,5 minuuttiin.
- Huono: kynnysarvot (varmuus 0,8 ja vähimmäispituus 15 merkkiä) on valittu 6 tunnin otoksella. Ne voivat vaatia viritystä.
- Huono (D): suomalaisten lyhyet postaukset ("Paskat talkoot", "Onnea!") ja tekstittömät kuvat eivät pääse syötteeseen eivätkä analytiikkaan. Mittauksessa noin 45 alkuperäistä postausta 8 tunnissa.
- Hyvä (D): `langs`-kenttää ei käytetä mihinkään, joten keruu ei enää lue sitä.
- Neutraali: merkinnättömistä suomenkielisistä postauksista suurin osa on botteja (6 h otoksessa 312 postausta). Ne tulevat kandidaateiksi, mutta suhdelukumittari ja tykkäysten vähimmäisraja karsivat ne, koska boteilla ei ole tykkäyksiä.
- Seuranta: suunnitelman reunaehdot ja Mittari-osio päivitetään viittaamaan tähän ADR:ään.

## Implementation Plan

- **Affected paths:**
  - `scripts/kieli.py` (uusi): yksi funktio `on_suomea(text: str, langs: list[str] | None) -> bool` ja kynnysvakiot.
  - Tuleva keruuskripti: kutsuu funktiota `on_suomea` jokaiselle `app.bsky.feed.post`-create-tapahtumalle. Jetstream-yhteyden käsittely seuraa mallia [scripts/mittaa.py](../../scripts/mittaa.py) (`ping_interval=None`, jatko cursorista).
  - `tests/test_kieli.py` (uusi).
  - [docs/suunnitelma.md](../suunnitelma.md): Mittari-osio.
- **Dependencies:** `lingua-language-detector>=2.2,<3` (testattu 2.2.0).
- **Algoritmi:**
  1. Siivous: poista regexillä `(https?://\S+|\S+\.\S+/\S*|[#@]\S+)` ja trimmaa. Sama regex kuin mittauksessa.
  2. Jos siivottu teksti on alle `MIN_PITUUS = 15` merkkiä, palauta `False` (D, 2026-12-13; C:ssä `langs == ["fi"]`).
  3. Muuten palauta `detector.compute_language_confidence(siivottu, Language.FINNISH) >= KYNNYS`, missä `KYNNYS = 0.8`.
  4. Jos vaihe 3 hyväksyy, jaa teksti osiin merkeistä `\n . ! ? :` ja laske vähintään 8 merkin osien suomen varmuuksien pituudella painotettu keskiarvo. Hylkää, jos se on alle `OSIEN_KYNNYS = 0.2` (2026-12-28). Jos sopivia osia ei ole, vaihe 3 ratkaisee.
  - Funktio on D:ssä `on_suomea(text: str) -> bool`, eli `langs` ei ole parametri.
- **Patterns to follow:**
  - Detektori luodaan kerran moduulitasolla: `LanguageDetectorBuilder.from_all_languages().with_preloaded_language_models().build()`. Kaikki kielet ovat mukana, koska rajattu kielijoukko lisää vääriä suomi-tunnistuksia.
  - Suurille erille voi käyttää rinnakkaista metodia `compute_language_confidence_values_in_parallel` tai vastaavaa.
- **Patterns to avoid:**
  - Älä käytä low accuracy -tilaa: lyhyet postaukset ovat sille liian vaikeita.
  - Älä yhdistä tunnistusta ja merkintää OR-ehdolla (`langs == ["fi"] or tunnistettu`), koska se palauttaa englanninkieliset `["fi"]`-postaukset.
  - Älä käytä `langs`-merkintää lyhyiden tekstien varamenetelmänä (D).
  - Älä tunnista alle 15 merkin tekstejä madaltamalla rajaa: lingua tunnistaa lyhyttä suomea huonosti (mittaus 2026-12-13), ja kaikista postauksista ajettuna väärät osumat muista kielistä ovat mittaamatta.
  - Älä lisää erillistä bottisuodatusta tähän: se kuuluu mittariin (vähimmäistykkäysraja).
- **Configuration:** ei ympäristömuuttujia. Kynnysarvot ovat vakioita tiedostossa `scripts/kieli.py`.
- **Migration steps:** keruuta ei vielä ole, joten siirtymää ei tarvita.

### Verification

- [ ] `uv run pytest tests/test_kieli.py` menee läpi, ja testit kattavat ainakin nämä tapaukset (mittausdatasta):
  - `["en"]` + "Ei vaan te ette näy mulle fiidissä. En tiedä mitä on tapahtunut." → `True`
  - `["sv"]` + "Mistä tuo oikeuskansleri haki tuon määritelmän jääviydelle?" → `True`
  - `["fi"]` + "Europe could not withstand more than a week: Estonia doubts NATO will be ready" → `False`
  - "Moi!" → `False` (lyhyt, D; C:ssä `["fi"]` + "Moi!" → `True`)
  - pelkkä linkki tai tunniste → `False` (siivottuna lyhyt)
  - "😴😴😴😴", "#LightAPR #ffxivap" ja tyhjä teksti → `False` (D, syötteessä 2026-12-12 olleet tapaukset)
- [ ] Keruuskriptissä ei ole `langs == ["fi"]` -vertailua `scripts/kieli.py`:n ulkopuolella.
- [ ] Tunnin keruuajo Actionsissa kestää alle 5 minuuttia.

## Pros and Cons of the Options

### A: `langs` on tasan `["fi"]`

- Hyvä: ei riippuvuuksia, ja tunnistus maksaa nolla laskenta-aikaa.
- Huono: noin 20 % suomenkielisistä jää pois ja noin 11 % mukaan tulevista on englantia. Ajuri 1 ei täyty.

### B: `["fi"]` ja englanninkielisten karsinta

- Hyvä: tunnistus vain noin 300 postaukselle tunnissa eikä 150 000:lle.
- Hyvä: englanti poistuu syötteestä.
- Huono: 20 % suomenkielisistä jää yhä pois, ja nämä ovat järjestelmällisesti juuri ne käyttäjät, joilla on englanninkielinen käyttöliittymä.
- Huono: sama riippuvuus kuin C:ssä, joten ylläpitosäästö on vain laskenta-ajassa, jolla ei ole hintavaikutusta.

### C: tunnistus ratkaisee, merkintä varalla

- Hyvä: korjaa molemmat virhesuunnat pitkissä teksteissä.
- Huono: riippuvuus, kynnysarvot ja suurempi laskentamäärä (ks. Consequences).
- Huono (havaittu 2026-12-13): lyhyet postaukset menevät läpi merkinnän varassa, ja niistä suurin osa ei ole suomea. 17 % syötteen ehdokkaista tuli tätä kautta.

### D: tunnistus ratkaisee, lyhyt teksti ei ole suomea

- Hyvä: syötteessä on vain postauksia, joiden suomen tunnistus näkee tekstistä.
- Hyvä: yksinkertaisempi kuin C, koska `langs`-kenttää ei käytetä.
- Huono: suomalaisten lyhyet postaukset ja tekstittömät kuvat putoavat pois.

Harkittu ja hylätty välimuoto: lyhyt postaus hyväksytään, jos samalta tililtä on tunnistettu suomenkielistä tekstiä. Vaatisi tilikohtaisen historian tila.json:iin, ja hyöty olisi vain noin 45 postausta 8 tunnissa.

## More Information

- Mittausmenetelmä: lingua 2.2.0, kaikki kielet. Väärät positiiviset suomi-tunnistukset olivat mittauksessa pääosin linkkejä ja tunnisteita, mistä syntyy siivousvaihe.
- **Mittaus 2026-12-13** (Jetstream-replay 8 h, 12.12. klo 14–22 UTC, [scripts/mittaa.py](../../scripts/mittaa.py), C:n säännöllä): suomeksi luokiteltiin 2 360 postausta, joista 386 (16 %) merkinnän varassa. Syöte-ehdokkaista (alkuperäiset) 163/934 (17 %) tuli merkinnän varassa. Niistä 119 oli tileiltä, joilla ei ollut otoksessa yhtään tunnistettua suomenkielistä postausta (esim. yksi tili 38 kertaa "Bernardino Mei #bernardinomei", gpose-tagit), ja 45 tileiltä, joilla oli. Lyhyistä 167:ssä ei ollut kirjaimia lainkaan. Kirjaimia sisältävistä 219:stä lingua tunnisti suomeksi (≥ 0,8) vain 32 ("Onnea!" 0,03, "Kiitos ♥️" 0,76).
- Syötteessä 2026-12-12 oli 5/30 postausta merkinnän varassa. Pitkästä tekstistä tunnistettu virhe samassa syötteessä: olutluettelo "Pohjala Velvet Winter - drunk [v nice] …" sai suomelle varmuuden 0,96. Sitä D ei korjaa, eikä kynnyksen nosto ole perusteltu yhden tapauksen takia.
- **Mittaus 2026-12-28** (Jetstream-replay 35,5 h, 8 840 suomeksi tunnistettua, joista 3 701 alkuperäistä): osissa tunnistaminen pudottaa 14, joista 9 alkuperäisiä. Alkuperäisistä 8 ei ole suomea (tamili, hindi, japani, englanninkielisiä nimiluetteloita), ja yksi on englanninkielinen laulu, jonka alussa on suomenkielinen virke. Vastauksista yksi oli aitoa suomea ("äläpä. tämähän se olis."). Vähintään 5 tykkäyksen postauksista putosi vain tamilinkielinen (0,12), ja seuraavaksi matalin sai 0,39. Kynnyksen `KYNNYS` nosto ei olisi auttanut, koska aitoja suomenkielisiä on samalla tasolla (0,96). `langs`-merkintä ei myöskään erota näitä: vähintään 5 tykkäyksen suomenkielisistä noin 100 oli merkitty muuksi kuin suomeksi.
- Palataan asiaan, jos (a) virittelydatassa näkyy syötteessä toistuvasti muuta kuin suomea, (b) lyhyiden postausten osuus kasvaa niin, että merkinnän varassa oleva osa on huomattava, tai (c) Bluesky alkaa tunnistaa kielen palvelinpuolella.
