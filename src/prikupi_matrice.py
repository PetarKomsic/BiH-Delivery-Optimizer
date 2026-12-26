"""Ponovo preuzima cestovne matrice za 100 marketa (openrouteservice) i poredi ih sa sačuvanim.

Treba besplatan ključ u fajlu ors_kljuc.txt u korijenu repozitorija (https://account.heigit.org).
Nove matrice se upisuju u data/ponovo/. Sačuvane u data/ se ne diraju, jer su iz njih izračunati svi rezultati,
a ORS s novijom mapom daje malo drugačije kilometre i vremena.

Pokretanje: python src/prikupi_matrice.py
"""
import csv
import statistics

from generisi_podatke import PODACI
from nova_instanca import cestovne_matrice, ucitaj_kljuc
from ruta import ucitaj_matricu


def upisi(putanja, ids, matrica):
    """CSV s ID-jevima u prvom redu i prvoj koloni. Red je polazište, a kolona odredište."""
    with open(putanja, "w", encoding="utf-8", newline="") as f:
        pisac = csv.writer(f)
        pisac.writerow(["id"] + ids)
        for i in range(len(ids)):
            pisac.writerow([ids[i]] + matrica[i])


def najveca_i_medijan(stara, nova):
    """Razlike između dvije matrice u postocima, za sve parove različitih mjesta."""
    n = len(stara)
    razlike = []
    for i in range(n):
        for j in range(n):
            if i != j and stara[i][j] > 0:
                razlike.append(abs(nova[i][j] - stara[i][j]) / stara[i][j] * 100)
    return max(razlike), statistics.median(razlike)


def uporedi(naziv, stara, nova):
    najveca, medijan = najveca_i_medijan(stara, nova)
    print(f"{naziv}: medijan razlike {medijan:.2f} %, najveća {najveca:.2f} %")


def main():
    kljuc = ucitaj_kljuc()
    ids, stari_km = ucitaj_matricu("udaljenosti_100_km.csv")
    _, stara_vremena = ucitaj_matricu("vremena_100_s.csv")
    polozaji = {}  # ID -> [širina, dužina]
    with open(PODACI / "lokacije_100.csv", encoding="utf-8") as f:
        for red in csv.DictReader(f):
            polozaji[red["@id"]] = [float(red["@lat"]), float(red["@lon"])]
    tacke = []  # istim redom kao u sačuvanim matricama
    for lokacija_id in ids:
        tacke.append(polozaji[lokacija_id])
    km, vremena = cestovne_matrice(tacke, kljuc)

    folder = PODACI / "ponovo"
    folder.mkdir(exist_ok=True)
    upisi(folder / "udaljenosti_100_km.csv", ids, km)
    upisi(folder / "vremena_100_s.csv", ids, vremena)
    uporedi("udaljenosti", stari_km, km)
    uporedi("vremena", stara_vremena, vremena)
    print("Nove matrice su u data/ponovo/.")


if __name__ == "__main__":
    main()
