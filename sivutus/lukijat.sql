-- Syötteiden yhteinen D1-tietokanta syotteet-lukijat.
-- ADR: docs/decisions/ADR-006-lukijamaarat-syotteittain.md
CREATE TABLE IF NOT EXISTS lukijat (
  paiva  TEXT NOT NULL,     -- Suomen päivä, 2027-01-10
  syote  TEXT NOT NULL,     -- suhteellisen-suositut
  lukija TEXT NOT NULL,     -- tiiviste
  katsoi INTEGER NOT NULL,  -- 0 = vain ladannut, 1 = katsonut
  PRIMARY KEY (paiva, syote, lukija)
) WITHOUT ROWID;
