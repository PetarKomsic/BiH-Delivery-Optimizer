"""Preuzima iz OpenStreetMapa (servis Nominatim) opis svakog marketa i ulice uz njega.

Pokreće se jednom. Odgovor se čuva u osm_marketi_100.json, pa generator podataka
radi bez interneta i uvijek daje iste podatke (isto kao s ORS matricama).
Pravila servisa: najviše jedan zahtjev u sekundi i ime aplikacije u zaglavlju
User-Agent (https://operations.osmfoundation.org/policies/nominatim/).
"""
import csv
import json
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

PODACI = Path(__file__).resolve().parent.parent / "data"
NOMINATIM = "https://nominatim.openstreetmap.org"
# Servis odbija zahtjeve bez imena aplikacije.
ZAGLAVLJE = {"User-Agent": "bih-delivery-optimizer-student-project"}


def pitaj(putanja, parametri):
    """Šalje jedan GET zahtjev Nominatimu i vraća odgovor kao Python objekat."""
    # urlencode pravi "?a=1&b=2" i ispravno kodira zareze i razmake.
    url = f"{NOMINATIM}/{putanja}?{urllib.parse.urlencode(parametri)}"
    zahtjev = urllib.request.Request(url, headers=ZAGLAVLJE)
    with urllib.request.urlopen(zahtjev, timeout=60) as odgovor:
        podaci = json.load(odgovor)
    time.sleep(1.1)  # pravilo servisa: najviše jedan zahtjev u sekundi
    return podaci


def main():
    with open(PODACI / "lokacije_100.csv", encoding="utf-8") as f:
        marketi = [red for red in csv.DictReader(f) if red["@id"] != "DEPOT"]

    # 1) Opis marketa: tip prodavnice (supermarket ili mala prodavnica), radno vrijeme, adresa.
    #    "lookup" prima do 50 OSM objekata u jednom zahtjevu; "N" znači da je objekat node.
    opisi = []
    for i in range(0, len(marketi), 50):
        osm_ids = ",".join("N" + m["@id"] for m in marketi[i:i + 50])
        opisi += pitaj("lookup", {"osm_ids": osm_ids, "format": "jsonv2",
                                  "extratags": 1, "addressdetails": 1})
    if len(opisi) != len(marketi):
        raise RuntimeError(f"Nominatim je vratio {len(opisi)} od {len(marketi)} marketa.")

    # 2) Najbliža ulica: "reverse" s zoom=17 traži ulicu (ne zgradu) najbližu tački.
    #    extratags donosi oznake ulice kao što su širina i zabrana za kamione, ako postoje.
    ulice = {}
    for m in marketi:
        ulice[m["@id"]] = pitaj("reverse", {"lat": m["@lat"], "lon": m["@lon"], "zoom": 17,
                                            "format": "jsonv2", "extratags": 1})
        # Kad ne nađe ulicu, Nominatim ipak vrati uspjeh (HTTP 200), samo s poljem "error".
        if "error" in ulice[m["@id"]]:
            raise RuntimeError(f"Nominatim nema ulicu za market {m['@id']}: {ulice[m['@id']]['error']}")

    rezultat = {"izvor": NOMINATIM, "datum": date.today().isoformat(),
                "lookup": opisi, "reverse": ulice}
    with open(PODACI / "osm_marketi_100.json", "w", encoding="utf-8") as f:
        json.dump(rezultat, f, ensure_ascii=False, indent=1)
    print(f"Sačuvano: {len(opisi)} opisa marketa i {len(ulice)} ulica.")


if __name__ == "__main__":
    main()
