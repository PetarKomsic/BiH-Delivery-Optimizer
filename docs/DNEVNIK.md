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
	- Poslovnice su izvezene iz OpenStreetMapa preko Overpass Turba: 159 zapisa, a bez jednog duplikata (Maxi Konzum u Ilijašu) 158 kandidata.
	- Polazište je stvarna adresa Kamenolom 10, Blažuj, na kojoj Konzum navodi sjedište i poslovnicu 0292.
	- Cestovne udaljenosti (km) i vremena (s) su iz openrouteservice Matrix API-ja, profil driving-car. Za 100 marketa upit je podijeljen u četiri bloka. Vrijednosti male instance jednake su odgovarajućem dijelu velike.
	- Ručna kontrola od centra do Neuma: openrouteservice 186,29 km, Google Maps 196 km (razlika oko 5 %).

16.11.2026. - Logističke pretpostavke i početni rasporedi
	- Generisani su logistika_30.json i logistika_100.json (seed 16112026): količine, istovar, prozori, pristup, flota i početne rute. Prozori su postavljeni oko planiranih dolazaka, a pristup samo kombijem dodijeljen je dijelu marketa. Ovi podaci su zamijenjeni 21.12.
	- Radno vrijeme centra je 06:00–18:00. Ista matrica koristi se za oba tipa vozila, a pauze vozača nisu u modelu.
	- Početna rješenja su ponovo izračunata i dopustiva su: 9 ruta za 30 marketa i 28 ruta za 100 marketa.

27.11.2026. - Prvi validator
	- Napisan validator.py s pet provjera: posjete, flota, pristup, vrijeme i kapacitet. main.py ih pokreće na početnom rješenju instance s 30 marketa, koje prolazi bez grešaka.
	- Rađeno na grani validatorlaptop, spojeno u main 11.12.2026.

09.12.2026. - Promjena izbora algoritama
	- Razmatrano: simulirano kaljenje i ALNS (plan od 13.11.).
	- Izabrano: simulirano kaljenje i tabu pretraga. Oba su iz predavanja.
	- Razlog: ALNS je prekompliciran da bi se pravilno implementirao. Kvalitetan ALNS traži više operatora uništavanja i popravke i adaptivne težine.

11.12.2026. - Pregled koda i podataka
	- Umjesto ChatGPT-a od danas koristim Claude.
	- Početna rješenja obje instance ponovo su izračunata iz matrica, nezavisno od generatora, i slažu se: 4.009,96 BAM (30 marketa) i 12.125,24 BAM (100 marketa).
	- Validator je isproban na namjerno pokvarenim rješenjima. Hvata prekoračen kapacitet, nedozvoljen tip vozila i istovar izvan prozora, ali vjeruje vremenima zapisanim u rješenju. Zato ne vidi promijenjen redoslijed dostava ni izmišljeno vrijeme dolaska. Zaključak: prije algoritama treba simulirati rutu iz matrica.
	- Preimenovana su polja s novcem (fiksni_trosak_km -> fiksni_trosak_bam, trosak_km -> trosak_bam), jer se oznaka KM miješala s kilometrima, i CSV datoteke s lokacijama.
	- Provjera matrica (provjere/provjera_matrica.py): cestovna udaljenost je u medijanu 1,55 puta veća od vazdušne. Kod 1.791 od 5.050 parova put A->B i B->A razlikuje se za više od 0,5 km, pa obrtanje dijela rute (2-opt) mijenja cijenu svih dionica u tom dijelu.
	- Još pet ruta provjereno je u Google Maps (tabela u PODACI.md). Na dugim rutama udaljenosti se razlikuju do oko 6 %, a vremena su duža od Googleovih, što je za dostavna vozila konzervativno.
	- Otvoreno: obrazloženje vremenskih prozora i ograničenja pristupa. Generator logističkih podataka nije u repozitoriju.

