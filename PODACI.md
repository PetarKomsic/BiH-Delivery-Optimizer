# Podaci

Opis svih datoteka s podacima, njihovog izvora, formata i provjera.

## 1. Lokacije

**Izvor:** OpenStreetMap, izvoz preko Overpass Turba, 16.11.2026. Traženi su objekti s nazivom ili brendom Konzum unutar Bosne i Hercegovine. Izvoz bez limita dao je 159 zapisa.

**Duplikat:** točka Maxi Konzuma u Ilijašu (node 2038703361) i obris zgrade (way 194066758) označavaju isti objekt. Zadržana je točka s adresom, pa je ostalo 158 kandidata.

**Distributivni centar:** Kamenolom 10, Blažuj, Ilidža (43.83524860448132, 18.264567158809943). Na toj adresi Konzum navodi sjedište i poslovnicu 0292. Centar se koristi samo kao polazište simulacije i nije stvarno skladište.

Datoteke su do 11.12.2026 bile `konzum1.csv`, `konzum.csv` i `konzum2.csv`.

| Datoteka | Sadržaj |
|---|---|
| `kandidati_158.csv` | svih 158 kandidata (127 OSM node-ova i 31 way) i red za centar |
| `lokacije_100.csv` | instanca sa 100 marketa i red za centar |
| `lokacije_30.csv` | instanca s 30 marketa i red za centar |

Kolone: `@type` (node, way ili depot), `@id` (OSM ID), `name`, `brand`, `addr:city`, `addr:street`, `addr:housenumber`, `@lat`, `@lon`. Centar je zadnji red, s ID-jem `DEPOT`.

**Izbor marketa za instance:** instanca sa 100 marketa sadrži prvih 100 OSM node-ova sortiranih po OSM ID-ju. Instanca s 30 marketa sadrži prvih 30 od njih, pa je podskup instance sa 100. Way objekti (obrisi zgrada, 31 zapis) nisu uključeni. Među njima su i neki veći marketi (Super Konzum), što treba imati na umu kao ograničenje uzorka.

**Ograničenja:**
- Kod dijela zapisa nedostaje adresa (u instanci sa 100 marketa ulicu ima 23 od 100), pa uparivanje sa službenim popisom Konzuma još nije završeno.
- Dva para lokacija su vrlo blizu (vidi tačku 4.4).

## 2. Udaljenosti i vremena vožnje

**Servis:** openrouteservice Matrix API, profil `driving-car`, jedinice km. Verzija servisa je 10.1.0, OSM graf je od 08.11.2026 (podaci iz `metadata` u `matrix_30_response.json`).

Svaka tačka se spaja na najbliži put. Udaljenost spajanja je u `snapped_distance` i za instancu s 30 marketa iznosi od 6 do 41 m.

| Datoteka | Sadržaj |
|---|---|
| `matrix_30_request.json` | poslani zahtjev za centar i 30 marketa, koordinate u redoslijedu [lon, lat] |
| `matrix_30_response.json` | odgovor servisa: `distances[i][j]` u km, `durations[i][j]` u sekundama, od tačke i do tačke j |
| `udaljenosti_100_km.csv` | matrica 101 × 101, km |
| `vremena_100_s.csv` | matrica 101 × 101, sekunde |

U CSV matricama prvi red i prva kolona su ID-jevi. Red je polazište, a kolona odredište. Za 100 marketa upit je podijeljen u četiri bloka.

Matrica za 30 marketa nema ID-jeve. Indeks 0 je centar, a indeksi 1–30 idu redom kao marketi u `lokacije_30.csv`. Matrica je identična odgovarajućem dijelu matrice za 100 (najveća razlika 0,0 km), pa se za obje instance mogu koristiti CSV matrice.

Udaljenost i vrijeme od A do B ne moraju biti isti kao od B do A. Ista matrica `driving-car` koristi se za kombi i kamion.

## 3. Logistički podaci (`logistika_30.json`, `logistika_100.json`)

Generirani 16.11.2026 uz pomoć ChatGPT-a, sa seedom 16112026. Kod generatora nije u repozitoriju. Količine nisu javno dostupne, pa su određene pretpostavkama ispod.

**Jedinice:** vrijeme u sekundama od ponoći, roba u kg, udaljenost u km, novac u BAM. Polja s novcem završavaju na `_bam`, a `trosak_po_km` je cijena u BAM po pređenom kilometru. Do 11.12.2026 polja `fiksni_trosak_bam` i `trosak_bam` zvala su se `fiksni_trosak_km` i `trosak_km`, što se lako miješalo s kilometrima.

**Struktura:**
- `centar`: `otvara_s` i `zatvara_s`, radno vrijeme 06:00–18:00 (21600–64800 s).
- `flota`: za svaki tip `kapacitet_kg`, `fiksni_trosak_bam`, `trosak_po_km` i `broj`.
- `marketi[]`: `id`, `kolicina_kg`, `istovar_s`, `dozvoljena_vozila`, `termin_od_s` i `termin_do_s`.
- `pocetne_rute[]`: početno dopustivo rješenje. Za svaku rutu `vozilo_id`, `tip`, `polazak_s`, `povratak_s`, `teret_kg`, `udaljenost_km` i `trosak_bam`. Za svaku dostavu `dolazak_s` i `pocetak_istovara_s`.

