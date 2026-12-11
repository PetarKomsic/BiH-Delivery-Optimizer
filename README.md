# BiH-Delivery-Optimizer

Projekat A iz predmeta KN210 Uvod u vještačku inteligenciju (PMF Sarajevo, 2026/2027): planiranje dostave robe iz distributivnog centra u Konzum markete po Bosni i Hercegovini. Problem je heterogeneous fleet vehicle routing problem with time windows, s ograničenjima pristupa vozila.

## Pokretanje

Potreban je Python 3.11 ili noviji. Projekat za sada ne koristi vanjske biblioteke.

Komande se pokreću iz korijena repozitorija:

```bash
# provjera početnog rješenja za instancu s 30 marketa
python main.py            # ili: uv run main.py

# provjera cestovnih matrica (omjer s vazdušnom udaljenošću, asimetrija, bliske lokacije)
python provjere/provjera_matrica.py
```

`main.py` ispisuje da li je početno rješenje dopustivo, a ako nije, svako prekršeno ograničenje.

## Struktura

| Datoteka | Opis |
|---|---|
| `main.py` | učitava instancu i pokreće validator na početnom rješenju |
| `validator.py` | provjere ograničenja: posjete, flota, pristup, vrijeme, kapacitet |
| `provjere/provjera_matrica.py` | provjere cestovnih matrica |
| `kandidati_158.csv`, `lokacije_*.csv`, `matrix_30_*.json`, `*_100_*.csv`, `logistika_*.json` | podaci, opisani u [PODACI.md](PODACI.md) |
| `DNEVNIK.md` | datirani dnevnik odluka |
| `STATUS.md` | trenutno stanje i plan |

## Izjava o upotrebi alata vještačke inteligencije

- **ChatGPT (od početka projekta do 10.12.2026):**
  - planiranje projekta i prikupljanje informacija o izvorima podataka,
  - generiranje logističkih podataka (`logistika_30.json`, `logistika_100.json`): količine, vremena istovara, vremenski prozori, ograničenja pristupa, flota i početne rute,
  - pisanje i optimizacija koda, ispravljanje grešaka.
- **Claude (Anthropic), od 11.12.2026:** s ChatGPT-a sam prešao na Claude. Korišten za:
  - pregled postojećeg koda i podataka,
  - nezavisnu provjeru početnih rješenja iz matrica,
  - testiranje validatora na namjerno pokvarenim rješenjima i manje ispravke u `validator.py` i `main.py`,
  - ručnu provjeru ruta u Google Maps i provjeru bliskih lokacija u OSM-u,
  - skriptu `provjere/provjera_matrica.py`,
  - preimenovanje datoteka i polja s novcem, dokumentaciju (`PODACI.md`, ovaj README, unosi u DNEVNIK i STATUS od 11.12.2026),
  - smjernice za dalji rad. Logiku validatora i algoritama pišem sam.

Kod koji je predložio AI alat pregledan je i testiran prije unosa u repozitorij. Šta je od prijedloga promijenjeno ili odbačeno bilježi se u DNEVNIK.md.
