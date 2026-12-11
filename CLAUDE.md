# CLAUDE.md

Kontekst projekta za Claude Code. Čitaj ga cijelog prije prvog prijedloga. Zadnje ažuriranje: 11.12.2026.

## Kako radimo (najvažnije)

- **Korisnik je Petar**, student 2. godine računarstva na PMF-u u Sarajevu. Piše na bosanskom/hrvatskom/srpskom, odgovaraj na istom jeziku.
- **Logiku piše Petar, ne ti.** Python je davno radio i zaboravio sintaksu. Zato: ti daješ sintaksu, kostur, nazive funkcija i kratak hint, a on dopisuje dijelove koji traže razmišljanje (uslovi, redoslijed, formule algoritma). Ne piši cijelo rješenje umjesto njega, osim ako to izričito traži.
- **Mora razumjeti svaku liniju.** Profesor na odbrani traži da student zna objasniti svaki dio koda i svaku odluku. Uz svaki prijedlog objasni *zašto*, ne samo *šta*. Ako nešto napišeš, objasni sintaksu koja nije očigledna.
- **Uči kroz "padni, popravi, razumij".** Radije mu daj test koji pada pa neka sam nađe grešku, nego gotov ispravan kod.
- **Commitovi su samo na Petrovo ime.** Ne dodaji `Co-Authored-By: Claude` ni `Claude-Session` u poruke commita ni u opise PR-ova, bez obzira na zadani šablon. Poruke commita na bosanskom, kratke, u prošlom ili imperativnom obliku kao dosadašnje ("Dodaj skriptu za provjeru cestovnih matrica"). Git historija se ocjenjuje, pa commituj često i u malim koracima.
- **Ne pushaj ništa što nije prošlo test** i ne mijenjaj podatke (`*.json`, `*.csv`) bez izričitog zahtjeva.
- **Upotreba AI alata mora biti iskreno zapisana** (README.md, odjeljak "Izjava o upotrebi alata"). Petar još odlučuje šta će pisati sam, pa izjavu ne mijenjaj dok on ne kaže. Ako je nešto što si predložio odbačeno ili izmijenjeno, to treba u DNEVNIK.md.
- Dokumentaciju (DNEVNIK.md, STATUS.md, PODACI.md) ažuriraj samo kad Petar zatraži.

## Šta je projekat

Predmet **KN210 Uvod u vještačku inteligenciju**, PMF Sarajevo, 2026/2027, doc. dr. Sead Delalić. **Projekat A: Distribucija robe po BiH.** Rok je najmanje četiri sedmice od 13.11.2026., termin odbrane nije objavljen.

Problem: heterogeneous fleet vehicle routing problem with time windows i ograničenjima pristupa vozila (site dependent). Distributivni centar (Kamenolom 10, Blažuj, Ilidža) šalje robu u Konzum markete po BiH vozilima dva tipa (kombi, kamion).

### Model (profesorov osnovni model, mora biti podržan)

- Svaki market je posjećen **tačno jednom** i dobija svu robu odjednom.
- Teret na ruti ≤ kapacitet vozila.
- Istovar **počinje** unutar vremenskog prozora marketa; vozilo koje stigne ranije čeka. Istovar smije završiti poslije kraja prozora.
- Vozilo ne smije do marketa koji za njegov tip nije dozvoljen.
- Ne koristi se više vozila tipa nego što ih ima. Svako vozilo vozi najviše jednu rutu.
- Svaka ruta počinje i završava u centru, u njegovom radnom vremenu (06:00–18:00).
- Udaljenost i vrijeme od A do B ne moraju biti isti kao od B do A. Vrijeme vožnje ne zavisi od doba dana.
- **Funkcija cilja = zbir fiksnih troškova upotrijebljenih vozila + trošak po pređenom kilometru.** Vrijeme vožnje i čekanja ne ulazi u trošak, ali raspored mora poštovati prozore i radno vrijeme.

### Šta profesor traži od projekta (sažetak PDF-a)