12.12.2026. - Simulacija rute, ocjena rješenja i prvi SA
	- Napisan ruta.py: iz matrica računa dolaske, čekanje, istovar, povratak, teret, kilometražu i trošak rute i imenuje svako prekršeno ograničenje. Time je riješen problem validatora koji je vjerovao zapisanim vremenima.
	- Napisan ocjena.py: ukupan trošak i sve greške rješenja, uključujući posjete i flotu.
	- Zapis rješenja: lista ruta, a svaka ruta ima tip vozila i listu marketa redom posjete. Vremena se ne čuvaju, nego se uvijek računaju simulacijom.
	- Prvi potezi u susjedi.py: zamjena dva marketa i premještanje marketa u istu ili drugu rutu.
	- Odluka: SA odbacuje svako nedopustivo rješenje (najjednostavnija opcija). Kazna u funkciji cilja ostaje kao moguća kasnija izmjena.
	- Prvi SA, samo sa zamjenom (T0 = 100, alfa = 0,999, 5.000 iteracija, seed 1): 4.009,96 -> 4.009,20 BAM na 30 marketa. Poboljšanje je zanemarivo.

13.12.2026. - Dovršeno simulirano kaljenje
	- Dodan potez promjena tipa vozila, jer je kombi jeftiniji i po fiksnom trošku i po kilometru. Dodane su i prazne rute za neiskorištena vozila, pa premještanje može otvoriti novo vozilo.
	- Ispravljeno: zamjena je padala kad izabere praznu rutu.
	- T0 se više ne zadaje ručno, nego se procjenjuje iz 1.000 slučajnih susjeda: T0 = -prosječno pogoršanje / ln(p0), uz p0 = 0,5. Alfa se računa tako da temperatura na kraju bude 1.
	- Probano i nije radilo: procijenjeni T0 s 5.000 iteracija bio je gori nego T0 = 1. Oko 94 % susjeda je nedopustivo i odbacuje se, pa ostane samo oko 300 stvarnih koraka, a visoka temperatura ih potroši na pogoršanja.
	- Poređenje na 30 marketa, prosjek 5 seedova (BAM): s 5.000 iteracija procijenjeni T0 daje 3.712,4, a T0 = 1 daje 3.581,6. Sa 200.000 iteracija daju 3.407,9 i 3.435,1. S T0 = 1 algoritam zaglavi u lokalnom optimumu (isti rezultat na 50.000 i 200.000), a s procijenjenim T0 izlazi iz njega.
	- Instanca 100 (50.000 iteracija, seed 1): 12.125,24 -> 10.850,52 BAM.
	- Rađeno uz pomoć Claudea.

21.12.2026. - Novi logistički podaci po pravilima
	- Stari prozori bili su izvedeni iz početnog rješenja, pa je isti market imao različit prozor u dvije instance (23 od 30 marketa), a pristup „samo kombi“ dodijeljen je slučajno. Zadatak (3.3) traži obrazložene prozore i pristup. Zato podatke sada po pravilima pravi generisi_podatke.py (seed 21122026). Lokacije i matrice nisu mijenjane.
	- Tip ulice, tip prodavnice i naselje su iz OSM-a. Javni Overpass serveri bili su preopterećeni, pa su podaci preuzeti preko Nominatima (prikupi_osm.py).
	- Pravila (PODACI.md 3.2): pristup zavisi od najbliže ulice, prozor od tipa lokacije i dostižnosti, a količina od formata prodavnice. Istovar u centru počinje najkasnije u 09:00 (osim tamo gdje vozilo ne može stići do tada), jer su potopni stubići na Baščaršiji spušteni od 06:00 do 09:00.
	- Razmatrano i odbačeno kao znak „samo kombi“: samo stare gradske jezgre (nijedan market u instanci 30), jednosmjerna stambena ulica (u OSM-u su jednosmjerni i bulevari s razdvojenim trakama) i servisni prilaz (dva takva vode kroz parking).
	- Početno rješenje pravi pohlepna konstrukcija: u rutu se dodaje market kod kojeg istovar može najranije početi.
	- U fiksni trošak vozila dodan je vozač, 120 BAM po danu, jer raniji trošak (45 i 90 BAM) nije mogao pokriti vozilo i platu. Sada je 165 BAM za kombi i 210 BAM za kamion.
	- Početna rješenja: 30 marketa 11 ruta i 5.778,98 BAM, 100 marketa 28 ruta i 14.726,17 BAM. Raniji rezultati nisu uporedivi s ovima.

