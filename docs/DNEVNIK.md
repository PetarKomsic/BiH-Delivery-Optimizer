13.11.2026. - Početak rada na projektu
- Odabir projekta:
  - Odabran projekat A - Distribucija robe
- Programski jezik:
  - Python
- Algoritmi:
  - Planirani:
    - Simulated Annealing
    - Adaptive Large Neighborhood Search
    - Potencijalne kasnije izmjene u slučaju prevelike kompleksnosti implementacije kvalitetnog ALNS algoritma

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
- Izabrana je 3D maketa, a autokarta ostaje kao rezerva. Maketa koja se okreće mišem je odbačena, jer je bila spora (23 slike u sekundi uz 6 puta usporen procesor). Klik na rutu zato prelazi u ravnu 2D kartu.
- Server koristi samo standardnu biblioteku Pythona, a stranica običan JavaScript i SVG. Leaflet i framework (Vue, React) su odbačeni.
- Algoritam radi u posebnom procesu i javlja napredak. Isti seed daje isti trošak kao eksperimenti.py.
- Mala flota: prva verzija je dozvoljavala više vozila, pa je aplikacija nekad javljala neuspjeh i kad rješenje postoji. Zato svako vozilo viška košta dodatnih 10.000 BAM, pa ga se pretraga rješava.
- Nova instanca: udaljenosti i vremena su iz openrouteservicea, ulica i naselje iz Nominatima, a ostalo se popunjava po istim pravilima kao vlastite instance.
- Oblik puta za crtanje računa se Dijkstrinim algoritmom (putevi.py). Kilometri i trošak uvijek su iz matrica.
- Zumiranje je zastajkivalo. Prva popravka nije bila dovoljna, pa puteve sada crta poseban proces u pregledniku (web/crtac.js).
- Rađeno uz pomoć Claudea.

24.12.2026. - Raspored repozitorija, GitHub Pages i telefon
- Repozitorij je podijeljen u foldere src, data i docs.
- Aplikacija je objavljena na GitHub Pages, gdje isti Python kod radi u pregledniku pomoću Pyodidea. Prepisivanje u JavaScript je odbačeno, jer bi postojale dvije verzije istog algoritma.
- Telefoni i tableti dobijaju ravnu 2D kartu, jer je 3D maketa na njima bila premala. Posebna stranica za telefone je odbačena.
- Nova instanca je isprobana s pravim openrouteservice ključem i radi.
- Matrice su ponovo preuzete radi provjere: 97,5 % udaljenosti i 95 % vremena razlikuje se najviše 1 %. Sačuvane ostaju, jer su iz njih izračunati svi rezultati.
- Rađeno uz pomoć Claudea.

26.12.2026. - Pojednostavljenje koda
- Dio koda je bio pretežak za objasniti, pa su složene linije raspisane u obične petlje i male funkcije. Cilj su bili isti rezultati.
- Uklonjeni su validator.py, main.py i skripte za preuzimanje koje više ne trebaju. Početno rješenje je izdvojeno u pocetno.py.
- Ispravljene su greške kod novih instanci (izbor vozila, daleki marketi, ponavljanje slučajnih marketa, predug prozor). Vlastite instance nisu bile pogođene.
- SA zbog dvostruke ocjene početnog rješenja dobije jednog susjeda manje od tabua. Ostavljeno, jer je razlika zanemariva.
- Razmatrano i odbačeno: pamćenje već izračunatih ruta. Ubrzalo bi algoritme, ali dodaje kod koji treba objasniti.
- Kod su pregledali i DeepSeek i MiMo.
- Seed 1 na svih 10 instanci daje iste rute i trošak kao prije.
- Rađeno uz pomoć Claudea.

27.12.2026. - Pregled koda i osjetljivost na parametre
- U algoritmima, podacima i rezultatima nije nađena greška. Svih 400 pokretanja je ponovljeno i dalo isto.
- Kazna po vozilu viška zamijenjena je kaznom po kilogramu robe u tim vozilima, da se isplati prebaciti i samo jedan market.
- Ispravljene su greške kod novih instanci i na serveru. Prva popravka prozora dalekog marketa nije bila dobra (selo je dobijalo prozor prije 09:00), pa je dodana i ta granica.
- Ako algoritam ne uspije u svim pokretanjima, više se ne proglašava boljim po prosjeku uspjelih.
- Izabrani p0 i broj kandidata bili su na rubu raspona, pa je osjetljivost.py probao p0 = 0,01 i 0,0001 te 5 i 60 kandidata. Niži p0 popravlja SA na većini instanci. Parametri nisu mijenjani, jer bi se birali na istim seedovima na kojima se algoritmi porede.
- Pretpostavka da tabu zaostaje zbog premalo koraka nije potvrđena: s 5 kandidata ima ih više, a rezultat je lošiji.
- Rađeno uz pomoć Claudea.