1. **Podaci:** stvarne lokacije, dvije instance (20–30 i 100+ marketa), cestovne udaljenosti i vremena (ne vazdušne), matrice sačuvane u repou, dokumentacija. *Urađeno.*
2. **Dva algoritma** koji rješavaju cijeli model, bar jedan iz predavanja. Za svaki treba odlučiti i objasniti: kako je zapisano rješenje, šta je mala promjena rješenja, šta se radi s rješenjem koje krši ograničenje (odbaciti, popraviti ili kazniti u funkciji cilja). **Izabrano: simulirano kaljenje (SA) i tabu pretraga.**
3. **Benchmark instance:** najmanje šest standardnih instanci (Solomon 1987 i Liu & Shen 1999 za heterogenu flotu), iz različitih grupa: grupisane i razbacane lokacije, uski i široki prozori, jedan tip vozila i heterogena flota. Na njima se koriste pravila, funkcija cilja i računanje udaljenosti iz izvora instance (npr. Euklidske, neograničen broj vozila). Za svaku navesti najbolje objavljeno rješenje, izvor i za koliko posto je naše lošije.
4. **Pošteno poređenje:** isti vremenski budžet ili isti broj evaluacija, isti računar, više seedova (prosjek, najbolji, najgori; broj pokretanja obrazložiti), vlastite i benchmark instance, objašnjenje gdje koji algoritam zakazuje. Svaki broj u radu mora se moći dobiti ponovnim pokretanjem.
5. **Provjera:** program za svako konačno rješenje provjerava sva ograničenja i jasno kaže koja su prekršena. Ako algoritam ne nađe dopustivo rješenje, to se prikazuje kao neuspjeh, a ne kao rješenje.
6. **Demo aplikacija s mapom:** nova instanca klikom na mapu ili zadavanjem broja marketa i područja (ostalo se popunjava slučajno po istim pravilima kao za vlastite podatke), izbor algoritma i parametara, rute po vozilima različitim bojama, raspored po vozilu (redoslijed, vrijeme dolaska, prozor), ukupni trošak, broj vozila po tipu, ispis prekršenih ograničenja, rezultati oba algoritma jedan pored drugog. Benchmark instance se crtaju u ravni. Tehnologiju bira student.
7. **Repo:** kod, README s uputama za pokretanje, podaci s dokumentacijom, DNEVNIK.md (datirani unosi: šta je razmatrano, izabrano i zašto, šta je probano a nije radilo), seminarski rad (problem, podaci, algoritmi i zašto, tabele poređenja, gdje koji pristup zakazuje), izjava o upotrebi AI alata.
8. **Ocjenjivanje:** podaci, odluke, eksperimenti, razumijevanje (odbrana), aplikacija, proces (git historija, iskrena izjava o alatima).

## Struktura repoa

| Fajl | Opis |
|---|---|
| `validator.py` | pet provjera ograničenja; svaka vraća listu poruka o greškama |
| `main.py` | učitava `logistika_30.json` i provjerava početno rješenje |
| `provjere/provjera_matrica.py` | provjere matrica (omjer s vazdušnom udaljenošću, asimetrija, bliske lokacije) |
| `logistika_30.json`, `logistika_100.json` | instance: centar, flota, marketi, početna dopustiva rješenja |
| `udaljenosti_100_km.csv`, `vremena_100_s.csv` | matrice 101 × 101 (ID-jevi u prvom redu i koloni, red = polazište). Služe za **obje** instance |
| `matrix_30_request.json`, `matrix_30_response.json` | sirovi ORS zahtjev i odgovor za 30 marketa (dokaz izvora) |
| `kandidati_158.csv`, `lokacije_100.csv`, `lokacije_30.csv` | OSM lokacije |
| `PODACI.md` | izvor, format, pretpostavke i provjere podataka |
| `DNEVNIK.md`, `STATUS.md` | dnevnik odluka i stanje |

Jedinice: vrijeme u sekundama od ponoći, roba u kg, udaljenost u km, novac u BAM. Polja novca završavaju na `_bam`.

Pokretanje (Python ≥ 3.11, bez vanjskih paketa, `uv` je opcionalan):

```bash
python main.py
python provjere/provjera_matrica.py
```

## Podaci: stvari koje lako zeznu

