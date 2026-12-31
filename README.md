# BiH-Delivery-Optimizer

Projekat A iz predmeta KN210 Uvod u vještačku inteligenciju (PMF Sarajevo, 2026/2027): planiranje dostave robe iz distributivnog centra u Konzum markete po Bosni i Hercegovini. Problem je heterogeneous fleet vehicle routing problem with time windows, s ograničenjima pristupa vozila.

**Aplikacija radi i bez instalacije: https://petarkomsic.github.io/BiH-Delivery-Optimizer/**

GitHub Pages ne može pokretati server, pa tu isti Python kod radi u pregledniku, pomoću [Pyodidea](https://pyodide.org) (`src/u_pregledniku.py`, `web/python.js`). Isti seed daje isti rezultat kao i na računaru. Stranica se sama objavi poslije svakog pusha na `main` (`.github/workflows/stranica.yml`).

## Pokretanje

Potreban je Python 3.11 ili noviji. Projekat ne koristi vanjske biblioteke, osim skripte za slike iz seminarskog rada:

```bash
# slike 1, 3, 4 i 5 u rezultati/slike/ (nekoliko minuta)
uv run --with matplotlib python src/slike.py
```

Komande rade iz bilo kojeg foldera; ovdje su napisane za korijen repozitorija:

```bash
# aplikacija s mapom: pokreni pa otvori http://localhost:8000
python src/aplikacija.py

# algoritmi na instanci s 30 marketa (ispisuju trošak ili NEUSPJEH s listom kršenja)
python src/sa.py              # simulirano kaljenje
python src/tabu.py            # tabu pretraga

# provjere (završavaju s kodom 1 ako nešto padne)
python provjere/provjera_podataka.py     # početna rješenja, nezavisnim računom ruta i ograničenja
python provjere/provjera_algoritama.py   # optimum male instance i namjerno pokvarena rješenja
python provjere/provjera_matrica.py      # cestovne matrice

# podaci (već su u repozitoriju, ovo služi za ponavljanje)
python src/generisi_podatke.py   # logistika_30.json i logistika_100.json iz pravila (seed 21122026)
python src/prikupi_osm.py        # tabela marketi_osm.csv iz sačuvanog OSM odgovora (ako odgovora nema, preuzima ga, oko 4 min)

# podešavanje parametara (oba algoritma, oko 2 minute na 12 jezgara)
python src/podesavanje.py        # ispis je sačuvan u rezultati/podesavanje.txt

# poređenje SA i tabua na svih 10 instanci (oko 13 min na 12 jezgara), pravi rezultati/
python src/eksperimenti.py

# krive za graf napretka u aplikaciji (oko 1 min na 12 jezgara), pravi rezultati/tokovi.json
python src/pokretanje.py

# koliko poređenje zavisi od parametara (oko 20 min na 12 jezgara), pravi rezultati/osjetljivost.md
python src/osjetljivost.py
```

Za pravljenje nove instance u aplikaciji treba internet i besplatan openrouteservice ključ (https://account.heigit.org), upisan u fajl `ors_kljuc.txt` u korijenu repozitorija. Na GitHub Pages ključ se upisuje u formu, šalje se samo openrouteserviceu i ne sprema se. Sve ostalo radi bez ključa i bez interneta.

## Struktura

```text
src/        Python kod: algoritmi, generator podataka, eksperimenti i server aplikacije
web/        stranica aplikacije (HTML, CSS, JavaScript)
data/       podaci, cestovne matrice i benchmark instance
provjere/   programi koji provjeravaju matrice, početna rješenja i algoritme
rezultati/  poređenje SA i tabua (pokretanja.csv, tabele.md), podešavanje, osjetljivost, krive za graf (tokovi.json) i slike za rad
docs/       seminarski rad, dnevnik odluka, opis podataka i trenutno stanje
```

| Kod u `src/` | Opis |
|---|---|
| `ruta.py` | učitavanje instance i simulacija jedne rute iz matrica |
| `ocjena.py` | ocjena cijelog rješenja: trošak i sva prekršena ograničenja |
| `pocetno.py` | početno rješenje: iz JSON-a ili pohlepno napravljeno |
| `susjedi.py` | male promjene rješenja: zamjena, premještanje, razmjena repova, promjena tipa vozila |
| `sa.py` | simulirano kaljenje |
| `tabu.py` | tabu pretraga |
| `podesavanje.py` | izbor parametara za SA i tabu na posebnim seedovima |
| `benchmark.py` | učitavanje Solomon i Liu–Shen instanci iz `data/benchmark/` |
| `eksperimenti.py` | poređenje algoritama, pravi folder `rezultati/` |
| `osjetljivost.py` | isto poređenje s drugim parametrima, da se vidi koliko rezultat zavisi od njih |
| `slike.py` | slike 1, 3, 4 i 5 za seminarski rad; jedina skripta kojoj treba matplotlib |
| `aplikacija.py` | server aplikacije s mapom |
| `u_pregledniku.py` | aplikacija bez servera, za GitHub Pages |
| `pokretanje.py` | pokreće algoritam u posebnom procesu i javlja napredak aplikaciji |
| `nova_instanca.py` | nova instanca iz aplikacije: matrice iz openrouteservicea, ulice iz OSM-a, ostalo po pravilima generatora |
| `putevi.py` | Dijkstra po mreži puteva iz `data/putevi_bih.json`, samo za crtanje ruta na mapi |
| `generisi_podatke.py` | generator logističkih podataka |
| `prikupi_osm.py` | OSM podaci o marketima i ulicama (Nominatim), pravi tabelu `marketi_osm.csv` |

U `web/` `app.js` vodi stranicu, `maketa.js` crta mapu, `crtac.js` puteve ispod nje, `graf.js` graf napretka, a `nova.js` je forma za novu instancu.

Dokumentacija: [seminarski rad](docs/Seminarski%20rad%20-%20Uvod%20u%20AI.pdf), [video](https://youtu.be/cRKKCVRvUNc), [dnevnik odluka](docs/DNEVNIK.md), [podaci](docs/PODACI.md), [stanje i plan](docs/STATUS.md).

## Izjava o upotrebi alata vještačke inteligencije

Projekat je rađen uz pomoć AI asistenata: do 10.12.2026. korišten je ChatGPT, a od 11.12.2026. Claude (Anthropic). Za dodatni pregled koda korišteni su i DeepSeek i MiMo.

| Dio projekta | Alat | Za šta je korišten |
|---|---|---|
| Plan i izvori podataka | ChatGPT | prijedlozi plana rada i izvora |
| Logistički podaci | ChatGPT, zatim Claude | prva verzija podataka, zatim generator po pravilima |
| Validator, simulacija rute, ocjena i kaljenje | ja, ChatGPT, Claude | miješano: dio koda sam pisao sam, a dio AI asistenti |
| Prva tri poteza | ja, Claude | zamjenu, premještanje i promjenu tipa (`susjedi.py`) pisao sam uz Claudeovu pomoć |
| Početno rješenje, razmjena repova, podešavanje i osjetljivost | Claude | napisao `pocetno.py`, četvrti potez u `susjedi.py`, `podesavanje.py` i `osjetljivost.py` |
| Tabu pretraga | Claude | napisao `tabu.py` poslije mojih odgovora na pitanja, dijelom prema kodu kaljenja; kod sam poslije ručno provjerio |
| Benchmark i poređenje | Claude | učitavanje instanci i program za eksperimente |
| Provjere | Claude | pisanje provjera i pregled koda |
| Dodatni pregled koda | DeepSeek, MiMo | DeepSeek je našao dvije greške u dijelu za nove instance, a MiMo netačan opis u `tabu.py`; sve je ispravljeno |
| Aplikacija s mapom | Claude | prototipi dizajna, server i stranica |
| Kasnija dorada koda | Claude | preradio i pojednostavio raniji Python kod |
| Dokumentacija | ChatGPT, Claude | Claude je pisao i skraćivao dnevnik po mojim uputama; pomoć ChatGPT-a i Claudea oko ostale dokumentacije |
| Seminarski rad | Claude | napisao tekst na osnovu mojih odgovora, koda i dnevnika; provjerio brojke i izvore, napravio slike i tabele i složio raspored poglavlja. Dio rečenica sam u ranijoj fazi prepravljao, a konačnu verziju sam pregledao |

Kod nastao prije tabu pretrage (validator, simulacija rute, ocjena, prva tri poteza i simulirano kaljenje) je miješan: nešto sam pisao sam, a nešto AI asistenti. O tabu pretrazi sam prvo odgovarao na pitanja u web verziji Claudea, a zatim je Claude po mom zahtjevu napisao `tabu.py`, dijelom preuzimajući iz simuliranog kaljenja na kojem sam radio; kod sam poslije ručno provjerio. Claude je napisao i generator podataka, početno rješenje, razmjenu repova, podešavanje i osjetljivost, program za eksperimente, provjere i aplikaciju, a kasnije je preradio i pojednostavio i raniji Python kod. Ja sam pratio rad, testirao i tražio ispravke, a konačne odluke sam donosio ja.

Kod se provjerava programima iz foldera `provjere/`.

**Šta je promijenjeno ili odbačeno:**

- Prvi logistički podaci su zamijenjeni, jer su prozori bili izvedeni iz početnog rješenja, a pristup dodijeljen slučajno.
- Prva tabu pretraga birala je među 30 slučajnih susjeda i na instanci sa 100 marketa nije našla nijedno poboljšanje. Sada skuplja dopustive susjede.
- Od 12 prototipa aplikacije izabran je jedan, a okretanje makete mišem je odbačeno jer je bilo sporo.

Ostale odluke su u [DNEVNIK.md](docs/DNEVNIK.md).

## Moguća proširenja

Ovo nije implementirano niti mjereno.

- **Rust:** ocjena rješenja poziva se za svakog susjeda, pa bi njeno prepisivanje u Rust (npr. preko PyO3) moglo ubrzati pretragu.
- **Kvantno računanje:** pojednostavljen i vrlo mali primjer rutiranja može se zapisati za kvantne algoritme (npr. QAOA). Za instance ove veličine to danas nije praktično i nije dokazano da bi bilo brže od klasičnih metoda.
