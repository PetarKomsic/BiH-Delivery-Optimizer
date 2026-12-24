"""Traži sve Konzum markete u BiH u OpenStreetMapu (Overpass API) i poredi ih sa sačuvanim kandidatima.

Lokacije su 16.11.2026 izvezene ručno preko Overpass Turba. Ova skripta šalje upit napravljen prema istom
opisu (naziv ili brend Konzum unutar BiH). OSM se stalno mijenja, pa rezultat ne mora biti isti. Zato se upisuje
u data/ponovo/, a data/kandidati_158.csv se ne dira, jer su iz njega izvedeni svi ostali podaci.

Pokretanje: python src/prikupi_lokacije.py   (treba internet)
"""
import csv

from generisi_podatke import PODACI, ucitaj_csv
from prikupi_puteve import preuzmi

# nwr = node, way i relation. "out center" za obris zgrade vraća i njegovu sredinu.
UPIT = """[out:json][timeout:90];
area["ISO3166-1"="BA"][admin_level=2]->.bih;
(
  nwr["name"~"konzum",i](area.bih);
  nwr["brand"~"konzum",i](area.bih);
);
out center;"""
OZNAKE = ["name", "brand", "addr:city", "addr:street", "addr:housenumber"]
KOLONE = ["@type", "@id"] + OZNAKE + ["@lat", "@lon"]


def u_red(objekat):
    """Pretvara OSM objekat u red tabele s istim kolonama kao kandidati_158.csv."""
    oznake = objekat.get("tags", {})
    mjesto = objekat.get("center", objekat)  # node ima koordinate direktno, a way u polju center
    red = {"@type": objekat["type"], "@id": str(objekat["id"]), "@lat": mjesto["lat"], "@lon": mjesto["lon"]}
    for oznaka in OZNAKE:
        red[oznaka] = oznake.get(oznaka, "")
    return red


def main():
    redovi = [u_red(o) for o in preuzmi(UPIT)["elements"]]
    redovi.sort(key=lambda r: (r["@type"], int(r["@id"])))
    folder = PODACI / "ponovo"
    folder.mkdir(exist_ok=True)
    with open(folder / "kandidati.csv", "w", encoding="utf-8", newline="") as f:
        pisac = csv.DictWriter(f, KOLONE)
        pisac.writeheader()
        pisac.writerows(redovi)

    novi = {(r["@type"], r["@id"]) for r in redovi}
    stari = {(r["@type"], r["@id"]) for r in ucitaj_csv("kandidati_158.csv")}
    print(f"Nađeno {len(novi)} objekata, sačuvano u data/ponovo/kandidati.csv.")
    print(f"Od {len(stari)} sačuvanih kandidata nađeno je {len(novi & stari)}.")
    print("Sačuvani, a sada ih nema:", sorted(stari - novi) or "nijedan")
    print("Novi u odnosu na sačuvane:", sorted(novi - stari) or "nijedan")


if __name__ == "__main__":
    main()
