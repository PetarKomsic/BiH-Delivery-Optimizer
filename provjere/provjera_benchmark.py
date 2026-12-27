"""Provjere učitanih benchmark instanci. Pokretanje: python provjere/provjera_benchmark.py"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from benchmark import SVE_INSTANCE, ucitaj_benchmark


def provjeri_instancu(inst):
    greske = []
    n = len(inst["ids"])
    d = inst["udaljenosti"]

    if inst["ids"][0] != "DEPOT" or inst["indeks"]["DEPOT"] != 0:
        greske.append("Centar nije na indeksu 0.")
    if len(d) != n:
        greske.append(f"Matrica nema {n} redova.")
        return greske
    for red in d:
        if len(red) != n:
            greske.append(f"Matrica nije {n} × {n}.")
            return greske
    if n != 101:
        greske.append(f"Instanca ima {n - 1} kupaca umjesto 100.")

    for i in range(n):
        if d[i][i] != 0:
            greske.append(f"d[{i}][{i}] nije nula.")
        for j in range(n):
            if d[i][j] != d[j][i]:
                greske.append(f"Euklidska matrica nije simetrična za {i}, {j}.")

    # Svaki kupac mora biti dostižan sam: centar -> kupac -> centar.
    # Ako ovo ne prolazi, nijedan algoritam ne može naći dopustivo rješenje.
    najveci_kapacitet = max(v["kapacitet_kg"] for v in inst["flota"].values())
    zatvara = inst["centar"]["zatvara_s"]
    for market in inst["marketi"]:
        i = inst["indeks"][market["id"]]
        pocetak = max(inst["centar"]["otvara_s"] + inst["vremena"][0][i], market["termin_od_s"])
        if pocetak > market["termin_do_s"]:
            greske.append(f"Kupac {market['id']} se ne može stići u svom prozoru.")
        elif pocetak + market["istovar_s"] + inst["vremena"][i][0] > zatvara:
            greske.append(f"Od kupca {market['id']} se ne stiže nazad prije zatvaranja centra.")
        if market["kolicina_kg"] > najveci_kapacitet:
            greske.append(f"Kupac {market['id']} ne stane ni u jedno vozilo.")
    return greske


def provjeri_poznate_vrijednosti():
    """Brojevi izračunati ručno iz izvornog fajla C101 i tabele Liu i Shen."""
    greske = []
    c101 = ucitaj_benchmark("C101")
    # Centar (40, 50), kupac 1 (45, 68): sqrt(5² + 18²) = sqrt(349)
    if not math.isclose(c101["udaljenosti"][0][1], math.sqrt(349)):
        greske.append("C101: pogrešna udaljenost centar -> kupac 1.")
    if sum(m["kolicina_kg"] for m in c101["marketi"]) != 1810:
        greske.append("C101: ukupna potražnja nije 1810.")
    if c101["flota"]["vozilo"]["kapacitet_kg"] != 200 or c101["centar"]["zatvara_s"] != 1236:
        greske.append("C101: pogrešan kapacitet ili horizont.")

    r101a = ucitaj_benchmark("R101a")
    ocekivano = {"A": (30, 50), "B": (50, 80), "C": (80, 140), "D": (120, 250), "E": (200, 500)}
    dobijeno = {t: (v["kapacitet_kg"], v["fiksni_trosak_bam"]) for t, v in r101a["flota"].items()}
    if dobijeno != ocekivano:
        greske.append(f"R101a: pogrešni tipovi vozila {dobijeno}.")
    return greske


if __name__ == "__main__":
    sve_greske = provjeri_poznate_vrijednosti()
    for ime in SVE_INSTANCE:
        sve_greske += [f"{ime}: {g}" for g in provjeri_instancu(ucitaj_benchmark(ime))]

    if sve_greske:
        print(f"Provjera NIJE prošla, grešaka: {len(sve_greske)}")
        for greska in sve_greske:
            print(" -", greska)
        sys.exit(1)
    print(f"Sve provjere prošle za {len(SVE_INSTANCE)} benchmark instanci.")
