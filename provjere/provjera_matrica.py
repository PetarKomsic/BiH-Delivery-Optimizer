"""Provjera cestovnih matrica za instancu sa 100 marketa.

Ispisuje:
  - da li matrice imaju vrijednost za svaki par, da li je dijagonala 0, a sve ostalo veće od 0,
  - da li se udaljenosti i vremena za 30 marketa (ORS JSON) poklapaju s odgovarajućim dijelom matrica za 100,
  - omjer cestovne i vazdušne udaljenosti (haversine) za sve parove udaljenije od 1 km,
  - koliko parova ima različitu udaljenost A->B i B->A,
  - najbliže parove lokacija (mogući duplikati).
Prve dvije provjere završavaju s kodom 1 ako nešto nije u redu.

Pokretanje iz korijena repozitorija:  python provjere/provjera_matrica.py
"""
import csv
import json
import statistics
import sys
from pathlib import Path

KORIJEN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KORIJEN / "src"))
from ruta import haversine_km

PODACI = KORIJEN / "data"


def ucitaj_matricu(putanja):
    """Vraća (ID-jevi, rječnik {(od_id, do_id): vrijednost}) iz CSV matrice s ID-jevima u prvom redu i koloni."""
    with open(putanja, encoding="utf-8") as f:
        redovi = list(csv.reader(f))
    kolone = redovi[0][1:]
    matrica = {}
    for red in redovi[1:]:
        for do_id, vrijednost in zip(kolone, red[1:]):
            matrica[(red[0], do_id)] = float(vrijednost)
    return kolone, matrica


def main():
    ids, udaljenosti = ucitaj_matricu(PODACI / "udaljenosti_100_km.csv")
    _, vremena = ucitaj_matricu(PODACI / "vremena_100_s.csv")

    lose = []
    for matrica in (udaljenosti, vremena):
        for od_id in ids:
            for do_id in ids:
                vrijednost = matrica.get((od_id, do_id), -1)  # -1 = para nema u fajlu
                if od_id == do_id:
                    ispravno = vrijednost == 0
                else:
                    ispravno = vrijednost > 0  # netačno i za nan
                if not ispravno:
                    lose.append((od_id, do_id))
    print(f"Lokacija: {len(ids)}, nedostajućih ili pogrešnih vrijednosti: {len(lose)}")

    # Matrica za 30 marketa nema ID-jeve; redoslijed je isti kao u lokacije_30.csv, s centrom na početku.
    with open(PODACI / "lokacije_30.csv", encoding="utf-8") as f:
        ids_30 = ["DEPOT"]
        for red in csv.DictReader(f):
            if red["@type"] != "depot":
                ids_30.append(red["@id"])
    with open(PODACI / "matrix_30_response.json", encoding="utf-8") as f:
        odgovor = json.load(f)
    if lose:
        print("PALO: matrice nisu ispravne", lose[:5])
        sys.exit(1)
    razlika_km = 0.0
    razlika_s = 0.0
    for i, a in enumerate(ids_30):
        for j, b in enumerate(ids_30):
            razlika_km = max(razlika_km, abs(odgovor["distances"][i][j] - udaljenosti[(a, b)]))
            razlika_s = max(razlika_s, abs(odgovor["durations"][i][j] - vremena[(a, b)]))
    print(f"Najveća razlika matrica za 30 i dijela matrica za 100: {razlika_km} km, {razlika_s} s")
    if razlika_km > 0 or razlika_s > 0:
        print("PALO: matrica za 30 marketa nije dio matrice za 100")
        sys.exit(1)

    koordinate = {}
    with open(PODACI / "lokacije_100.csv", encoding="utf-8") as f:
        for red in csv.DictReader(f):
            koordinate[red["@id"]] = (float(red["@lat"]), float(red["@lon"]))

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
    print(f"Omjer cestovna/vazdušna (parovi > 1 km, n={len(omjeri)}): "
          f"min {min(omjeri):.2f}, medijan {statistics.median(omjeri):.2f}, max {max(omjeri):.2f}")
    print(f"Parova gdje je cestovna kraća od vazdušne: {kraca_od_vazdusne}")

    asimetricni = 0
    parovi = []  # (vazdušna udaljenost, a, b)
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            a = ids[i]
            b = ids[j]
            if abs(udaljenosti[(a, b)] - udaljenosti[(b, a)]) > 0.5:
                asimetricni += 1
            parovi.append((haversine_km(koordinate[a], koordinate[b]), a, b))
    ukupno_parova = len(ids) * (len(ids) - 1) // 2
    print(f"Parova s razlikom A->B i B->A većom od 0,5 km: {asimetricni} od {ukupno_parova}")

    parovi.sort()
    for d, a, b in parovi[:3]:
        print(f"Blizak par: {a} i {b}, vazdušno {d * 1000:.0f} m, cestovno {udaljenosti[(a, b)]} km")


if __name__ == "__main__":
    main()