21.12.2026. - Tabu pretraga
	- tabu.py koristi isti zapis rješenja, iste poteze i istu ocjenu kao SA. U svakom koraku ide u najboljeg dopustivog susjeda koji nije zabranjen, i kad je gori od trenutnog. Zabranjeno je vratiti ono što je potez uklonio („market m je bio u ruti r“, „ruta r je imala tip t“), osim ako to daje najbolje rješenje dosad (aspiracija).
	- Gleda se uzorak susjeda, jer samo premještanja ima oko 10.000 po rješenju. Budžet se broji u ocjenama, isto kao kod SA, da poređenje bude pošteno.
	- Probano i nije radilo: 30 slučajnih susjeda po koraku. Na instanci 100 dopustivo je samo 5,5 % susjeda, pa u uzorku ostane jedan ili dva, i s 30.000 ocjena nije nađeno nijedno poboljšanje. Sada se uzorak puni dok se ne skupi zadani broj dopustivih kandidata.
	- Ispravljeno: potez koji vrati isto rješenje nikad nije bio zabranjen, pa je pretraga u 60–75 % iteracija stajala u mjestu. Takav susjed se sada preskače. Zabranjena su i zadnja posjećena rješenja, jer potez unutar jedne rute ne mijenja ništa što se inače pamti.

21.12.2026. - Provjere
	- provjera_podataka.py i provjera_algoritama.py računaju vremena i troškove svojom funkcijom, pa se greška u ruta.py vidi kao neslaganje.
	- Na maloj instanci od 5 marketa provjereno je svih 19.440 mogućih rješenja. Optimum je 408,02 BAM i oba algoritma ga nalaze sa svih 5 seedova.
	- Prva verzija testova bila je preslaba: 7 od 11 namjerno ubačenih grešaka nije uhvaćeno. Zato se sada traži poruka baš prekršenog pravila, optimum sa svih 5 seedova i poštovanje budžeta.
	- Ograničenje: provjere su pisane po istim pravilima kao ruta.py, pa hvataju greške u kodu, a ne pogrešno shvaćeno pravilo. Pravila su zato upoređena s tekstom zadatka.

21.12.2026. - Benchmark instance i novi potez
	- Četiri Solomonove i četiri Liu–Shen instance (varijanta FD, podklasa a) provjerene su u izvorima, zajedno s najboljim objavljenim rješenjima.
	- Solomonov cilj (prvo broj vozila, pa udaljenost) zapisan je kao fiksni trošak 10.000 po vozilu. Vrijeme se ne zaokružuje, jer ga ne zaokružuje ni izvor.
	- Probano i nije radilo: na C101, C201 i C201a algoritmi se nisu pomjerili s početnog rješenja, a na RC101a nije tabu. Nije pomoglo ni 300.000 ocjena. Kod Liu–Shen je većina ruta prazna, pa je skoro svaki dopustiv potez otvarao novo vozilo. Sada se nudi samo jedna prazna ruta po tipu.
	- Novi potez, razmjena repova: dvije rute se presijeku i zamijene im se krajevi. Pomjera više marketa odjednom i ne obrće smjer vožnje. U probi, prije ispravke iz sljedeće tačke, tabu je na benchmarku bio bolji (R101 u prosjeku 20 umjesto 21 vozilo), a na vlastitim instancama oko 1 % lošiji. Zadržan je zbog benchmarka.
	- Ispravljeno: kad ovaj potez samo zamijeni dvije cijele rute istog tipa, rješenje ostaje isto, a tabu je to računao kao korak. Zbog toga je prvo poređenje prekinuto i ponovljeno.