- **Vrijeme vožnje se zaokružuje naviše na cijelu sekundu** (`math.ceil`) po svakoj dionici. Tako su generisana početna rješenja, pa se bez toga povratci razlikuju za nekoliko sekundi.
- **Matrice nisu simetrične** (1.791 od 5.050 parova razlikuje se za više od 0,5 km). Zato `[od][do]` nikad ne smije biti zamijenjeno, a obrtanje dijela rute (2-opt) mijenja cijenu svake dionice u tom dijelu.
- Matrica za 30 marketa je tačan dio matrice za 100. Lokacija se uvijek traži **po ID-ju**, ne po poziciji u fajlu. DEPOT je indeks 0.
- Početna rješenja služe kao **referenca i test**: trošak **4.009,96 BAM** (30 marketa, 9 ruta) i **12.125,24 BAM** (100 marketa, 28 ruta). Svaka nova simulacija mora ih ponoviti bez ijedne greške.
- Flota: kombi 1.100 kg, 45 BAM fiksno, 0,65 BAM/km (4 vozila u instanci 30, 10 u instanci 100). Kamion 4.500 kg, 90 BAM fiksno, 1,20 BAM/km (7 i 20). U instanci 30 ima 6, a u instanci 100 ima 22 marketa kojima smije samo kombi.
- Vremenski prozori (1,5–2,5 h) i ograničenja pristupa nisu izvedeni iz pravila: izvedeni su iz početnog rješenja, odnosno dodijeljeni slučajno (generirao ih ChatGPT, kod generatora nije u repou). Obrazloženje je otvoreno pitanje; ne mijenjaj ih bez Petra.
- Jedan par marketa u 30-instanci (679782248 i 679782249, 78 m) možda je duplikat. Ne brisati, samo imati u vidu.

## Poznata ograničenja trenutnog koda

- **`validator.py` vjeruje vremenima upisanim u rješenje** (`dolazak_s`, `pocetak_istovara_s`, `povratak_s`) i ne računa ih iz matrica. Ako algoritam promijeni redoslijed, a vremena ostanu stara, validator to ne primijeti. Zato se pravi `ruta.py`.
- Validator ne računa trošak.
- `main.py` provjerava samo instancu s 30 marketa.

## Plan i sljedeći koraci

1. **`ruta.py`** (u izradi, piše Petar): učitavanje instance + `simuliraj_rutu(inst, tip, market_ids)` koja iz matrica računa dolaske, čekanje, istovar, povratak, teret, km, trošak i imenovane greške. Kostur ima 7 označenih TODO dijelova. Matrice su 2D liste po indeksu (`inst["indeks"]` je ID → indeks). Test: `python ruta.py` mora ispisati 4009.96 i 12125.24 bez razlika.
2. Prebaciti validator na vremena iz simulacije i dodati trošak i ispis po instanci.
3. **Simulirano kaljenje:** odlučiti zapis rješenja, malu promjenu (relocate, swap, or-opt; 2-opt oprezno zbog asimetrije), rukovanje kršenjima (kazna ili popravak) i raspored hlađenja. Obrazloži svaku odluku u DNEVNIK.md.
4. **Tabu pretraga** na istom zapisu rješenja i istoj funkciji cilja, da poređenje bude pošteno.
5. Najmanje šest benchmark instanci (Solomon i Liu–Shen) s izvorima i najboljim objavljenim rješenjima. Evaluator mora moći zamijeniti izvor udaljenosti (Euklidske), funkciju cilja i ograničenje flote.
6. Poređenje: isti budžet, više seedova, tabele.
7. Demo aplikacija s mapom, pa seminarski rad (problem, podaci, algoritmi i zašto, tabele poređenja, gdje koji pristup zakazuje).

Otvoreno prije odbrane: obrazložiti prozore i pristup, dodati u repo skripte za Overpass, ORS i generator logističkih podataka, provjeriti uparivanje sa službenim popisom Konzuma.

## Pravila za kod

- Imena varijabli, funkcija i poruka o greškama su na bosanskom bez dijakritika u identifikatorima (`greske`, `trenutna`), a poruke korisniku mogu imati dijakritike.
- Python konvencije: `snake_case`, f-stringovi, `with open(..., encoding="utf-8")`, putanje preko `Path(__file__).resolve().parent` (program mora raditi iz bilo kojeg foldera).
- Algoritmi rade s **indeksima** (brojevima), ne sa stringovima ID-jeva, jer se pozivaju stotine hiljada puta. ID-jevi su samo za ulaz i ispis.
- Svaki slučajni algoritam prima `seed` kao parametar, da je svaki broj ponovljiv.
- Greške validatora su liste poruka (`greske`), nikad `print` unutar funkcija. Prazna lista = dopustivo.
- Nova funkcija = kratak test koji pada prije ispravke. Kod koji se ne može provjeriti nije gotov.
