"""Provjera programa za eksperimente lažnim algoritmima: neuspjeh se mora vidjeti kao neuspjeh.

Pokretanje: python provjere/provjera_eksperimenti.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import eksperimenti  # noqa: E402
from eksperimenti import (  # noqa: E402
    permutacijski_test, pokreni, tabela_benchmark, tabela_razlika, tabela_troskova)
from ocjena import ocijeni  # noqa: E402
from susjedi import kopija  # noqa: E402


def vrati_pocetno(inst, pocetno, seed, budzet):
    return pocetno, ocijeni(inst, pocetno)["trosak"]


def zaboravi_kupca(inst, pocetno, seed, budzet):
    plan = kopija(pocetno)
    plan[0]["marketi"].pop()
    return plan, ocijeni(inst, plan)["trosak"]


def slazi_trosak(inst, pocetno, seed, budzet):
    return pocetno, 1.0


def izmisli_kupca(inst, pocetno, seed, budzet):
    return [{"tip": pocetno[0]["tip"], "marketi": ["nema me"]}], 1.0


def vrati_nista(inst, pocetno, seed, budzet):
    return None


def main():
    greske = []
    for ime in ("C101", "R101a", "logistika_30.json"):
        dobar = pokreni(ime, "SA", vrati_pocetno, 1, 0)
        if not dobar["dopustivo"]:
            greske.append(f"{ime}: ispravno početno rješenje je odbijeno: {dobar['greske']}")
        if dobar["vozila"] != len(dobar["rute"]) or dobar["vozila"] != sum(dobar["vozila_po_tipu"].values()):
            greske.append(f"{ime}: pogrešan broj vozila")
        for algoritam in (zaboravi_kupca, slazi_trosak):
            if pokreni(ime, "tabu", algoritam, 1, 0)["dopustivo"]:
                greske.append(f"{ime}: {algoritam.__name__} je prošao kao dopustiv")

    # C101: 10 vozila, udaljenost 880,5; objavljeno 828,94 -> 6,2 %.
    dobar = pokreni("C101", "SA", vrati_pocetno, 1, 0)
    los = pokreni("C101", "tabu", zaboravi_kupca, 1, 0)
    for tabela in (tabela_troskova, tabela_benchmark, tabela_razlika):
        tekst = tabela([dobar, los], ["C101"])
        if "NEUSPJEH" not in tekst:
            greske.append(f"{tabela.__name__} ne prikazuje neuspjeh")
    if "10 / 10" not in tabela_benchmark([dobar], ["C101"]) or "6.2 %" not in tabela_benchmark([dobar], ["C101"]):
        greske.append("tabela_benchmark: pogrešna vozila ili odstupanje za C101")

    # Algoritam koji padne ne smije prekinuti ostala pokretanja, nego se vidi kao neuspjeh.
    for algoritam in (izmisli_kupca, vrati_nista):
        eksperimenti.ALGORITMI["tabu"] = algoritam
        pao = eksperimenti.jedan_posao(("C101", "tabu", 1))
        if pao["dopustivo"] or not pao["greske"] or "NEUSPJEH" not in tabela_troskova([dobar, pao], ["C101"]):
            greske.append(f"{algoritam.__name__} nije prikazan kao neuspjeh")

    if permutacijski_test([1, 2, 3, 4, 5, 6], [11, 12, 13, 14, 15, 16]) > 0.01:
        greske.append("permutacijski test ne vidi očiglednu razliku")
    if permutacijski_test([1, 2, 3, 4, 5, 6], [1, 2, 3, 4, 5, 6]) < 0.9:
        greske.append("permutacijski test vidi razliku između istih rezultata")

    if greske:
        print(f"PALO: {len(greske)} grešaka")
        for g in greske:
            print("  -", g)
        sys.exit(1)
    print("Sve provjere programa za eksperimente prošle.")


if __name__ == "__main__":
    main()
