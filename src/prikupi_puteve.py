"""Preuzima mrežu puteva BiH iz OpenStreetMapa (Overpass API) i pravi od nje mali graf.

Graf služi SAMO za crtanje: aplikacija po njemu traži kojim putem ide linija između dva marketa.
Kilometri i vremena u algoritmima uvijek dolaze iz ORS matrica, nikad odavde.

Pokreće se jednom. Rezultat je u data/putevi_bih.json, pa aplikacija crta rute bez interneta.
Pokretanje: python src/prikupi_puteve.py            (preuzima s interneta, oko minute)
            python src/prikupi_puteve.py odgovor.json  (koristi već preuzet Overpass odgovor)
"""
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

from ruta import haversine_km

PODACI = Path(__file__).resolve().parent.parent / "data"
OVERPASS = "https://overpass-api.de/api/interpreter"
ZAGLAVLJE = {"User-Agent": "bih-delivery-optimizer-student-project"}
UPIT = """[out:json][timeout:90];
area["ISO3166-1"="BA"][admin_level=2]->.bih;
way["highway"~"^(motorway|trunk|primary|secondary|tertiary)(_link)?$"](area.bih);
out geom qt;"""

# Klasa puta za crtanje: 0 autoput, 1 magistralni, 2 regionalni, 3 lokalni.
KLASE = {"motorway": 0, "trunk": 1, "primary": 1, "secondary": 2, "tertiary": 3}
RAZMAK_KM = 0.08  # na liniji ostaje tačka tek kad se odmakne bar 80 m, da fajl bude manji


def preuzmi(upit):
    """Šalje upit Overpassu i vraća odgovor kao Python objekat."""
    podaci = urllib.parse.urlencode({"data": upit}).encode()
    zahtjev = urllib.request.Request(OVERPASS, data=podaci, headers=ZAGLAVLJE)
    with urllib.request.urlopen(zahtjev, timeout=120) as odgovor:
        return json.load(odgovor)


def prorijedi(tacke):
    """Izbacuje tačke koje su preblizu prethodnoj. Prva i zadnja uvijek ostaju."""
    ostaju = [tacke[0]]
    for tacka in tacke[1:-1]:
        if haversine_km(ostaju[-1], tacka) >= RAZMAK_KM:
            ostaju.append(tacka)
    ostaju.append(tacke[-1])
    return ostaju


def najveca_cjelina(broj_cvorova, dionice):
    """Skup čvorova najvećeg povezanog dijela mreže (pretraga u dubinu). Iz odsječenog puta se nigdje ne stiže."""
    susjedi = [[] for _ in range(broj_cvorova)]
    for a, b, *_ in dionice:
        susjedi[a].append(b)
        susjedi[b].append(a)
    posjeceni = set()
    najveca = set()
    for pocetak in range(broj_cvorova):
        if pocetak in posjeceni:
            continue
        cjelina = {pocetak}
        stek = [pocetak]
        while stek:
            for s in susjedi[stek.pop()]:
                if s not in cjelina:
                    cjelina.add(s)
                    stek.append(s)
        posjeceni |= cjelina
        if len(cjelina) > len(najveca):
            najveca = cjelina
    return najveca


def napravi_graf(putevi):
    """Siječe OSM puteve na raskrsnicama. Čvor grafa je raskrsnica ili kraj puta, a dionica je put između dva čvora."""
    # Tačka koja pripada bar dvama putevima je raskrsnica. Krajevi puta se broje dvaput da uvijek budu čvorovi.
    koliko_puta = {}
    for put in putevi:
        for osm_id in put["nodes"] + [put["nodes"][0], put["nodes"][-1]]:
            koliko_puta[osm_id] = koliko_puta.get(osm_id, 0) + 1

    redni_broj = {}  # OSM ID čvora -> redni broj u grafu
    cvorovi = []
    dionice = []
    for put in putevi:
        klasa = KLASE[put["tags"]["highway"].removesuffix("_link")]
        pocetak = None
        tacke = []
        for osm_id, g in zip(put["nodes"], put["geometry"]):
            tacka = (round(g["lat"], 5), round(g["lon"], 5))
            tacke.append(tacka)
            if koliko_puta[osm_id] < 2:
                continue
            if osm_id not in redni_broj:
                redni_broj[osm_id] = len(cvorovi)
                cvorovi.append(tacka)
            if pocetak is not None and pocetak != osm_id:
                km = sum(haversine_km(a, b) for a, b in zip(tacke, tacke[1:]))
                dionice.append((redni_broj[pocetak], redni_broj[osm_id], klasa, round(km, 3), prorijedi(tacke)[1:-1]))
            pocetak = osm_id
            tacke = [tacka]
    return cvorovi, dionice


def main():
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f:
            odgovor = json.load(f)
    else:
        odgovor = preuzmi(UPIT)
    cvorovi, dionice = napravi_graf(odgovor["elements"])

    # Ostaje samo povezana mreža, a čvorovi se ponovo numerišu od 0.
    ostaju = sorted(najveca_cjelina(len(cvorovi), dionice))
    novi_broj = {stari: novi for novi, stari in enumerate(ostaju)}
    rezultat = {
        "izvor": "OpenStreetMap (Overpass API), © OpenStreetMap contributors, ODbL",
        "datum": odgovor["osm3s"]["timestamp_osm_base"],
        "cvorovi": [cvorovi[i] for i in ostaju],
        # [čvor, čvor, klasa, km, [međutačke]]
        "dionice": [(novi_broj[a], novi_broj[b], klasa, km, t) for a, b, klasa, km, t in dionice if a in novi_broj],
    }
    with open(PODACI / "putevi_bih.json", "w", encoding="utf-8") as f:
        json.dump(rezultat, f, ensure_ascii=False, separators=(",", ":"))
    print(f"putevi_bih.json: {len(ostaju)} od {len(cvorovi)} čvorova, {len(rezultat['dionice'])} dionica")


if __name__ == "__main__":
    main()
