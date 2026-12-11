Početak rada: 13.11.2026.
Zadnje ažuriranje: 11.12.2026.
Trenutna faza: Validator i priprema za algoritme
Odbrana: Nepoznat datum

Završeno:
	- Odabran projekt, napravljen GitHub repozitorij, postavljeno virtuelno okruženje
	- README, STATUS, DNEVNIK i PODACI (dokumentacija podataka)
	- 158 kandidata iz OpenStreetMapa, centar na adresi Kamenolom 10, Blažuj, Ilidža
	- Cestovne matrice za 30 i 100 marketa (openrouteservice), provjerene: omjer s vazdušnom udaljenošću, asimetrija, šest ruta ručno u Google Maps
	- logistika_30.json i logistika_100.json s početnim dopustivim rješenjima (9 i 28 ruta), nezavisno ponovo izračunati iz matrica
	- Prvi validator (posjete, flota, pristup, vrijeme, kapacitet), spojen u main
	- Izbor algoritama: simulirano kaljenje i tabu pretraga

Sljedeće:
	1. Učitavanje instance s matricama (ID -> indeks, generička flota)
	2. Validator koji sam simulira rutu iz matrica, računa trošak i imenuje svako prekršeno ograničenje
	3. Simulirano kaljenje, pa tabu pretraga
	4. Najmanje šest benchmark instanci (Solomon, Liu i Shen) s izvorima i najboljim objavljenim rješenjima
	5. Pošteno poređenje (isti budžet, više seedova), demo aplikacija s mapom, seminarski rad

Otvoreno:
	- Obrazložiti vremenske prozore i ograničenja pristupa ili ih izvesti iz pravila
	- Dodati u repozitorij Overpass upit, skriptu za ORS i generator logističkih podataka
	- Provjeriti par 679782248 / 679782249 i uparivanje sa službenim popisom Konzuma
