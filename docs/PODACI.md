# Podaci

Opis svih datoteka s podacima, njihovog izvora, formata i provjera. Datoteke su u folderu `data/`, osim ako piše drugačije.

## 1. Lokacije

**Izvor:** OpenStreetMap, izvoz preko Overpass Turba, 16.11.2026. Traženi su objekti s nazivom ili brendom Konzum unutar Bosne i Hercegovine. Izvoz bez limita dao je 159 zapisa.

**Ponavljanje:** upit ispod, napisan naknadno prema ovom opisu, može se pokrenuti na https://overpass-turbo.eu. Dana 26.12.2026. našao je 166 objekata, među njima svih 158 sačuvanih kandidata. Traži se samo po nazivu, jer svi kandidati imaju Konzum u nazivu.

```
[out:json][timeout:90];
area["ISO3166-1"="BA"];
nwr["name"~"konzum",i](area);
out center;
```

**Duplikat:** tačka Maxi Konzuma u Ilijašu (node 2038703361) i obris zgrade (way 194066758) označavaju isti objekat. Zadržana je tačka s adresom, pa je ostalo 158 kandidata.

**Distributivni centar:** Kamenolom 10, Blažuj, Ilidža (43.83524860448132, 18.264567158809943). Na toj adresi Konzum navodi sjedište (https://konzum.co.ba/o-nama) i poslovnicu 0292 (https://konzum.co.ba/prodavnice). Centar se koristi samo kao polazište simulacije i nije stvarno skladište.

| Datoteka | Sadržaj |
|---|---|
| `kandidati_158.csv` | svih 158 kandidata (127 OSM node-ova i 31 way) i red za centar |
| `lokacije_100.csv` | instanca sa 100 marketa i red za centar |
| `lokacije_30.csv` | instanca s 30 marketa i red za centar |

Kolone: `@type` (node, way ili depot), `@id` (OSM ID), `name`, `brand`, `addr:city`, `addr:street`, `addr:housenumber`, `@lat`, `@lon`. Centar je zadnji red, s ID-jem `DEPOT`.

**Izbor marketa za instance:** prvih 100, odnosno 30 OSM node-ova po OSM ID-ju, pa je mala instanca podskup velike. Way objekti (obrisi zgrada, 31 zapis) nisu uključeni, a među njima su i neki veći marketi (Super Konzum).

**Ograničenja:**
- Ulicu u adresi ima samo 23 od 100 marketa, pa uparivanje sa službenim popisom Konzuma nije završeno.
- Dva para lokacija su vrlo blizu (vidi tačku 4.4).

## 2. Udaljenosti i vremena vožnje

**Servis:** openrouteservice Matrix API, profil `driving-car`, jedinice km. Verzija servisa je 10.1.0, OSM podaci su od 08.11.2026 (podaci iz `metadata` u `matrix_30_response.json`).

Svaka tačka se spaja na najbliži put. Udaljenost spajanja je u `snapped_distance` i za instancu s 30 marketa iznosi od 6 do 41 m.

| Datoteka | Sadržaj |
|---|---|
| `matrix_30_request.json` | poslani zahtjev za centar i 30 marketa, koordinate u redoslijedu [lon, lat] |
| `matrix_30_response.json` | odgovor servisa: `distances[i][j]` u km, `durations[i][j]` u sekundama, od tačke i do tačke j |
| `udaljenosti_100_km.csv` | matrica 101 × 101, km |
| `vremena_100_s.csv` | matrica 101 × 101, sekunde |

U CSV matricama prvi red i prva kolona su ID-jevi. Red je polazište, a kolona odredište. Za 100 marketa upit je podijeljen u četiri bloka.

Matrica za 30 marketa nema ID-jeve. Indeks 0 je centar, a indeksi 1–30 idu redom kao marketi u `lokacije_30.csv`. Identična je odgovarajućem dijelu matrice za 100, pa se za obje instance koriste CSV matrice.

Udaljenost i vrijeme od A do B ne moraju biti isti kao od B do A. Ista matrica `driving-car` koristi se za kombi i kamion.

**Ponavljanje:** matrice su 24.12.2026. još jednom preuzete s istog servisa i upoređene sa sačuvanim. Najviše 1 % razlikovalo se 9.846 od 10.100 udaljenosti i 9.592 od 10.100 vremena.

**Adresa servisa:** `https://api.heigit.org/openrouteservice/v2/matrix/driving-car`. Stara adresa `api.openrouteservice.org` ugašena je 24.11.2026. Nove instance iz aplikacije koriste isti servis i profil, ali noviji OSM graf, pa se vrijednosti mogu malo razlikovati od sačuvanih.

## 3. Logistički podaci (`logistika_30.json`, `logistika_100.json`)

Od 21.12.2026 ih pravi skripta `generisi_podatke.py` (seed 21122026) po pravilima ispod. Isti seed uvijek daje iste datoteke. Zašto je zamijenjena prethodna verzija (16.11.2026), piše u DNEVNIK.md.

**Jedinice:** vrijeme u sekundama od ponoći, roba u kg, udaljenost u km, novac u KM. Polja s novcem završavaju na `_bam`, a `trosak_po_km` je cijena u KM po pređenom kilometru.

### 3.1 Podaci iz OpenStreetMapa (`marketi_osm.csv`)

Preuzeti 21.12.2026 skriptom `prikupi_osm.py` preko Nominatima. Sirovi odgovor je sačuvan u `osm_marketi_100.json`. Skripta iz njega pravi tabelu `marketi_osm.csv`, jedan red po marketu, i generator čita samo nju, bez interneta.

| Kolona | Značenje |
|---|---|
| `@id` | OSM ID marketa |
| `format` | tip prodavnice (`supermarket` ili `convenience`) |
| `vrsta_ulice` | vrsta najbliže ulice |
| `zabrana_kamiona` | `da` ako ulica ima oznaku `hgv=no` |
| `selo` | `da` ako adresa ima selo ili zaselak (`village`, `hamlet`) |

Šta je u sirovom odgovoru:

- **Format prodavnice** (OSM oznaka `shop`): 79 `supermarket` i 21 `convenience` (mala prodavnica).
- **Najbliža ulica** (OSM `highway`): residential 49, tertiary 16, primary 13, secondary 8, service 7, pedestrian 4, trg (`place=square`) 2, unclassified 1. Jedna ulica ima zabranu za teretna vozila (`hgv=no`, market 2849505901).
- **Naselje iz adrese:** city 49, town 43, village 7, bez oznake 1.
- **Radno vrijeme** (`opening_hours`) ima 33 od 100 marketa. Gotovo svi otvaraju u 07:00, a neki u 08:00. Generator ga ne koristi, ali opravdava ranu dostavu.

### 3.2 Pravila

| Podatak | Pravilo | Obrazloženje |
|---|---|---|
| Pristup | Samo kombi ako je najbliža ulica pješačka zona (pješačka ulica, zona s prednošću pješaka, pješačka staza ili trg) ili ako ima `hgv=no`. | Kamion ne može ući u pješačku zonu ni na trg, a `hgv=no` je izričita zabrana za teretna vozila. Servisni prilaz (`service`) nije dovoljan znak, jer neki vode kroz parking, gdje kamion može. |
| Tip lokacije | **centar**: pješačka zona, ili bar 4 druga Konzuma (od 158 kandidata) u krugu od 1 km. **van grada**: OSM adresa ima selo ili zaselak (`village`, `hamlet`), a u krugu od 1 km nema drugog Konzuma. **grad**: sve ostalo. | Mnogo prodavnica u krugu od 1 km znači gust centar. OSM u adresu zaseoka upisuje i općinski grad, pa se za „van grada“ traži i da je market osamljen. |
| Početak prozora | centar 06:00–07:00, grad 07:00–10:00, van grada 09:00–12:00, slučajno na četvrt sata | U centru se dostavlja prije gužve i prije otvaranja (07:00). Na Baščaršiji je prema općinskom listu iz 2016. prolaz vozila kod potopnih stubića dozvoljen samo od 06:00 do 09:00 i od 23:00 do 01:00 [1]; u modelu se koristi samo jutarnji termin. Van grada vozilo ionako stiže kasnije. |
| Trajanje prozora | centar 1,5–2 h, grad 1,5–2,5 h, van grada 2–3 h | Prozor je vrijeme početka istovara, pa istovar u centru počinje najkasnije u 09:00, osim kad se prozor zbog dostižnosti pomjeri. Van grada je širi, jer nema gužve. |
| Dostižnost | Prozor ne počinje prije najranijeg mogućeg dolaska (06:00 + vožnja iz centra) i ne završava kasnije nego što dopušta povratak do 18:00 poslije istovara. Ako do tada ne bi ostao ni najkraći prozor iz tabele, početak se pomjera ranije, ali ne prije dolaska. Prije najranijeg početka iz tabele pomjera se samo kad se market drugačije ne može poslužiti (vrlo dug istovar koji upiše korisnik). | Do Bihaća se iz Blažuja vozi više od 5 h, pa ni market u centru Bihaća ne može primiti robu u 06:00. Tako se svaki market može poslužiti bar sam, ali neki prozori traju kraće nego u tabeli. |
| Količina | convenience 150–600 kg, supermarket 400–1.500 kg, u koracima od 25 kg. Za market do kojeg smije samo kombi gornja granica je kapacitet kombija (1.100 kg). | Pretpostavka: mala prodavnica ima manje skladište i promet. Da broj dostava zavisi od skladišta i prometa, piše u [4]. Zadatak traži da roba svakog marketa stane u bar jedno vozilo koje smije doći do njega. |
| Istovar | 8 min plus 1 min na svakih započetih 75 kg | Fiksni dio je parkiranje, papiri i otvaranje vozila. Primjer: 725 kg → 8 + ⌈725/75⌉ = 18 min. |
| Flota | Kombi 1.100 kg, 165 KM fiksno, 0,65 KM/km. Kamion 4.500 kg, 210 KM, 1,20 KM/km. Broj vozila jednak je broju u početnom rješenju plus jedno rezervno vozilo po tipu. | Kapaciteti i troškovi su pretpostavke za ovaj projekat. Fiksni trošak = vozilo (45 i 90 KM po danu) + vozač 120 KM (oko 2.510 KM mjesečno bruto s doprinosima / 21 radni dan; procjena iz Google AI pregleda, nije provjerena u zvaničnom izvoru). Po km: gorivo je oko 60 % troška za kombi i oko pola za kamion (dizel 3,40 KM/l [2]; kombi 11,3 l/100 km [3], kamion 18 l/100 km, procjena), a ostatak su održavanje i gume. |

Isti market ima iste podatke u obje instance, jer se marketi generišu jednom za svih 100, a instanca s 30 je njihov podskup. Vrijeme vožnje po dionici zaokružuje se naviše na cijelu sekundu. Pauze vozača nisu u modelu.

[1] Općina Stari Grad Sarajevo, *Starogradski haberi*, br. 30, juni 2016, str. 3: „Na lokacijama sa potopnim stubićima prolaz je moguć samo u terminima od 06,00 do 09,00 sati i od 23,00 do 01,00 sat". https://starigrad.ba/userfiles/file/haberi/haberi_30.pdf (pravilo je iz 2016. i možda je od tada mijenjano).

[2] E. H., „Litar dizela u jednom bh. gradu 3,20 KM, u drugom čak 4 marke“, Oslobođenje, 14.12.2026: u Sarajevu 3,24–3,59 KM, prosjek 3,40 KM. https://www.oslobodjenje.ba/vijesti/bih/litar-dizela-u-jednom-bh-gradu-3-20-km-u-drugom-cak-4-marke/ (ranije navedeni nafta.hr prikazuje samo trenutnu cijenu)

[3] Spritmonitor, korisnički podaci za jedan Mercedes-Benz Sprinter (dizel, 2003, 115 kW), prosjek 11,32 l/100 km, https://www.spritmonitor.de/en/detail/516762.html?cdetail=1

[4] D. Novak, *Problem raspoređivanja dostava u prodavaonice Konzuma*, završni rad, FSB Zagreb, 2019, str. 33: „u prodavaonicu s malim skladištem, a velikim prometom dostava [se vrši] 5 umjesto 4 puta tjedno“. Rad ne navodi vremenske prozore ni kapacitete vozila.

**Raspodjela u instancama:**

| Instanca | centar | grad | van grada | samo kombi | ukupno robe |
|---|---|---|---|---|---|
| 30 marketa | 9 | 17 | 4 | 4 | 25.000 kg |
| 100 marketa | 26 | 56 | 18 | 7 | 84.775 kg |

**Struktura:** `centar`, `flota`, `marketi[]` i `pocetne_rute[]`. Polja marketa `tip_lokacije`, `format`, `osm_ulica` i `gustina_1km` samo pokazuju odakle dolazi pravilo, a algoritmi ih ne koriste.

### 3.3 Početna rješenja

Pravi ih isti generator, pohlepno, rutu po rutu. U rutu se uvijek dodaje market kod kojeg istovar može najranije početi (vožnja plus čekanje na prozor), dok god to ne krši nijedno ograničenje. Dok ima neposjećenih marketa do kojih smije samo kombi, nova ruta je kombi i počinje jednim od njih. Na kraju ruta najvećeg vozila (kod nas kamion) dobija najjeftinije vozilo koje je može voziti. U našim podacima je to kombi čim roba stane u 1.100 kg i svi marketi na ruti dozvoljavaju kombi. Generator provjerava rješenje funkcijom `ocijeni` i prekida rad ako nije dopustivo.

| Instanca | Rute | Kombi | Kamion | Flota (kombi / kamion) | Ukupni trošak | Zadnji povratak |
|---|---|---|---|---|---|---|
| 30 marketa | 11 | 2 | 9 | 3 / 10 | 5.778,98 KM | 15:45:19 |
| 100 marketa | 28 | 7 | 21 | 8 / 22 | 14.726,17 KM | 17:24:23 |

`python src/ruta.py` ponavlja oba troška iz matrica bez razlika i ispisuje svako prekršeno ograničenje, a `python provjere/provjera_podataka.py` potvrđuje dopustivost nezavisnim računom.

**Ograničenja:**
- Najbliža ulica ne mora biti ulica s koje se stvarno dostavlja, a OSM rijetko ima oznake širine i nosivosti (širinu ima samo jedna od 100 ulica).
- OSM ne razvrstava naselja savršeno: Hrasnica je u OSM-u selo, iako je gradsko naselje.
- Trošak vozača, potrošnja kamiona, dnevni trošak vozila i pravilo istovara su procjene. Stvarni podaci Konzuma o floti nisu javni.

## 4. Provjere

### 4.1 Ispravnost matrica
Skripta `provjere/provjera_matrica.py` (pokretanje: `python provjere/provjera_matrica.py`):
- obje matrice imaju vrijednost za svaki par, dijagonala je 0, a sve ostale vrijednosti su veće od 0,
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

Rute bez datuma provjerene su 11.12.2026.

- Udaljenosti se na dugim rutama razlikuju do oko 6 %. Google za Sanski Most bira brži put preko autoputa (252 km), a ima i alternativu od 234 km.
- ORS vremena su duža od Googleovih za oko 8–21 %. Za dostavna vozila to je konzervativna, a ne optimistična procjena.
- Na kratkoj ruti u centru Sarajeva ORS je oko 0,9 km duži. Vjerovatni razlozi su jednosmjerne ulice i tačka na koju je servis spojio lokaciju.

### 4.4 Bliske lokacije (provjereno u OSM-u 11.12.2026)
- **679782248 i 679782249** (Sarajevo, 78 m, oba u instanci s 30 marketa): dva odvojena OSM node-a, oba `shop=convenience`. Prvi nije mijenjan od 2010, a drugi je ažuriran 2021. Moguće je da je prvi zastario zapis iste poslovnice. Treba provjeriti na terenu ili na službenom popisu.
- **4684817291 i 4684952990** (Mostar, 92 m): vjerovatno dvije različite poslovnice. Prvi je `convenience` s oznakom „Konzum 136", a drugi `supermarket` s radnim vremenom.

## 5. Nove instance iz aplikacije (`data/nove_instance/`)

Pravi ih `nova_instanca.py`. Svaka je jedan JSON fajl `nova_<datum>_<vrijeme>.json`, pa se kasnije otvara bez interneta. Najviše je 100 marketa.

| Podatak | Odakle dolazi |
|---|---|
| Centar i marketi | klik na mapu, ili broj marketa i područje, a aplikacija ih razmjesti |
| Udaljenosti i vremena | openrouteservice Matrix API, profil `driving-car`, u blokovima 50 × 50 (servis prima najviše 3.500 parova po zahtjevu) |
| Najbliža ulica i naselje | Nominatim, isto kao u tački 3.1 |
| Format prodavnice | slučajno: 79 % `supermarket`, 21 % `convenience`, koliko ih ima među 100 marketa iz OSM-a |
| Količina, istovar, prozor i pristup | ono što korisnik upiše, a ostalo po pravilima iz tačke 3.2 (ista funkcija `podaci_marketa`). Ako upiše samo kraj prozora, početak se pomjeri tako da prozor bude dug koliko i po pravilu. Ako je upisani kraj kasniji od zadnjeg trenutka za povratak do 18:00, dužina se računa do tog trenutka, pa je cijeli upisani prozor duži |
| Flota | ono što korisnik upiše, a ostalo iz tačke 3.2. Broj vozila koji nije upisan je broj iz početnog rješenja plus jedno rezervno po tipu. Izuzetak: ako je za drugi tip upisano manje vozila nego što traži početno rješenje, ovaj tip dobija po jedno vozilo za svaki market, da može zamijeniti ona koja nedostaju. 0 znači da firma nema taj tip |

Ako vožnja od centra do nekog marketa i nazad traje duže od radnog vremena centra, aplikacija odmah nabroji takve markete i ne pravi instancu. Od Blažuja je na samoj granici Velika Kladuša: openrouteservice daje 339–347 minuta u jednom smjeru (27.12.2026), pa se 11 od 12 isprobanih mjesta još može poslužiti.

Seed za slučajne vrijednosti upisan je u fajl. Uz `centar`, `flota` i `marketi` iz tačke 3 fajl ima i `ime`, `naziv`, `izvor`, matrice `udaljenosti` (km) i `vremena` (s), a svaki market koordinate `ll`, `ime` mjesta i `ulica`. U matricama je indeks 0 centar, a dalje idu marketi redom iz `marketi[]`. Početno rješenje se ne čuva, nego se pravi pri svakom pokretanju.

Za openrouteservice treba besplatan ključ u fajlu `ors_kljuc.txt`, koji nije u repozitoriju.

## 6. Podaci samo za crtanje mape

Ovi podaci ne ulaze ni u jedan izračun. Kilometri, vremena i trošak uvijek su iz ORS matrica.

| Datoteka | Sadržaj | Izvor |
|---|---|---|
| `putevi_bih.json` | mreža puteva: 18.771 čvor i 21.970 dionica, od autoputa do lokalnog puta (`tertiary`) | OpenStreetMap preko Overpassa, 23.12.2026 (skripta je uklonjena iz projekta 26.12.2026, jer se mreža više ne preuzima; ostala je u git historiji) |
| `web/podloga.json` | granica, rijeke, glavne ceste i 112 naselja za podlogu | granica: Natural Earth (javno vlasništvo); ostalo: OpenStreetMap, 22.12.2026 |

Podaci iz OpenStreetMapa su © OpenStreetMap contributors, licenca ODbL.

**Format `putevi_bih.json`:** `cvorovi[]` su `[širina, dužina]`, a `dionice[]` su `[čvor, čvor, klasa, km, međutačke]`. Klase su 0 autoput, 1 magistralni, 2 regionalni i 3 lokalni put. Zadržan je samo najveći povezan dio mreže, a međutačke su prorijeđene na najmanje 80 m.

**Provjera:** `putevi.py` traži oblik puta Dijkstrinim algoritmom. Na 141 dionici početnih rješenja dužoj od 1 km omjer nacrtane dužine i ORS kilometara ima medijan 0,99, a 90 % ih je između 0,86 i 1,16. Razlike nastaju jer se jednosmjerne ulice ne gledaju i jer je brzina procijenjena po klasi puta.
