"""Provjera programa za eksperimente i sačuvanih rezultata.

  1. Lažni algoritmi: neuspjeh se mora vidjeti kao neuspjeh, a oba algoritma dobijaju isti seed i budžet.
  2. Sačuvani rezultati: svako rješenje iz pokretanja.csv je dopustivo i ima upisani trošak,
     a tabele.md se iz tog fajla dobiju iste.

Pokretanje: python provjere/provjera_eksperimenti.py
"""
import csv
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import eksperimenti
from eksperimenti import (
    permutacijski_test, pokreni, tabela_benchmark, tabela_razlika, tabela_troskova)
from ocjena import ocijeni
from susjedi import kopija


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


DOBIJENO = []  # (seed, budžet) koje je dobio lažni algoritam zapisi_seed


def zapisi_seed(inst, pocetno, seed, budzet):
    DOBIJENO.append((seed, budzet))
    return vrati_pocetno(inst, pocetno, seed, budzet)


def procitaj_pokretanja():
    """Redovi iz pokretanja.csv s brojevima i listama umjesto teksta, kakve pravi eksperimenti.pokreni."""
    rezultati = []
    with open(eksperimenti.FOLDER_REZULTATA / "pokretanja.csv", encoding="utf-8", newline="") as f:
        for red in csv.DictReader(f):
            for kolona in ("vozila_po_tipu", "greske", "rute"):
                red[kolona] = json.loads(red[kolona])
            for kolona in ("pocetni_trosak", "trosak", "udaljenost"):
                if red[kolona] != "":  # prazno je kod neuspjelog pokretanja
                    red[kolona] = float(red[kolona])
            for kolona in ("seed", "budzet", "vozila"):
                if red[kolona] != "":
                    red[kolona] = int(red[kolona])
            red["dopustivo"] = red["dopustivo"] == "True"
            rezultati.append(red)
    return rezultati


def provjeri_sacuvane_rezultate():
    greske = []
    rezultati = procitaj_pokretanja()
    instance = {}
    for ime in eksperimenti.VLASTITE + eksperimenti.SVE_INSTANCE:
        instance[ime], _ = eksperimenti.ucitaj(ime)
        for algoritam in ("SA", "tabu"):
            seedovi = [r["seed"] for r in rezultati if r["instanca"] == ime and r["algoritam"] == algoritam]
            if seedovi != list(range(1, 21)):
                greske.append(f"{ime} {algoritam}: seedovi nisu 1-20")

    for r in rezultati:
        if not r["dopustivo"]:
            greske.append(f"pokretanja.csv: {r['instanca']} {r['algoritam']} seed {r['seed']} nije uspjelo: {r['greske']}")
            continue
        inst = instance[r["instanca"]]
        mat = (inst["indeks"], inst["udaljenosti"], inst["vremena"])
        greske_rute, trosak = eksperimenti.greske_rjesenja(inst, mat, r["rute"])
        if greske_rute or abs(trosak - r["trosak"]) > 0.01 or r["budzet"] != eksperimenti.BUDZET:
            greske.append(f"pokretanja.csv: {r['instanca']} {r['algoritam']} seed {r['seed']} nije ispravno")

    pravi_folder = eksperimenti.FOLDER_REZULTATA
    with open(pravi_folder / "tabele.md", encoding="utf-8") as f:
        sacuvane_tabele = f.read()
    with tempfile.TemporaryDirectory() as folder:
        eksperimenti.FOLDER_REZULTATA = Path(folder)
        if eksperimenti.spremi(rezultati) != sacuvane_tabele:
            greske.append("tabele.md se ne slaže s pokretanja.csv")
    eksperimenti.FOLDER_REZULTATA = pravi_folder
    return greske


def main():
    greske = provjeri_sacuvane_rezultate()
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

    # Algoritam koji uspije samo ponekad ne smije biti proglašen boljim po prosjeku uspjelih pokretanja.
    dobar_tabu = dict(dobar, algoritam="tabu")  # kopija istog rezultata pod drugim imenom
    los_sa = dict(los, algoritam="SA")
    for neuspio in (los, los_sa):
        if "NEUSPJEH" not in tabela_razlika([dobar, dobar_tabu, neuspio], ["C101"]):
            greske.append(f"tabela_razlika poredi iako {neuspio['algoritam']} nije uvijek uspio")

    # Oba algoritma moraju dobiti zadani seed i isti budžet.
    for algoritam in eksperimenti.ALGORITMI:
        eksperimenti.ALGORITMI[algoritam] = zapisi_seed
        eksperimenti.jedan_posao(("C101", algoritam, 7))
    if DOBIJENO != [(7, eksperimenti.BUDZET), (7, eksperimenti.BUDZET)]:
        greske.append(f"SA i tabu nisu dobili isti seed i budžet: {DOBIJENO}")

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
