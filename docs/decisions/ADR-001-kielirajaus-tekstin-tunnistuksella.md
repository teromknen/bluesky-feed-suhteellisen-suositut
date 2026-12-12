---
status: accepted
date: 2026-12-10
decision-makers: Tero
consulted: Claude (mittaukset)
informed: "-"
---

# Rajataan kieli tekstistä tunnistamalla eikä `langs`-merkinnällä

## Context and Problem Statement

Syöte näyttää suomenkielisiä postauksia. Alkuperäinen reunaehto (CLAUDE.md, 2026-12-10) hyväksyi vain postaukset, joiden `langs`-kenttä on tasan `["fi"]`. Bluesky-sovellus täyttää `langs`-kentän postauksen kieliasetuksesta, ja oletus tulee käyttöliittymän kielestä. Merkintä kertoo siis käyttäjän asetuksista, ei tekstin kielestä.

Mittaus 2026-12-10 ([suunnitelma, kohta 5](../suunnitelma.md), [scripts/mittaa_kieli.py](../../scripts/mittaa_kieli.py)) osoitti merkinnän epäluotettavaksi molempiin suuntiin:

- Ohi menee noin 20 % aidoista suomenkielisistä postauksista (6 h otoksessa noin 340 postausta ja 130 tiliä, botit karsittuina). Suurin osa on merkitty `["en"]`, osa on merkitty `["sv"]` tai jätetty ilman merkintää.
- `["fi"]`-merkityistä alkuperäisistä postauksista 11 % (350/3 211) on varmasti englantia, esimerkiksi uutisotsikoita, jotka suomalaisen käyttöliittymän käyttäjä on postannut englanniksi.

Miten syöte rajataan niin, että lukija saa suomenkielisiä postauksia?

## Decision Drivers

1. **Syötteen osuvuus:** syötteessä on suomenkielisiä postauksia, ei englantia, eikä suomenkielisiä jää systemaattisesti pois.
2. **Hinta 0 €:** reunaehto (CLAUDE.md). Rajaus tehdään keruuajossa GitHub Actionsissa, ei maksullisessa palvelussa.
3. **Ylläpidettävyys:** toissijainen, ja tästä voidaan joustaa.

## Considered Options

- A: `langs` on tasan `["fi"]` (nykyinen)
- B: `langs` on tasan `["fi"]`, ja tunnistus karsii englanniksi tunnistetut
- C: tunnistettu kieli ratkaisee, ja `["fi"]`-merkintä on varalla liian lyhyille teksteille

## Decision Outcome

Valitaan C. Se on ainoa vaihtoehto, joka korjaa osuvuuden (ajuri 1) molempiin suuntiin. B poistaa englannin mutta jättää 20 % suomenkielisistä edelleen pois. Hintaan (ajuri 2) C ei vaikuta: tunnistus vie noin 0,2 ms postausta kohden, eli noin 30 s tunnin dataa kohden Actionsissa. Ylläpidettävyydestä (ajuri 3) joustetaan, koska siihen tulee yksi riippuvuus ja kaksi viritettävää kynnysarvoa.

### Consequences

- Hyvä: lisää syötteeseen noin 20 % aitoja suomenkielisiä postauksia ja noin 130 tiliä, joiden käyttöliittymä on muun kuin suomen kielinen.
- Hyvä: poistaa noin 11 % `["fi"]`-merkityistä, jotka ovat englantia.
- Huono: uusi riippuvuus `lingua-language-detector`. Se on Rust-pohjainen ja toimitetaan valmiina wheeleinä, joten kääntämistä ei tarvita.
- Huono: tunnistus ajetaan kaikille postauksille (noin 150 000 tunnissa), ei vain `["fi"]`-merkityille. Keruuajon kesto kasvaa noin 1,5 minuutista noin 2–2,5 minuuttiin.
- Huono: kynnysarvot (varmuus 0,8 ja vähimmäispituus 15 merkkiä) on valittu 6 tunnin otoksella. Ne voivat vaatia viritystä.
- Neutraali: merkinnättömistä suomenkielisistä postauksista suurin osa on botteja (6 h otoksessa 312 postausta). Ne tulevat kandidaateiksi, mutta suhdelukumittari ja tykkäysten vähimmäisraja karsivat ne, koska boteilla ei ole tykkäyksiä.
- Seuranta: CLAUDE.md:n reunaehto ja suunnitelman Mittari-osio päivitetään viittaamaan tähän ADR:ään.