**Pretpostavke:**

| | Kombi | Kamion |
|---|---|---|
| Kapacitet | 1.100 kg | 4.500 kg |
| Fiksni trošak | 45 BAM | 90 BAM |
| Trošak po km | 0,65 BAM | 1,20 BAM |
| Broj (30 / 100 marketa) | 4 / 10 | 7 / 20 |

- Flota ima jedno rezervno vozilo po tipu iznad broja korištenog u početnom rješenju.
- Količine: 150–600 kg za markete do kojih smije samo kombi, 250–1.500 kg za ostale, u koracima od 25 kg.
- Istovar traje 8 minuta plus 1 minutu na svakih započetih 75 kg. Primjer: 725 kg → 8 + ⌈725/75⌉ = 18 min.
- Ograničenje „samo kombi" simulira skučen prilaz i ima ga 6 od 30, odnosno 22 od 100 marketa. Dodijeljeno je slučajno, a ne prema stvarnoj uličnoj situaciji.
- Vremenski prozori traju 1,5–2,5 h i razlikuju se između marketa. Postavljeni su oko planiranog početka istovara u početnom rješenju i zaokruženi na četvrt sata. Zato u početnom rješenju istovar uvijek počinje 1–30 min nakon otvaranja prozora i nijedno vozilo ne čeka.
- Isti market ima iste količine i pristup u obje instance, ali prozori se razlikuju (23 od 30), jer su prozori izvedeni iz početnog rješenja svake instance.
- Vrijeme vožnje po dionici zaokružuje se naviše na cijelu sekundu.
- Pauze vozača nisu u modelu.

**Početna rješenja:**

| Instanca | Rute | Kombi | Kamion | Ukupni trošak | Zadnji povratak |
|---|---|---|---|---|---|
| 30 marketa | 9 | 3 | 6 | 4.009,96 BAM | 17:15:03 |
| 100 marketa | 28 | 9 | 19 | 12.125,24 BAM | 17:18:37 |

Rute su konstruirane dodavanjem najbliže dostupne poslovnice po vremenu vožnje, uz kapacitet i povratak do 17:30. Dolasci, teret, kilometraža i trošak ponovo su izračunati iz matrica 11.12.2026. Sve se slaže i nijedno ograničenje nije prekršeno.

## 4. Provjere

### 4.1 Ispravnost matrica
Skripta `provjere/provjera_matrica.py` (pokretanje: `python provjere/provjera_matrica.py`):
- nema nedostajućih ni negativnih vrijednosti, dijagonala je 0,
- matrica za 30 marketa je jednaka dijelu matrice za 100.

### 4.2 Cestovna i vazdušna udaljenost
Za svih 9.972 usmjerena para udaljena više od 1 km omjer cestovne i vazdušne udaljenosti je min 1,07, medijan 1,55 i max 3,18. Samo za par 4684817291 → 4684952990 cestovna udaljenost (0,09 km) je manja od vazdušne (92 m). To je posljedica zaokruživanja na 10 m i spajanja tačaka na put.

Za 1.791 od 5.050 parova udaljenost A→B i B→A razlikuje se za više od 0,5 km (jednosmjerne ulice, različiti ulazi na magistralu).

### 4.3 Ručna provjera ruta (Google Maps, ruta bez saobraćaja)

| Ruta | ORS km | Google km | ORS min | Google min (bez saobraćaja) |
|---|---|---|---|---|
| Centar → 424349283 (Neum), 16.11.2026 | 186,29 | 196 | – | – |
| Centar → 1232188447 (Dobrinja) | 8,08 | 8,1 | 15,1 | 14 |
| Centar → 1735897993 (Mostar) | 113,50 | 113 | 128,4 | 106 |
| Centar → 1619084112 (Sanski Most) | 237,82 | 252 | 255,4 | 217 |
| 1619084112 (Sanski Most) → Centar | 237,47 | 251 | 254,6 | 221 |
| 674049028 → 1404335446 (Sarajevo, centar grada) | 3,14 | 2,2 | 5,7 | 5 |

Provjera ruta od 11.12.2026 urađena je s koordinatama iz `lokacije_100.csv`.

- Udaljenosti se na dugim rutama razlikuju do oko 6 %. Google za Sanski Most bira brži put preko autoputa (252 km), a ima i alternativu od 234 km.
- ORS daje 0–20 % duža vremena od Googleovih vremena bez saobraćaja. Za dostavna vozila to je konzervativna, a ne optimistična procjena.
- Na kratkoj ruti u centru Sarajeva ORS je oko 0,9 km duži. Vjerovatni razlozi su jednosmjerne ulice i tačka na koju je servis spojio lokaciju.

### 4.4 Bliske lokacije (provjereno u OSM-u 11.12.2026)
- **679782248 i 679782249** (Sarajevo, 78 m, oba u instanci s 30 marketa): dva odvojena OSM node-a, oba `shop=convenience`. Prvi nije mijenjan od 2010, a drugi je ažuriran 2021. Moguće je da je prvi zastario zapis iste poslovnice. Treba provjeriti na terenu ili na službenom popisu.
- **4684817291 i 4684952990** (Mostar, 92 m): vjerovatno dvije različite poslovnice. Prvi je `convenience` s oznakom „Konzum 136", a drugi `supermarket` s radnim vremenom.
