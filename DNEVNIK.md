13.11.2026. - Početak rada na projektu
Odabir projekta:
	Odabran projekat A - Distribucija robe
Programski jezik:
	Python
Algoritmi:
	Planirani:
		- Simulated Annealing
		- Adaptive Large Neighborhood Search
		Potencijalne kasnije izmjene u slučaju prevelike kompleksnosti implementacije kvalitetnog ALNS algoritma

16.11.2026. - Lokacije i cestovne matrice
	- Poslovnice su izvezene iz OpenStreetMapa preko Overpass Turba. Izvoz bez limita dao je 159 zapisa. Na karti je potvrđeno da točka Maxi Konzuma u Ilijašu (node 2038703361) i obris zgrade (way 194066758) označavaju isti objekt, pa je zadržana točka s adresom. Ostalo je 158 kandidata. Kod dijela zapisa adresa nedostaje, pa uparivanje s Konzumovim službenim popisom ostaje za provjeru.
	- Za obje instance odabrana je stvarna adresa Kamenolom 10, Blažuj, Ilidža, kao polazište simulacije. Koordinate centra su 43.83524860448132, 18.264567158809943 (lat, lon). Konzum na adresi navodi sjedište i poslovnicu 0292.
	- openrouteservice Matrix API (profil driving-car) korišten je za cestovne udaljenosti u kilometrima i vremena u sekundama. Najprije je isproban zahtjev za tri točke. Prvi test prošao je na staroj adresi API-ja, a za daljnje zahtjeve korišten je api.heigit.org. Za 100 marketa i centar upit je podijeljen u četiri bloka.
	- Mala instanca spremljena je kao JSON odgovor, a velika kao dvije CSV matrice s ID-jevima polazišta i odredišta. Obje su provjerene. Svih 30 marketa i centar podudaraju se, a vrijednosti male instance jednake su odgovarajućim vrijednostima velike.
	- Ručna kontrola od centra do prvog marketa (42.9264605, 17.6152522): openrouteservice 186,29 km, Google Maps 196 km. Razlika je 9,71 km (oko 5 % u odnosu na Google Maps). Trase nisu uspoređene.

16.11.2026. - Logističke pretpostavke i početni rasporedi
	- Generirani su logistika_30.json i logistika_100.json sa seedom 16112026. ID-jevi povezuju datoteke s cestovnim matricama. Količine su u kg, vremena u sekundama, udaljenosti u kilometrima i valuta je BAM. Vrijeme vožnje po dionici za raspored zaokruženo je naviše na cijelu sekundu.
	- Radno vrijeme centra u simulaciji je 06:00–18:00. Kombi ima kapacitet 1.100 kg, fiksni trošak 45 BAM i 0,65 BAM/km. Kamion ima 4.500 kg, 90 BAM i 1,20 BAM/km. Flota uključuje jedno rezervno vozilo po tipu iznad broja vozila u početnom rasporedu.
	- Pristup samo kombijem simulira skučen prilaz i dodijeljen je dijelu marketa. Raspon je 150–600 kg za te markete i 250–1.500 kg za ostale. Istovar traje 8 minuta plus jedna minuta na svakih započetih 75 kg. Rute su konstruirane dodavanjem najbliže dostupne poslovnice po vremenu vožnje, uz kapacitet i povratak do 17:30. Termini su postavljeni oko planiranog početka istovara i zaokruženi na četvrt sata. Za ograničenje pristupa i troškove korištene su ilustrativne pretpostavke. Ista matrica driving-car koristi se za oba tipa vozila. Pauze vozača ostaju izvan osnovnog modela.
	- Ponovno su izračunati dolazak, početak i kraj istovara, povratak, teret, kilometraža i trošak za svaku rutu. Provjereni su jedinstvena posjeta, dopušteni tip vozila i raspoloživost flote. Mala instanca ima 9 ruta (3 kombija i 6 kamiona) i povratak najkasnije u 17:15:03. Velika ima 28 ruta (9 kombija i 19 kamiona) i povratak najkasnije u 17:18:37.
	- Usporedba cestovne i zračne udaljenosti za sve parove izdvojila je bliske OSM zapise 4684817291 i 4684952990. Razlika na kraćoj dionici je reda nekoliko metara ili manje i može ovisiti o točki na koju ih je servis spojio. Na karti još treba provjeriti jesu li to dvije odvojene poslovnice. Uparivanje poslovnica sa službenim popisom i dodatne ručne usporedbe ruta ostaju otvoreni.
	- Sljedeći korak je model u Pythonu, evaluator troška i validator ruta kao zajednička osnova za SA i ALNS.