21.12.2026. - Podešavanje i poređenje algoritama
	- Parametri oba algoritma birani su istim postupkom: 9 kombinacija, 10 seedova (101–110), 30.000 ocjena. Tabu: 20 kandidata i zabrana 20 koraka. SA: p0 = 0,2 i temperatura na kraju 1.
	- Poređenje (eksperimenti.py, rezultati/tabele.md): 10 instanci, 20 seedova (1–20), 100.000 ocjena po pokretanju. Budžet je broj ocjena, a ne vrijeme, da se rezultat može ponoviti. SA u budžet uračunava i procjenu T0. Svih 400 rješenja prolazi nezavisnu provjeru.
	- Razlika prosjeka provjerava se permutacijskim testom: koliko često slučajna podjela rezultata u dvije grupe da bar toliku razliku.
	- Vlastite instance, prosjek: na 30 marketa SA 4.669,11 i tabu 4.703,51 BAM (najbolje je isto, 4.662,60), a na 100 marketa SA 13.246,56 i tabu 12.960,39 BAM (tabu 2,2 % bolji).
	- Benchmark: tabu je bolji na R101, R201 i C201a, a SA na R101a, RC101a i RC201a. Na C201 je već početno rješenje jednako najboljem objavljenom. Na C101 je prednost tabua na granici (p = 0,047), pa je ne računam kao dokazanu.
	- Gdje koji zakazuje: SA kod velikog fiksnog troška vozila često ne popravi početno rješenje (C101 20/20, C201a 19/20, R201 10/20 pokretanja), vjerovatno jer je T0 u hiljadama, pa dugo prihvata skoro sve. Tabu zaostaje na R101a, RC101a i RC201a, možda zato što 20 kandidata po koraku znači mnogo manje koraka. Ovi razlozi su pretpostavke i nisu mjereni.
	- Sve od 21.12. rađeno je uz pomoć Claudea.

22.12.2026. - Dizajn aplikacije
	- Izabrano: web aplikacija koja se pokreće lokalno. Napravljeno je 12 prototipa (van repozitorija) na već snimljenim rješenjima. U najužem izboru ostale su autokarta i 3D maketa BiH.

23.12.2026. - Aplikacija s mapom
	- Izabrana je 3D maketa. Autokarta ostaje kao rezervni prototip.
	- Probano i odbačeno: maketa koja se okreće mišem, jer je uz 6 puta usporen procesor imala 23 slike u sekundi. Maketa je zato fiksna, a klik na rutu prelazi u ravnu 2D kartu, gdje se bolje vide redoslijed stanica i ulice.
	- Server koristi samo standardnu biblioteku Pythona, a stranica običan JavaScript i SVG. Leaflet je odbačen jer ne može nagnuti kartu u 3D i traži internet za pozadinu, a framework (Vue, React) jer za jednu stranicu nije potreban.
	- Algoritam radi u posebnom procesu (pokretanje.py), a aplikacija broji ocjene i tako prikazuje napredak. Isti seed daje isti trošak kao eksperimenti.py.
	- Mala flota: početno rješenje može tražiti više vozila nego što firma ima, a SA i tabu primaju samo dopustiv početak. U prvoj verziji pretraga je zato smjela koristiti više vozila, pa je aplikacija nekad javljala neuspjeh i kad rješenje postoji. Sada svako vozilo viška košta dodatnih 10.000 BAM, pa ga se pretraga rješava. Ako ih na kraju i dalje ima previše, prikazuje se neuspjeh s razlogom.
	- Nova instanca (nova_instanca.py): udaljenosti i vremena su iz openrouteservicea, ulica i naselje iz Nominatima, a ono što korisnik ne upiše popunjava se po istim pravilima kao vlastite instance.
	- Crtanje ruta: ORS matrica nema oblik puta, pa se on traži Dijkstrinim algoritmom u mreži puteva iz OSM-a (putevi.py). To služi samo za sliku, a kilometri, vremena i trošak uvijek su iz matrica.
	- Pregledom koda i testiranjem nađene su i ispravljene greške. Najvažnije: mapa se zaglavila kad se iz 2D pređe na drugi algoritam, a dva otvorena taba su miješala rezultate.
	- Zastajkivanje pri zumiranju: prva popravka (pomjeranje gotove slike dok se karta kreće) nije bila dovoljna. Svaki zub točkića bio je jedan skok, a ponovno crtanje hiljada puteva zaustavljalo je prikaz i do 160 ms. Sada zum teče između zuba, a puteve crta poseban proces u pregledniku (web/crtac.js), pa mapa ne čeka na njega.
	- Benchmark ploča je bila uvijek od 0 do 100, pa je kod Solomonovih R instanci (kupci od 2 do 67) desna trećina bila prazna. Sada je ploča velika koliko i instanca.
	- Ispravljene su i starije sitnice: provjera matrica nije gledala udaljenosti, main.py je preskakao dio provjera kad market nije posjećen, pad jednog pokretanja prekidao je cijelo poređenje, a SA je javljao neuspjeh na instanci s nekoliko marketa samo za kombi, jer nije imao iz čega procijeniti T0.
	- Nova instanca još nije isprobana s pravim openrouteservice ključem.
	- Rađeno uz pomoć Claudea.