29.12.2026. - Provjere, seminarski rad i graf
- Folder provjere imao je više linija nego svi algoritmi, pa su ostale tri provjere: podaci, algoritmi i matrice. Uklonjena je i skripta prikupi_matrice.py. Mana: aplikacija više nema automatski test.
- Seminarski rad i link na video dodani su u repozitorij. Ispravljena su dva broja za 30 marketa: nedopustivo je oko 83 % susjeda, a početna temperatura je oko 150.
- Umjesto BAM piše KM (iznosi su isti), a dan u aplikaciji kreće od 06:00.
- Dodan je graf napretka. Prva verzija na maloj instanci crtala je ravnu liniju, pa sada pokretanje.py pamti svako poboljšanje.
- Rađeno uz pomoć Claudea.

29.12.2026. - Pregledi i greška s praznim rutama
- Pregledom koda ispravljeno je 12 grešaka, sve u aplikaciji. Najvažnije: trošak dva algoritma poredio se i kad su radili s različitim brojem ocjena ili seedom.
- Poređenje sa zadatkom i seminarom našlo je grešku u pretrazi: poslije promjene tipa slobodno vozilo nekad nema praznu rutu, pa ga pretraga ne može otvoriti. Kod SA na 100 marketa to je oko 35 % koraka za kamion.
- Probna ispravka, isti seedovi: prosjek SA je 4.667,66 umjesto 4.669,11 (30 marketa) i 13.289,94 umjesto 13.246,56 (100), a tabua 4.688,96 umjesto 4.703,51 i 12.966,02 umjesto 12.960,39. Poredak algoritama je isti.
- Kod se ne mijenja, jer bi trebalo ponoviti podešavanje, pokretanja i tabele pred sam rok. Greška je navedena u seminarskom radu (5.3).
- Zabrana od 40 i 80 iteracija daje lošiji prosjek nego 20, pa izbor ostaje.
- U seminarskom radu ispravljeni su odjeljci 4.2 (trajanje zabrane nije naknadno ispitano) i 4.3 (Liu–Shen instance su varijanta FD).
- Rađeno uz pomoć Claudea.

30.12.2026. - Skraćivanje dnevnika
- Za početak sam mislio da u dnevniku ima premalo teksta, pa sam rekao Claudeu da ga piše više kao izvještaj, a ne samo kao dnevnik. Zato je ispao ovako dug.
- Danas sam mu rekao da ga skrati, jer više liči na izvještaj nego na moj dnevnik rada. Duža verzija ostaje u git historiji.
- Rađeno uz pomoć Claudea.

31.12.2026. - Provjera seminarskog rada i izvora
- Seminarski rad ima novi raspored poglavlja. U docs ostaje samo PDF, a stari docx je uklonjen.
- Ispravka unosa od 29.12.: zabrana od 40 i 80 iteracija jeste ispitana. Istim postupkom kao podešavanje prosjek je 4.736,24 i 4.739,95 KM na 30 marketa i 13.427,68 i 13.439,73 KM na 100, a za 20 iteracija 4.710,38 i 13.376,58 KM. To sada piše u radu (5.2).
- Greška s praznim rutama sada je u odjeljku 9.2 seminarskog rada, a ne u 5.3.
- Provjereni su izvori. Stubići: strana 3, a ne 4, pravilo je iz 2016. i postoji i termin 23:00–01:00. Potrošnja kombija: navedena stranica daje 11,32 l/100 km, a ne 9,5, i ne spominje 313 CDI. Cijena dizela od 3,40 KM potvrđena je u Oslobođenju, jer nafta.hr prikazuje samo trenutnu cijenu.
- Trošak kombija po kilometru (0,65 KM) nije mijenjan, pa su podaci i rezultati isti. Gorivo je sada oko 60 % tog troška, a ne pola.
- U radu sada jasno piše da su kapaciteti, troškovi, radno vrijeme centra i pravila za narudžbe i prozore pretpostavke.
- Rađeno uz pomoć Claudea.