27.11.2026. - Prvi validator
	- Napisan validator.py s pet provjera: svaki market posjećen tačno jednom (i nema nepoznatih marketa), jedno vozilo vozi najviše jednu rutu i broj ruta po tipu ne prelazi flotu, tip vozila je dozvoljen za market, polazak i povratak su u radnom vremenu centra i istovar počinje nakon dolaska i unutar prozora, teret ne prelazi kapacitet.
	- main.py pokreće provjere na početnom rješenju instance s 30 marketa. Provjere pristupa, vremena i kapaciteta pokreću se samo ako su posjete ispravne, jer inače mogu pasti na nepoznatom ID-ju marketa. Početno rješenje prolazi bez grešaka.
	- Rađeno na grani validatorlaptop, spojeno u main 11.12.2026.

09.12.2026. - Promjena izbora algoritama
	- Razmatrano: simulirano kaljenje i ALNS (plan od 13.11.).
	- Izabrano: simulirano kaljenje i tabu pretraga. Oba su iz predavanja.
	- Razlog: ALNS je prekompliciran da bi se pravilno implementirao. Kvalitetan ALNS traži više operatora uništavanja i popravke i adaptivne težine.

11.12.2026. - Pregled koda i podataka, dodatne provjere
	- Početna rješenja obje instance ponovo su izračunata direktno iz matrica, nezavisno od generatora. Dolasci, teret, kilometraža, trošak i povratci slažu se do sekunde, uz zaokruživanje vremena vožnje naviše. Troškovi su 4.009,96 BAM (30 marketa) i 12.125,24 BAM (100 marketa) i služe kao referenca za algoritme.
	- Validator je testiran na namjerno pokvarenim rješenjima. Ispravno hvata prekoračen kapacitet, nedozvoljen tip vozila, istovar izvan prozora i nepoznat tip vozila. Ne hvata sljedeće slučajeve, jer vjeruje vremenima zapisanim u rješenju umjesto da ih računa iz matrica:
		- promijenjen redoslijed dostava uz stara vremena,
		- izmišljeno vrijeme dolaska unutar prozora,
		- povratak upisan ranije nego što ruta stvarno traje.
	  Ne hvata ni praznu rutu. Ako je flota prekoračena, main.py nije provjeravao kapacitet, pa je preopterećeno vozilo ostajalo neprijavljeno. Validator ne računa trošak. Zaključak: prije algoritama validator mora sam simulirati rutu iz matrica.
	- Ispravke odmah urađene: provjera kapaciteta se sada pokreće uvijek i samo preskače rute s nepoznatim tipom vozila; prazna ruta se prijavljuje kao greška; main.py čita podatke relativno u odnosu na svoj folder (ranije je padao ako se pokrene iz drugog foldera) i ispisuje rezultat čitljivo.
	- Preimenovano zbog jasnoće: konzum1.csv -> kandidati_158.csv, konzum.csv -> lokacije_100.csv, konzum2.csv -> lokacije_30.csv. U JSON instancama fiksni_trosak_km -> fiksni_trosak_bam i trosak_km -> trosak_bam, jer se oznaka KM (valuta) miješala s kilometrima. Vrijednosti nisu mijenjane.
	- Za pregled i provjere prešao sam s ChatGPT-a na Claude.
	- Dodana skripta provjere/provjera_matrica.py. Omjer cestovne i vazdušne udaljenosti za parove udaljenije od 1 km je min 1,07, medijan 1,55, max 3,18. Za 1.791 od 5.050 parova udaljenost A->B i B->A razlikuje se za više od 0,5 km. To je važno za izbor malih promjena rješenja: obrtanje dijela rute (2-opt) mijenja cijenu svih dionica u tom dijelu.
	- Ručno je provjereno još pet ruta u Google Maps (tabela u PODACI.md). Udaljenosti se na dugim rutama razlikuju do oko 6 %, a ORS vremena su 0–20 % duža od Googleovih bez saobraćaja, što je za dostavna vozila konzervativno.
	- Bliske lokacije provjerene u OSM-u: 679782248 i 679782249 (78 m) su dva node-a, od kojih prvi nije mijenjan od 2010, pa je moguće da je zastario. 4684817291 i 4684952990 (92 m) su vjerovatno različite poslovnice (convenience i supermarket). Prvi par ostaje za provjeru.
	- Utvrđeno da instance sadrže prvih 100, odnosno 30 OSM node-ova po ID-ju, bez way objekata. Zapisano u PODACI.md.
	- Otvoreno: obrazloženje vremenskih prozora i ograničenja pristupa (trenutno izvedeni iz početnog rješenja, odnosno dodijeljeni slučajno), skripte za Overpass, ORS i generator logističkih podataka nisu u repozitoriju.
