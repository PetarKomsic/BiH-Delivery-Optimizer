"""Prikuplja iz OpenStreetMapa (servis Nominatim) podatke o svakom marketu i ulici uz njega.

  1. korak: preuzmi() pita servis i čuva cijeli odgovor u osm_marketi_100.json.
     Ako taj fajl već postoji, preskače se, pa su podaci uvijek isti i internet ne treba.
  2. korak: iz odgovora se uzima samo ono što treba i pravi se tabela marketi_osm.csv,
     jedan red po marketu. Generator podataka čita samo tu tabelu.

Pravila servisa: najviše jedan zahtjev u sekundi i ime aplikacije u zaglavlju
User-Agent (https://operations.osmfoundation.org/policies/nominatim/).

Pokretanje: python src/prikupi_osm.py
"""
import csv
import json
import time
import urllib.parse
import urllib.request
from datetime import date

from generisi_podatke import PODACI, ucitaj_csv

NOMINATIM = "https://nominatim.openstreetmap.org"
# Servis odbija zahtjeve bez imena aplikacije.
ZAGLAVLJE = {"User-Agent": "bih-delivery-optimizer-student-project"}
ODGOVOR = PODACI / "osm_marketi_100.json"
TABELA = PODACI / "marketi_osm.csv"


def pitaj(putanja, parametri):
    """Šalje jedan GET zahtjev Nominatimu i vraća odgovor kao Python objekat."""
    # urlencode pravi tekst "a=1&b=2" od rječnika.
    url = f"{NOMINATIM}/{putanja}?{urllib.parse.urlencode(parametri)}"
    zahtjev = urllib.request.Request(url, headers=ZAGLAVLJE)
    with urllib.request.urlopen(zahtjev, timeout=60) as odgovor:
        podaci = json.load(odgovor)
    time.sleep(1.1)  # najviše jedan zahtjev u sekundi
    return podaci


def preuzmi():
    """Za svaki market pita dvije stvari: šta je na toj tački i koja mu je najbliža ulica."""
    prodavnice = []
    ulice = {}
    for red in ucitaj_csv("lokacije_100.csv"):
        market_id = red["@id"]
        # lookup = opis objekta po ID-ju; "N" znači da je objekat tačka (node).
        nadjeno = pitaj("lookup", {"osm_ids": "N" + market_id, "format": "jsonv2",
                                   "extratags": 1, "addressdetails": 1})
        if not nadjeno:
            raise RuntimeError(f"Nominatim nema market {market_id}.")
        # reverse = šta je najbliže koordinatama; zoom 17 traži ulicu.
        ulica = pitaj("reverse", {"lat": red["@lat"], "lon": red["@lon"], "zoom": 17,
                                  "format": "jsonv2", "extratags": 1})
        if "error" in ulica:  # servis vrati uspjeh i kad ne nađe ulicu
            raise RuntimeError(f"Nominatim nema ulicu za market {market_id}: {ulica['error']}")
        prodavnice += nadjeno
        ulice[market_id] = ulica

    rezultat = {"izvor": NOMINATIM, "datum": date.today().isoformat(),
                "lookup": prodavnice, "reverse": ulice}
    with open(ODGOVOR, "w", encoding="utf-8") as f:
        json.dump(rezultat, f, ensure_ascii=False, indent=1)


def red_tabele(market_id, format_prodavnice, adresa, ulica):
    """Iz Nominatimovog odgovora uzima samo ono što traže pravila. Koristi ga i nova_instanca.py."""
    oznake = ulica.get("extratags")  # None ako ulica nema dodatnih oznaka
    zabrana = "ne"
    if oznake and oznake.get("hgv") == "no":  # hgv = teretna vozila
        zabrana = "da"
    selo = "ne"
    if "village" in adresa or "hamlet" in adresa:
        selo = "da"
    return {
        "@id": market_id,
        "format": format_prodavnice,
        "vrsta_ulice": ulica["type"],
        "zabrana_kamiona": zabrana,
        "selo": selo,
    }


def main():
    if not ODGOVOR.exists():
        print("Preuzimam podatke, traje oko 4 minute.")
        preuzmi()
    with open(ODGOVOR, encoding="utf-8") as f:
        odgovor = json.load(f)

    tabela = []
    for prodavnica in odgovor["lookup"]:
        market_id = str(prodavnica["osm_id"])
        ulica = odgovor["reverse"][market_id]
        tabela.append(red_tabele(market_id, prodavnica["type"], prodavnica["address"], ulica))

    with open(TABELA, "w", encoding="utf-8", newline="") as f:
        pisac = csv.DictWriter(f, tabela[0].keys(), lineterminator="\n")
        pisac.writeheader()
        pisac.writerows(tabela)
    print(f"{TABELA.name}: {len(tabela)} marketa")


if __name__ == "__main__":
    main()