24.12.2026. - Raspored repozitorija, GitHub Pages i telefon
	- Repozitorij je podijeljen u foldere: src (kod), data (podaci), docs (dokumentacija), a web, provjere i rezultati su ostali gdje su bili. Podaci nisu mijenjani.
	- Aplikacija je objavljena na GitHub Pages. Pages ne može pokretati Python server, pa isti Python kod radi u pregledniku pomoću Pyodidea. Prepisivanje algoritama u JavaScript je odbačeno, jer bi postojale dvije verzije istog algoritma. Isti seed na instanci s 30 marketa daje isti trošak kao u rezultati/pokretanja.csv.
	- Na telefonu je pozadina karte bila crna, a 3D maketa premala. Razmatrana je posebna autokarta za telefone, ali bi to bila druga stranica za održavanje. Umjesto toga telefoni i tableti odmah dobijaju ravnu 2D kartu, bez sjene i sunca.
	- Ispravljeno: klik na vozilo ili na „Nova instanca“ prije nego što se sve učita ostavljao je mapu u pogrešnom prikazu.
	- Dodane skripte prikupi_lokacije.py (Overpass) i prikupi_matrice.py (openrouteservice). Rezultat upisuju u data/ponovo/ i porede ga sa sačuvanim podacima, koje ne diraju, jer su iz njih izračunati svi rezultati.
	- Nova instanca je isprobana s pravim openrouteservice ključem i radi. Ključ se na stranici ne sprema, a na računaru je u fajlu koji ne ide na GitHub.
	- Matrice su ponovo preuzete radi provjere: 97,5 % udaljenosti i 95 % vremena razlikuje se najviše 1 % od sačuvanih. Najveća razlika je 28 % na putu od oko 3 km (0,9 km). Sačuvane matrice ostaju, jer su iz njih izračunati svi rezultati.
	- Rađeno uz pomoć Claudea.

26.12.2026. - Pojednostavljenje koda
	- Razlog: dio koda je bio pretežak za objasniti, s više petlji i uslova u jednoj liniji. Cilj je bio lakši kod uz potpuno iste rezultate.
	- OSM podaci: generator je čitao cijeli odgovor servisa, a trebaju mu samo format prodavnice, vrsta ulice, zabrana za kamione i selo. Sada su u tabeli marketi_osm.csv, jedan red po marketu. Sirovi odgovor ostaje kao dokaz izvora, a provjera_podataka.py poredi tabelu s njim.
	- Složene linije su raspisane u obične petlje i male funkcije, a komentari su skraćeni. Početno rješenje je izdvojeno u pocetno.py.
	- Uklonjeno: validator.py i main.py (posjete i broj vozila sada broji ocjena.py, a ostalo provjeravaju ruta.py i folder provjere), prikupi_lokacije.py i prikupi_puteve.py (podaci su sačuvani i više se ne preuzimaju, a upit za lokacije je u PODACI.md). Dvije skripte za podešavanje spojene su u podesavanje.py.
	- Ispravljene su četiri greške u dijelu za nove instance: početno rješenje je biralo najmanje umjesto najjeftinijeg vozila, dalek market je nekad odbijen iako se može poslužiti, poruka o grešci je navodila i markete koji nisu problem, a slučajno razmješteni marketi su mogli pasti na isto mjesto. Vlastite instance nisu bile pogođene. Za sve četiri postoji test u provjera_aplikacije.py.
	- Dodatni pregled koda (DeepSeek) našao je još dvije greške u istom dijelu, i one su ispravljene: slučajni marketi su se i dalje ponavljali u područjima s malo raskrsnica (Trebinje, Livno), a kad se upiše samo kraj prozora, prozor je mogao ispasti duži nego po pravilu.
	- Isti pregled je našao da SA zbog dvostruke ocjene početnog rješenja dobije jednog susjeda manje od tabua (na 100.000 ocjena). Ostavljeno, jer je razlika zanemariva, a ispravka bi tražila ponavljanje svih eksperimenata.
	- Pregled koda (MiMo) našao je samo netačan opis u tabu.py, i on je ispravljen.
	- Razmatrano i odbačeno: pamćenje već izračunatih ruta. Zajedno s uklanjanjem validatora ubrzalo je algoritme oko 3 puta na vlastitim instancama, ali bi dodalo kod koji treba objasniti, a brzina nije problem.
	- Provjera: logistika_30.json i logistika_100.json su nepromijenjeni, a seed 1 na svih 10 instanci daje iste rute i trošak kao u rezultati/pokretanja.csv. Svih 400 pokretanja nije ponovljeno.
	- Rađeno uz pomoć Claudea.

