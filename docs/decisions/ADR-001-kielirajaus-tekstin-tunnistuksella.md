---
status: accepted
date: 2026-12-10
---

# Kieli tunnistetaan tekstistä, ei `langs`-merkinnästä

## Tausta

Syöte näyttää suomenkielisiä postauksia. Postauksen `langs`-merkintä tulee sovelluksen asetuksista eikä kerro luotettavasti tekstin kieltä: mittauksessa noin 20 % suomenkielisistä postauksista oli merkitty muuksi, ja 11 % suomeksi merkityistä oli englantia.

## Päätös

Kieli tunnistetaan postauksen tekstistä [lingua](https://pypi.org/project/lingua-language-detector/)-kirjastolla. Merkintää ei käytetä. Alle 15 merkin teksti ei riitä tunnistukseen, joten sitä ei lasketa suomeksi. Linkit, maininnat ja hashtagit jätetään pois ennen tunnistusta.

Hylätyt vaihtoehdot: pelkkä merkintä sekä merkintä lyhyiden tekstien varamenetelmänä. Molemmat toivat syötteeseen muuta kuin suomea.

## Seuraukset

- Mukaan pääsevät myös ne, joiden sovellus on muun kuin suomen kielinen.
- Lyhyet postaukset, kuten "Onnea!", ja tekstittömät kuvat jäävät pois.

## Muutokset

- 2026-12-13: merkintä poistettiin myös lyhyiden tekstien varamenetelmästä.
- 2026-12-28: kieli tarkistetaan lisäksi tekstin osista, koska muunkielinen teksti saattoi näyttää kokonaisuutena suomelta.
