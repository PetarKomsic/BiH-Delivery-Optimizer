"""Provjera cestovnih matrica za instancu sa 100 marketa.

Ispisuje:
  - da li matrice imaju nedostajuće ili negativne vrijednosti,
  - da li se matrica za 30 marketa (ORS JSON) poklapa s odgovarajućim dijelom matrice za 100,
  - omjer cestovne i vazdušne udaljenosti (haversine) za sve parove udaljenije od 1 km,
  - koliko parova ima različitu udaljenost A->B i B->A,
  - najbliže parove lokacija (mogući duplikati).

Pokretanje iz korijena repozitorija:  python provjere/provjera_matrica.py
"""
import csv
import json
import math
from pathlib import Path

KORIJEN = Path(__file__).resolve().parent.parent


def ucitaj_matricu(putanja):
    """Vraća rječnik {(od_id, do_id): vrijednost} iz CSV matrice s ID-jevima u prvom redu i koloni."""
    with open(putanja, encoding="utf-8") as f:
        redovi = list(csv.reader(f))
    kolone = redovi[0][1:]
    matrica = {}
    for red in redovi[1:]:
        for do_id, vrijednost in zip(kolone, red[1:]):
            matrica[(red[0], do_id)] = float(vrijednost)
    return kolone, matrica


def haversine_km(a, b):
    """Vazdušna udaljenost u km između dvije tačke (lat, lon)."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def main():
    ids, udaljenosti = ucitaj_matricu(KORIJEN / "udaljenosti_100_km.csv")
    _, vremena = ucitaj_matricu(KORIJEN / "vremena_100_s.csv")

    lose = [k for k, v in {**udaljenosti, **vremena}.items() if not v >= 0]
    print(f"Lokacija: {len(ids)}, nedostajućih ili negativnih vrijednosti: {len(lose)}")

    # Matrica za 30 marketa nema ID-jeve; redoslijed je isti kao u lokacije_30.csv (depot je prvi u ORS zahtjevu).
    with open(KORIJEN / "lokacije_30.csv", encoding="utf-8") as f:
        ids_30 = ["DEPOT"] + [r["@id"] for r in csv.DictReader(f) if r["@type"] != "depot"]
    with open(KORIJEN / "matrix_30_response.json", encoding="utf-8") as f:
        odgovor = json.load(f)
    razlika = 0.0
    for i, a in enumerate(ids_30):
        for j, b in enumerate(ids_30):
            razlika = max(razlika, abs(odgovor["distances"][i][j] - udaljenosti[(a, b)]))
    print(f"Najveća razlika matrice za 30 i dijela matrice za 100: {razlika} km")

    with open(KORIJEN / "lokacije_100.csv", encoding="utf-8") as f:
        koordinate = {r["@id"]: (float(r["@lat"]), float(r["@lon"])) for r in csv.DictReader(f)}

    omjeri = []
    kraca_od_vazdusne = 0
    for a in ids:
        for b in ids:
            if a == b:
                continue
            vazdusna = haversine_km(koordinate[a], koordinate[b])
            if udaljenosti[(a, b)] < vazdusna:
                kraca_od_vazdusne += 1
            if vazdusna > 1:
                omjeri.append(udaljenosti[(a, b)] / vazdusna)
    omjeri.sort()
    print(f"Omjer cestovna/vazdušna (parovi > 1 km, n={len(omjeri)}): "
          f"min {omjeri[0]:.2f}, medijan {omjeri[len(omjeri) // 2]:.2f}, max {omjeri[-1]:.2f}")
    print(f"Parova gdje je cestovna kraća od vazdušne: {kraca_od_vazdusne}")

    asimetricni = sum(1 for i, a in enumerate(ids) for b in ids[i + 1:]
                      if abs(udaljenosti[(a, b)] - udaljenosti[(b, a)]) > 0.5)
    ukupno_parova = len(ids) * (len(ids) - 1) // 2
    print(f"Parova s razlikom A->B i B->A većom od 0,5 km: {asimetricni} od {ukupno_parova}")

    najblizi = sorted((haversine_km(koordinate[a], koordinate[b]), a, b)
                      for i, a in enumerate(ids) for b in ids[i + 1:])[:3]
    for d, a, b in najblizi:
        print(f"Blizak par: {a} i {b}, vazdušno {d * 1000:.0f} m, cestovno {udaljenosti[(a, b)]} km")


if __name__ == "__main__":
    main()