12.12.2026. - Simulacija rute, ocjena rješenja i prvi SA
	- Napisan ruta.py: učitavanje instance s matricama (ID -> indeks) i simuliraj_rutu, koja iz matrica računa dolaske, čekanje, istovar, povratak, teret, kilometražu i trošak te imenuje svako prekršeno ograničenje. Ponavlja početna rješenja: 4.009,96 BAM (30 marketa) i 12.125,24 BAM (100 marketa), bez grešaka. Time je riješen problem validatora koji je vjerovao zapisanim vremenima.
	- Napisan ocjena.py: ocjena cijelog rješenja (zbir troškova ruta i sve greške, uključujući posjete i flotu). Prazne rute se preskaču.
	- Zapis rješenja: lista ruta, svaka ruta ima tip vozila i listu ID-jeva marketa redom posjete. Vremena se ne čuvaju u rješenju, nego se uvijek računaju simulacijom.
	- Prve male promjene u susjedi.py: zamjena (dva marketa mijenjaju mjesta, u istoj ili različitim rutama) i premještanje (market se izvadi iz jedne rute i ubaci na slučajno mjesto u istoj ili drugoj ruti).
	- Odluka: SA odbacuje svako nedopustivo rješenje (najjednostavnija opcija). Kazna u funkciji cilja ostaje kao moguća kasnija izmjena.
	- Prvi SA samo sa zamjenom (T0 = 100, alfa = 0,999, 5.000 iteracija, seed 1): 30 marketa 4.009,96 -> 4.009,20 BAM. Poboljšanje je zanemarivo.

13.12.2026. - Dovršeno simulirano kaljenje
	- Uočena greška: zamjena je mogla izabrati praznu rutu i pasti (randrange(0)). Sada obje rute bira samo među nepraznim. Kod premještanja prazna ruta smije biti odredište, jer se tako otvara novo vozilo. Test u susjedi.py pojačan tako da je prazna ruta na početku liste, jer slaba verzija testa grešku nije hvatala.
	- Dodan treći potez, promjena tipa vozila na jednoj ruti. Razlog: kombi je jeftiniji i po fiksnom trošku i po kilometru, pa laka kamionska ruta može postati jeftinija bez promjene puta. Obrnuti smjer povećava kapacitet i može omogućiti kasnije spajanje ruta.
	- Sva tri poteza biraju se s jednakom vjerovatnoćom (funkcija slucajni_susjed, zajednička za SA, procjenu T0 i kasnije tabu).
	- Primijećeno: oko 94 % susjeda je nedopustivo i odbacuje se, a promjena tipa u prvim testovima nijednom nije prihvaćena. Nijedna ruta nije ispražnjena niti otvorena.
	- Dodane prazne rute za neiskorištena vozila (instanca 30: 9 + 1 kombi + 1 kamion = 11). Ocjena ih preskače, a premještanje u njih otvara novo vozilo. SA sa 5.000 iteracija i T0 = 1 dao je 3.513,82 BAM.
	- T0 se više ne zadaje ručno. Procjenjuje se iz instance: 1.000 slučajnih susjeda početnog rješenja, prosjek pogoršanja dopustivih gorih susjeda, T0 = -prosjek / ln(p0), p0 = 0,5. Alfa se računa tako da temperatura na kraju bude T_kraj = 1: alfa = (T_kraj / T0)^(1/iteracije). Za instancu 30 T0 ≈ 245.
	- Program prekida rad ako početno rješenje nije dopustivo i jasno ispisuje NEUSPJEH s listom grešaka ako konačno rješenje nije dopustivo.
	- Probano i nije radilo: s procijenjenim T0 i 5.000 iteracija rezultat je bio gori (3.777,79 BAM) nego s T0 = 1. Razlog: zbog odbacivanja ostaje samo oko 300 stvarnih koraka, a visoka temperatura ih troši na prihvatanje pogoršanja.
	- Poređenje na instanci 30, 5 seedova (prosjek / najbolji / najgori, BAM):
		- 5.000 iteracija: procjena 3.712,4 / 3.479,3 / 3.874,6; T0 = 1: 3.581,6 / 3.410,8 / 3.842,2
		- 50.000: procjena 3.443,7 / 3.428,2 / 3.498,4; T0 = 1: 3.435,1 / 3.407,1 / 3.487,3
		- 200.000: procjena 3.407,9 / 3.350,2 / 3.428,7; T0 = 1: 3.435,1 / 3.407,1 / 3.487,3
	  S T0 = 1 algoritam je praktično penjanje uz brdo i zaglavi u lokalnom optimumu (isti rezultat na 50.000 i 200.000). S procijenjenim T0 i dovoljno iteracija SA izlazi iz njega.
	- Instanca 100 (50.000 iteracija, seed 1, T0 ≈ 242): 12.125,24 -> 10.850,52 BAM, dopustivo.
	- Otvoreno: ocijeni ponovo simulira sve rute u svakoj iteraciji, iako potez mijenja najviše dvije (moguće ubrzanje inkrementalnom evaluacijom). Visok udio nedopustivih susjeda razlog je da se kasnije razmotri kazna umjesto odbacivanja.
		- Upotreba AI alata: kod sam pisao uz Claude, koji mi je pomogao sa sintaksom i predložio funkcije slucajni_susjed i procijeni_T0, a glavni dio napisao sam sam.