27.12.2026. - Pregled cijelog koda i popravke
	- Pregledani su cijeli src i provjere: rubni slučajevi, slučajni ulazi i namjerno kvarenje koda, da se vidi koje greške testovi ne uhvate. U algoritmima, podacima i sačuvanim rezultatima nije nađena greška.
	- Na 1.363 male nove instance rezultat je upoređen s potpunom pretragom: nijednom nije prikazan neuspjeh kad rješenje postoji.
	- Mala flota: kazna od 10.000 BAM po vozilu viška (23.12.) zamijenjena je kaznom po kilogramu robe u tim vozilima, da se pretrazi isplati i prebaciti samo jedan market. Ako je upisano premalo vozila jednog tipa, a drugi tip nije upisan, drugi tip dobija po jedno vozilo za svaki market.
	- Ispravljeno kod novih instanci: dalek market je mogao dobiti prozor od 0 do 15 minuta iako je mogao početi ranije, a poruke za loš ključ i loš odgovor servisa nisu bile razumljive. Prva popravka prozora nije bila dobra: kod vrlo dugog istovara selo je dobijalo prozor prije 09:00, pa je dodata i ta granica. Predaleki marketi se sada nabroje odmah, prije traženja ulica. Decimalan seed ili budžet se odbija umjesto da se tiho odsiječe.
	- Ispravljeno na serveru: zahtjev bez dužine tijela prekidao je vezu, a pokretanje koje je puklo nije se prikazivalo kao neuspjeh.
	- Ispravljeno u poređenju: ako algoritam ne uspije u svim pokretanjima, više se ne proglašava boljim po prosjeku uspjelih. Na sačuvane rezultate nije uticalo, jer je svih 400 uspjelo.
	- Dodani su testovi za ono što dosad ništa nije provjeravalo: generator podataka, tabele za rad, vremena dolaska, tačne granice ograničenja, isti budžet za oba algoritma i nova instanca preko servera. Isprobani su na namjerno pokvarenom kodu: svih 20 kvarova je uhvaćeno.
	- Svih 400 pokretanja poređenja je ponovljeno: troškovi, rute i dopustivost isti su kao u pokretanja.csv, razlikuje se samo vrijeme izvršavanja.
	- Provjereno izvan testova: nova instanca s pravim openrouteservice i Nominatim servisom, verzija za GitHub Pages u pregledniku (seed 2 daje isti trošak kao sačuvani rezultat), a kupci i vozila benchmark instanci i Solomonova najbolja rješenja ponovo su upoređeni s izvorima.
	- Rađeno uz pomoć Claudea.

27.12.2026. - Osjetljivost na parametre i slike za rad
	- Izabrani p0 i broj kandidata bili su na rubu ispitanog raspona, pa je provjereno koliko poređenje zavisi od njih: osjetljivost.py pušta SA s p0 = 0,01 i 0,0001 i tabu s 5 i 60 kandidata na svih 10 instanci (još 800 pokretanja, isti seedovi i budžet).
	- Niži p0 popravlja SA na svim instancama osim na 30 marketa i C201. Na 100 marketa se tada više ne razlikuje pouzdano od tabua. Tabu sa 60 kandidata bolji je na benchmark instancama osim C201, ali na 100 marketa je lošiji.
	- Pretpostavka da tabu zaostaje jer napravi premalo koraka nije potvrđena: s 5 kandidata napravi ih više, a rezultat je na R101a, RC101a i RC201a lošiji.
	- Parametri glavnog poređenja nisu mijenjani, jer bi tada bili birani na istim seedovima na kojima se algoritmi porede.
	- Podešavanje je ponovljeno i ispis je sačuvan u rezultati/podesavanje.txt. Dodana je skripta slike.py za slike u radu.
	- Rađeno uz pomoć Claudea.

