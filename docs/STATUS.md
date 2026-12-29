Početak rada: 13.11.2026.
Zadnje ažuriranje: 29.12.2026.
Trenutna faza: Priprema za odbranu
Odbrana: Nepoznat datum

Završeno:
	- Podaci: 158 kandidata iz OpenStreetMapa, instance s 30 i 100 marketa, cestovne matrice (openrouteservice) i njihova provjera
	- Logistički podaci po pravilima iz OSM-a (generisi_podatke.py) s početnim dopustivim rješenjima (11 i 28 ruta)
	- Simulacija rute i ocjena rješenja koja imenuje svako prekršeno ograničenje
	- Simulirano kaljenje i tabu pretraga, s podešenim parametrima
	- Osam benchmark instanci (četiri Solomonove i četiri Liu–Shen) s izvorima i najboljim objavljenim rješenjima
	- Poređenje: 10 instanci, 20 seedova, 100.000 ocjena po pokretanju (rezultati/tabele.md)
	- Provjere matrica, početnih rješenja i algoritama, s nezavisnim računom ruta (folder provjere/)
	- Aplikacija s mapom: pokretanje algoritama, raspored vozila, poređenje i nova instanca (isprobana i s pravim openrouteservice ključem)
	- Aplikacija na GitHub Pages: https://petarkomsic.github.io/BiH-Delivery-Optimizer/ (na telefonu ravna 2D karta)
	- Matrice ponovo preuzete i upoređene sa sačuvanim (24.12.)
	- Pojednostavljen kod: OSM podaci u jednoj tabeli (marketi_osm.csv), uklonjene nepotrebne skripte, složene linije raspisane u obične petlje i male funkcije
	- Pregled cijelog koda 27.12.: greške ispravljene, a testovi dopunjeni i isprobani na pokvarenom kodu
	- Skraćene provjere (29.12.): tri programa umjesto šest
	- Seminarski rad (docs/Seminarski rad - Uvod u AI.docx), osim linka na video

Sljedeće:
	1. Video prikaz aplikacije i link u seminarskom radu (rok 31.12.2026)
	2. Priprema za odbranu: ruta.py i ocjena.py, pocetno.py i susjedi.py, sa.py i tabu.py, pa ostali kod

Otvoreno:
	- Provjeriti par 679782248 / 679782249 i uparivanje sa službenim popisom Konzuma