## Implementation Plan

- **Affected paths:**
  - `scripts/kieli.py` (uusi): yksi funktio `on_suomea(text: str, langs: list[str] | None) -> bool` ja kynnysvakiot.
  - Tuleva keruuskripti: kutsuu funktiota `on_suomea` jokaiselle `app.bsky.feed.post`-create-tapahtumalle. Jetstream-yhteyden käsittely seuraa mallia [scripts/mittaa.py](../../scripts/mittaa.py) (`ping_interval=None`, jatko cursorista).
  - `tests/test_kieli.py` (uusi).
  - [CLAUDE.md](../../CLAUDE.md): Rajaus-kohta.
  - [docs/suunnitelma.md](../suunnitelma.md): Mittari-osio.
- **Dependencies:** `lingua-language-detector>=2.2,<3` (testattu 2.2.0).
- **Algoritmi:**
  1. Siivous: poista regexillä `(https?://\S+|\S+\.\S+/\S*|[#@]\S+)` ja trimmaa. Sama regex kuin mittauksessa.
  2. Jos siivottu teksti on alle `MIN_PITUUS = 15` merkkiä, palauta `langs == ["fi"]`.
  3. Muuten palauta `detector.compute_language_confidence(siivottu, Language.FINNISH) >= KYNNYS`, missä `KYNNYS = 0.8`. `langs` ei vaikuta tulokseen.
- **Patterns to follow:**
  - Detektori luodaan kerran moduulitasolla: `LanguageDetectorBuilder.from_all_languages().with_preloaded_language_models().build()`. Kaikki kielet ovat mukana, koska rajattu kielijoukko lisää vääriä suomi-tunnistuksia.
  - Suurille erille voi käyttää rinnakkaista metodia `compute_language_confidence_values_in_parallel` tai vastaavaa.
- **Patterns to avoid:**
  - Älä käytä low accuracy -tilaa: lyhyet postaukset ovat sille liian vaikeita.
  - Älä yhdistä tunnistusta ja merkintää OR-ehdolla (`langs == ["fi"] or tunnistettu`), koska se palauttaa englanninkieliset `["fi"]`-postaukset.
  - Älä lisää erillistä bottisuodatusta tähän: se kuuluu mittariin (vähimmäistykkäysraja).
- **Configuration:** ei ympäristömuuttujia. Kynnysarvot ovat vakioita tiedostossa `scripts/kieli.py`.
- **Migration steps:** keruuta ei vielä ole, joten siirtymää ei tarvita.

### Verification

- [ ] `uv run pytest tests/test_kieli.py` menee läpi, ja testit kattavat ainakin nämä tapaukset (mittausdatasta):
  - `["en"]` + "Ei vaan te ette näy mulle fiidissä. En tiedä mitä on tapahtunut." → `True`
  - `["sv"]` + "Mistä tuo oikeuskansleri haki tuon määritelmän jääviydelle?" → `True`
  - `["fi"]` + "Europe could not withstand more than a week: Estonia doubts NATO will be ready" → `False`
  - `["fi"]` + "Moi!" → `True` (lyhyt, merkintä ratkaisee)
  - `["en"]` + "Moi!" → `False`
  - `["fi"]` + pelkkä linkki tai tunniste → `True` (siivottuna lyhyt)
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

- Hyvä: korjaa molemmat virhesuunnat.
- Huono: riippuvuus, kynnysarvot ja suurempi laskentamäärä (ks. Consequences).

## More Information

- Mittausmenetelmä: lingua 2.2.0, kaikki kielet. Väärät positiiviset suomi-tunnistukset olivat mittauksessa pääosin linkkejä ja tunnisteita, mistä syntyy siivousvaihe.
- Palataan asiaan, jos (a) virittelydatassa näkyy syötteessä toistuvasti muuta kuin suomea, (b) lyhyiden postausten osuus kasvaa niin, että merkinnän varassa oleva osa on huomattava, tai (c) Bluesky alkaa tunnistaa kielen palvelinpuolella.
