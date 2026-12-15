# Muutosloki

Syötteen käyttäjälle näkyvät muutokset: mitä listalla näkyy, missä järjestyksessä ja milloin se päivittyy. Versio on muotoa `vuosi.pää.korjaus`.

## 2026.6.1 (2026-12-15)

- Sama juttu tunnistetaan samaksi, vaikka se olisi jaettu lahjalinkkinä tai sovelluksen jakolinkkinä (esim. Helsingin Sanomat, Suomen Kuvalehti, YouTube). Aiemmin sama juttu saattoi näkyä listalla kahdesti, jos linkin lopussa oli eri jakotunniste.

## 2026.6.0 (2026-12-13)

- Listalle pääsee vain postaus, jonka tekstistä tunnistaa suomen. Aiemmin hyvin lyhyet postaukset, kuten pelkät emojit, hashtagit tai tekstittömät kuvat, pääsivät listalle, jos postaajan sovellus oli merkinnyt ne suomeksi. Merkintä ei kerro kielestä luotettavasti, ja listalle nousi postauksia, joissa ei ole suomea. Haittapuoli: myös suomalaisten hyvin lyhyet postaukset, kuten "Onnea!", ja tekstittömät kuvat jäävät pois.

## 2026.5.0 (2026-12-12)

- Listan kärki kiertää nopeammin. Kun postaus on ollut kymmenen kärjessä, se väistyy vähitellen uusien tieltä. Aiemmin sama postaus saattoi pysyä kärjessä tuntikausia, ja muut jäivät sen alle. Poikkeuksellisen suosittu postaus saa yhä pysyä kärjessä pidempään kuin tavallinen.

## 2026.4.0 (2026-12-12)

- Postaukset vanhenevat listalla nopeammin, joten kärki vaihtuu tiheämmin. Aiemmin sama postaus saattoi pysyä kärjessä koko päivän, koska se keräsi tykkäyksiä koko ajan.

## 2026.3.0 (2026-12-12)

- Aikuissisällön tunnistus hashtagien perusteella on laajempi: noin 1 300 englanninkielistä aikuistagia, mukana Blueskyn omat (esim. #kinksky, #skyafterdark). Suomenkielinen teksti ja englanninkieliset aikuistagit eivät enää pääse listalle.
- Tagin pitää osua sanaan tarkasti. Esimerkiksi säähavaintojen #CumulusMX ja tagi #gay eivät enää pudota postausta.

## 2026.2.0 (2026-12-12)

Syöte painottaa nyt pieniä tilejä. Tarkoitus on tuoda esille tilejä, joita ei muuten näkisi.

- Kaksi kertaa isomman tilin pitää saada 2,5 kertaa enemmän tykkäyksiä päästäkseen samalle viivalle. Aiemmin riitti kaksi kertaa enemmän.
- Tuoreus painaa vähemmän. Aiemmin kärkeen pääsivät tuoreimmat postaukset, ja ne olivat yleensä isoilta tileiltä, koska isot tilit keräävät tykkäykset nopeimmin.
- Samalta tililtä näkyy enintään yksi postaus, se jolla on parhaat pisteet.
- Kun useampi jakaa saman linkin, listalla näkyy vain ensimmäinen jakaja, jonka postaus on saanut vähintään viisi tykkäystä.
- Kuvaus kertoo, että syöte on nuori ja milloin sen sääntöä on viimeksi muutettu.

## 2026.1.1 (2026-12-12)

- Syöte päivittyy tunnin välein klo 6–23 Suomen aikaa. Ensimmäisenä päivänä tuntipäivitys ei käynnistynyt luotettavasti.

## 2026.1.0 (2026-12-11)

Syöte julkaistu.

- Suomenkieliset postaukset viimeisen 16 tunnin ajalta, vastaukset eivät ole mukana. Kieli tunnistetaan tekstistä, ei postaajan kielivalinnasta.
- Järjestys: tykkäykset suhteessa postaajan seuraajamäärään, tuoreempi postaus painaa enemmän.
- Postauksella pitää olla vähintään viisi tykkäystä.
- Aikuissisällöksi merkityt postaukset ja tilit sekä estolistan tilit eivät ole mukana.
- Listalla 30 postausta.