29.12.2026. - Skraćivanje provjera i seminarski rad
	- Razlog: folder provjere imao je šest programa i 1.542 linije, više nego svi algoritmi zajedno, a svaki dio koda treba znati objasniti.
	- Uklonjeno: provjera_aplikacije.py, provjera_eksperimenti.py i provjera_benchmark.py. Greške koje su našle već su ispravljene, a eksperimenti.py i aplikacija i dalje svako konačno rješenje provjeravaju nezavisnim računom.
	- Uklonjena je i skripta prikupi_matrice.py. Služila je da se matrice jednom ponovo preuzmu i uporede sa sačuvanim (24.12.).
	- Ostalo: provjera_podataka.py (nezavisan račun ruta i ograničenja), provjera_algoritama.py (optimum male instance i namjerno pokvarena rješenja) i provjera_matrica.py.
	- Razmatrano i odbačeno: skraćivanje algoritama i spajanje fajlova u src. Koda za objasniti ne bi bilo manje, a bio bi teži za čitanje.
	- Mana: aplikacija više nema automatski test, pa se poslije izmjene mora isprobati ručno.
	- Provjera: novi račun daje isto kao stari za svih 400 sačuvanih rješenja. Od šest namjernih kvarova uhvaćeno je pet. Tabu bez zabrane poteza prolazi, jer na maloj instanci i tada nađe optimum.
	- Seminarski rad je dodan u docs. Pri poređenju s kodom ispravljena su dva broja za instancu s 30 marketa: nedopustivo je oko 83 % susjeda (pisalo je 85 %), a početna temperatura je oko 150 (pisalo je 130).
	- Rađeno uz pomoć Claudea.

29.12.2026. - Oznaka valute, početak dana i video
	- U aplikaciji, ispisima, opisu podataka i seminarskom radu umjesto BAM piše KM. Iznosi su isti. Nazivi polja (_bam) i oznaka valute u JSON fajlovima nisu mijenjani, da podaci ostanu isti.
	- Kad se instanca učita, dan sada kreće od početka radnog vremena centra (06:00), a ne od 30 % dana (09:36).
	- Slika 4 je ponovo nacrtana zbog oznake na osi: svih 80 pokretanja dalo je iste troškove kao u pokretanja.csv. Ponovo su snimljene i slike aplikacije u radu.
	- U seminarski rad je dodan link na video, a uz .docx je sada i PDF.
	- Rađeno uz pomoć Claudea.

29.12.2026. - Graf napretka u aplikaciji
	- Dodan je graf koji pokazuje kako najbolji nađeni trošak pada dok algoritam troši ocjene (web/graf.js). SA i tabu su na istom grafu.
	- Prva verzija je crtala samo ono što stranica dobije svakih 250 ms. Na maloj instanci linija je zato bila ravna, a gotova rješenja nisu imala graf. Sada pokretanje.py pamti početni trošak i svako poboljšanje.
	- Krive za gotova rješenja (seed 1) su u rezultati/tokovi.json, a pravi ih python src/pokretanje.py. Ako se promijene algoritmi ili podaci, treba ih ponovo napraviti.
	- sa.py, tabu.py i rezultati eksperimenata nisu mijenjani. Svih 20 krivih počinje i završava na troškovima iz pokretanja.csv.
	- Ravna linija znači da algoritam nije popravio početno rješenje: na C201 je ono već jednako objavljenom, a na C201a SA zaglavi.
	- Dugme Pokreni je sada isključeno dok se stranica ne učita, jer je raniji klik pravio grešku.
	- Rađeno uz pomoć Claudea.

