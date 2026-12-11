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
