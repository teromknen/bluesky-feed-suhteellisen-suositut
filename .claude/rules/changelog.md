---
paths:
  - "scripts/ajo.py"
  - "scripts/kuvaus.py"
  - "CHANGELOG.md"
  - "README.md"
---

# CHANGELOG

- CHANGELOG.md kirjaa vain syötteen käyttäjälle näkyvät muutokset: mitä listalla näkyy, järjestys, päivitysajat, syötteen kuvaus. Ei sisäisiä muutoksia (skriptit, dokumentit, ADR:t, testit), ellei niillä ole näkyvää vaikutusta.
- Kirjoita syötteen käyttäjälle, ei kehittäjälle: ei kaavoja eikä parametrinimiä, vaan mitä muuttuu ja miksi. Tekstistä voidaan myöhemmin koota julkinen sivu.
- Versio `vuosi.pää.korjaus`: pää kasvaa, kun sääntö tai näkyvä toiminta muuttuu, korjaus, kun näkyvä vika korjataan. Päivämäärä otsikkoon.
- Merkintä samassa commitissa kuin muutos. Kun pää kasvaa, aja myös `uv run scripts/kuvaus.py` (aikaleima kuvaukseen).
