# BiH-Delivery-Optimizer

Projekat A iz predmeta KN210 Uvod u vještačku inteligenciju (PMF Sarajevo, 2026/2027): planiranje dostave robe iz distributivnog centra u Konzum markete po Bosni i Hercegovini. Problem je heterogeneous fleet vehicle routing problem with time windows, s ograničenjima pristupa vozila.

## Pokretanje

Potreban je Python 3.11 ili noviji. Projekat ne koristi vanjske biblioteke.

Komande rade iz bilo kojeg foldera; ovdje su napisane za korijen repozitorija:

```bash
# aplikacija s mapom: pokreni pa otvori http://localhost:8000
python aplikacija.py

# algoritmi na instanci s 30 marketa (ispisuju trošak ili NEUSPJEH s listom kršenja)
python sa.py              # simulirano kaljenje
python tabu.py            # tabu pretraga

# provjere (završavaju s kodom 1 ako nešto padne)
python provjere/provjera_podataka.py     # podaci i početna rješenja, nezavisan proračun ruta
python provjere/provjera_algoritama.py   # optimum male instance, nezavisna provjera rješenja (oko minute)
python provjere/provjera_matrica.py      # cestovne matrice
python provjere/provjera_benchmark.py    # učitane benchmark instance
python provjere/provjera_eksperimenti.py # program za poređenje, s lažnim algoritmima
python provjere/provjera_aplikacije.py   # server aplikacije, s lažnim ORS-om i Nominatimom
python main.py                           # stari validator na početnom rješenju instance 30

# podaci (već su u repozitoriju, ovo služi za ponavljanje)
python generisi_podatke.py   # logistika_30.json i logistika_100.json iz pravila (seed 21122026)
python prikupi_osm.py        # ponovo preuzima OSM podatke (internet, oko 2,5 min)

# podešavanje parametara (tabu nekoliko minuta, SA oko 1,5 minut)
python podesavanje_tabu.py
python podesavanje_sa.py

# poređenje SA i tabua na svih 10 instanci (oko 13 min na 12 jezgara), pravi rezultati/
python eksperimenti.py
```

Za pravljenje nove instance u aplikaciji treba internet i besplatan openrouteservice ključ (https://account.heigit.org), upisan u fajl `ors_kljuc.txt` u korijenu repozitorija. Sve ostalo radi bez ključa i bez interneta.

## Struktura

| Datoteka | Opis |
|---|---|
| `ruta.py` | učitavanje instance i simulacija jedne rute iz matrica |
| `ocjena.py` | ocjena cijelog rješenja: trošak i sva prekršena ograničenja |
| `validator.py` | provjere ograničenja: posjete, flota, pristup, vrijeme, kapacitet |
| `susjedi.py` | male promjene rješenja: zamjena, premještanje, razmjena repova, promjena tipa vozila |
| `sa.py` | simulirano kaljenje |
| `tabu.py` | tabu pretraga |
| `podesavanje_tabu.py`, `podesavanje_sa.py` | izbor parametara na posebnim seedovima |
| `benchmark.py`, `benchmark/` | Solomon i Liu–Shen instance, najbolja objavljena rješenja i izvori |
| `eksperimenti.py`, `rezultati/` | poređenje algoritama, sva pokretanja (`pokretanja.csv`) i tabele (`tabele.md`) |
| `aplikacija.py`, `web/` | aplikacija s mapom: server i stranica (`maketa.js` crta mapu, `crtac.js` puteve ispod nje, `nova.js` je forma za novu instancu) |
| `pokretanje.py` | pokreće algoritam u posebnom procesu i javlja napredak aplikaciji |
| `nova_instanca.py` | nova instanca iz aplikacije: matrice iz openrouteservicea, ulice iz OSM-a, ostalo po pravilima generatora |
| `prikupi_puteve.py`, `putevi_bih.json`, `putevi.py` | mreža puteva iz OSM-a i Dijkstra, samo za crtanje ruta na mapi |
| `generisi_podatke.py` | generator logističkih podataka i početnog rješenja |
| `prikupi_osm.py` | preuzimanje OSM podataka o marketima i ulicama (Nominatim) |
| `main.py` | učitava instancu i pokreće validator na početnom rješenju |
| `provjere/` | provjere podataka, algoritama, matrica, benchmarka i poređenja |
| `kandidati_158.csv`, `lokacije_*.csv`, `matrix_30_*.json`, `*_100_*.csv`, `osm_marketi_100.json`, `logistika_*.json` | podaci, opisani u [PODACI.md](PODACI.md) |
| `DNEVNIK.md` | datirani dnevnik odluka |
| `STATUS.md` | trenutno stanje i plan |

## Izjava o upotrebi alata vještačke inteligencije

Projekat je rađen uz pomoć AI asistenata: do 10.12.2026. korišten je ChatGPT, a od 11.12.2026. Claude (Anthropic).

| Dio projekta | Alat | Za šta je korišten |
|---|---|---|
| Plan i izvori podataka | ChatGPT | prijedlozi plana rada i izvora |
| Logistički podaci | ChatGPT, zatim Claude | prva verzija podataka, zatim generator po pravilima |
| Simulacija rute, SA i tabu | ChatGPT, Claude | pisanje koda, ispravljanje grešaka, podešavanje parametara |
| Benchmark i poređenje | Claude | učitavanje instanci i program za eksperimente |
| Provjere | Claude | pisanje provjera i pregled koda |
| Aplikacija s mapom | Claude | prototipi dizajna, server i stranica |
| Dokumentacija | ChatGPT, Claude | pomoć pri pisanju |

Kod se provjerava programima iz foldera `provjere/`.

**Šta je promijenjeno ili odbačeno:**

- Prvi logistički podaci su zamijenjeni, jer su prozori bili izvedeni iz početnog rješenja, a pristup dodijeljen slučajno.
- Prva tabu pretraga birala je među 30 slučajnih susjeda i na instanci sa 100 marketa nije našla nijedno poboljšanje. Sada skuplja dopustive susjede.
- Od 12 prototipa aplikacije izabran je jedan, a okretanje makete mišem je odbačeno jer je bilo sporo.

Ostale odluke su u [DNEVNIK.md](DNEVNIK.md).
