Početak rada: 13.11.2026.
Zadnje ažuriranje: 24.12.2026.
Trenutna faza: Seminarski rad
Odbrana: Nepoznat datum

Završeno:
	- Podaci: 158 kandidata iz OpenStreetMapa, instance s 30 i 100 marketa, cestovne matrice (openrouteservice) i njihova provjera
	- Logistički podaci po pravilima iz OSM-a (generisi_podatke.py) s početnim dopustivim rješenjima (11 i 28 ruta)
	- Simulacija rute i ocjena rješenja koja imenuje svako prekršeno ograničenje
	- Simulirano kaljenje i tabu pretraga, s podešenim parametrima
	- Osam benchmark instanci (četiri Solomonove i četiri Liu–Shen) s izvorima i najboljim objavljenim rješenjima
	- Poređenje: 10 instanci, 20 seedova, 100.000 ocjena po pokretanju (rezultati/tabele.md)
	- Nezavisne provjere podataka, algoritama, benchmarka, eksperimenata i aplikacije (folder provjere/)
	- Aplikacija s mapom: pokretanje algoritama, raspored vozila, poređenje i nova instanca (isprobana i s pravim openrouteservice ključem)
	- Aplikacija na GitHub Pages: https://petarkomsic.github.io/BiH-Delivery-Optimizer/ (na telefonu ravna 2D karta)
	- Skripte za ponovno preuzimanje lokacija (Overpass) i cestovnih matrica (openrouteservice)

Sljedeće:
	1. Seminarski rad (rok 31.12.2026)
	2. Priprema za odbranu: proći kroz kod, prvo susjedi.py i tabu.py

Otvoreno:
	- Provjeriti par 679782248 / 679782249 i uparivanje sa službenim popisom Konzuma
	- validator.py i main.py su stara provjera, koju je zamijenila ocjena.py: odlučiti da li ostaju