29.12.2026. - Popravke aplikacije poslije pregleda koda
	- Pregledani su src, provjere i web. Ispravljeno je 12 grešaka, sve u aplikaciji. Algoritmi, podaci i rezultati eksperimenata nisu mijenjani.
	- Poređenje na karticama: iznos „skuplje/jeftinije za“ računao se i kad su algoritmi radili s različitim brojem ocjena ili seedom. Sada se tada ispisuje da uslovi nisu isti.
	- Rute su nekad ostajale nacrtane pravim linijama, jer je stranica put smatrala poznatim čim ga zatraži. Sada čeka zahtjev koji je u toku, a neuspjeli traži ponovo.
	- Nova instanca: prevelika količina, obrnut prozor i tip vozila kojeg nema odbijaju se prije slanja servisima, a ne poslije skoro dvije minute. Dok se instanca pravi, klik na mapu ne radi ništa.
	- Granica: slučajno razmještanje je u 8 od 2.000 slučajeva biralo raskrsnicu preko Une ili Save, pa se sada provjerava granica. Pojednostavljena granica ostavlja centar Kozarske Dubice 200 m van BiH, pa se klik prihvata i do 2 km od takvog grada. Veće odstupanje za cijelu granicu je odbačeno, jer bi se tada mogao izabrati Slavonski Brod.
	- Ostalo: izbor instance dok se prva učitava, promjena veličine prozora pri povratku s vozila, desni klik na karti, dan koji se sam pusti usred novog računanja i tip .js fajlova na Windowsu.
	- Jedan nalaz je odbačen: tipka Enter u postavkama ne prekida računanje.
	- Provjera: svaka greška je ponovljena na staroj verziji, pa isprobana na novoj, lokalno i u verziji za GitHub Pages. Nova instanca je isprobana s lažnim servisima, a Windows je samo simuliran.
	- Rađeno uz pomoć Claudea.

29.12.2026. - Pregled prema zadatku i seminaru, greška s praznim rutama
	- Upoređeni su zadatak, seminarski rad i kod. Tabele 4, 5, 6, 7 i 9 iste su kao fajlovi u rezultati/, a svih 400 sačuvanih rješenja je dopustivo i ima tačan trošak.
	- Nađena je greška u pretrazi: promjena tipa mijenja i to koliko praznih ruta svakog tipa ostaje. Zato slobodno vozilo nekad nema praznu rutu, pa ga premještanje i razmjena repova ne mogu otvoriti.
	- Koliko se dešava: kod SA na 100 marketa u oko 35 % koraka nema prazne rute za slobodan kamion, a na 30 marketa u oko 21 % koraka za slobodan kombi. Kod tabua se to skoro ne dešava. Solomonove instance imaju samo jedan tip, a u probi na Liu–Shen instancama (seed 1) nije se desilo nijednom.
	- Probna ispravka: za svaki tip uvijek ima dovoljno praznih ruta, a ocijeni i dalje odbija višak vozila. S istih 20 seedova prosjek SA je 4.667,66 umjesto 4.669,11 (30 marketa) i 13.289,94 umjesto 13.246,56 (100), a tabua 4.688,96 umjesto 4.703,51 i 12.966,02 umjesto 12.960,39. Na 30 marketa i dalje je bolji SA (p = 0,0066), a na 100 tabu (p = 0,0001).
	- Odluka: kod se ne mijenja. Rješenja su dopustiva i zaključak je isti, a ispravka bi tražila novo podešavanje, sva pokretanja i nove tabele pred sam rok. Greška je navedena u seminarskom radu (5.3). Skripta za probu nije u repozitoriju.
	- Ispitana je i zabrana duža od 20 iteracija, istim postupkom kao podešavanje: za 40 i 80 prosjek je 4.736,24 i 4.739,95 KM na 30 marketa i 13.427,68 i 13.439,73 KM na 100, a za 20 je 4.710,38 i 13.376,58. Izbor zato ostaje.
	- Ispravljeno u radu: u 4.2 je pisalo da je u 4.9 ispitano i trajanje zabrane, a nije. U 4.3 je dodano da se kod Liu–Shen instanci koristi varijanta s udaljenošću (FD).
	- Rađeno uz pomoć Claudea.
