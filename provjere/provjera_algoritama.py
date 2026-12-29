"""Provjera da SA i tabu pretraga rade ispravno.

1. Mala instanca (5 marketa iz instance 30): ispitaju se SVA moguća rješenja, pa se zna pravi optimum.
   SA i tabu ga moraju naći sa svih pet seedova.
2. Namjerno pokvarena rješenja: ocijeni (koju koriste algoritmi) i nezavisna provjera iz
   provjera_podataka.py moraju prijaviti baš to kršenje.

Pokretanje: python provjere/provjera_algoritama.py
Završava s kodom 1 ako provjera padne.
"""
import copy
import sys
from itertools import permutations, product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))  # moduli projekta

from ocjena import ocijeni
from pocetno import dodaj_prazne_rute, pocetno_iz_json
from provjera_podataka import greske_rjesenja
from ruta import ucitaj_instancu
from sa import pokreni_sa
from tabu import tabu_pretraga

MALI_MARKETI = ["679782249", "679782248", "1307550382", "1676579186", "1232188447"]


def sva_rjesenja(market_ids, tipovi):
    """Sva rješenja za listu marketa: svaki redoslijed, svaka podjela na rute, svaki tip rute."""
    rjesenja = []
    for redoslijed in permutations(market_ids):
        # Svaki rez kaže da li između dva susjedna marketa počinje nova ruta.
        for rezovi in product([False, True], repeat=len(market_ids) - 1):
            rute = [[redoslijed[0]]]
            for i in range(len(rezovi)):
                if rezovi[i]:
                    rute.append([])
                rute[-1].append(redoslijed[i + 1])
            for tipovi_ruta in product(tipovi, repeat=len(rute)):
                rjesenje = []
                for i in range(len(rute)):
                    rjesenje.append({"tip": tipovi_ruta[i], "marketi": rute[i]})
                rjesenja.append(rjesenje)
    return rjesenja


def provjeri_malu_instancu():
    greske = []
    inst = ucitaj_instancu("logistika_30.json")
    inst["marketi"] = [m for m in inst["marketi"] if m["id"] in MALI_MARKETI]
    for tip in inst["flota"]:
        inst["flota"][tip]["broj"] = 5  # dovoljno da svaki market ima svoje vozilo

    rjesenja = sva_rjesenja(MALI_MARKETI, list(inst["flota"]))
    optimum = None
    for rjesenje in rjesenja:
        ocjena = ocijeni(inst, rjesenje)
        if not ocjena["greske"] and (optimum is None or ocjena["trosak"] < optimum):
            optimum = ocjena["trosak"]
    print(f"Mala instanca: {len(rjesenja)} rješenja ispitano, optimum {optimum:.2f} BAM")

    # Početno: svaki market sam, kombijem ako roba stane, inače kamionom.
    pocetno = []
    for m in inst["marketi"]:
        tip = "kombi"
        if m["kolicina_kg"] > inst["flota"]["kombi"]["kapacitet_kg"]:
            tip = "kamion"
        pocetno.append({"tip": tip, "marketi": [m["id"]]})
    pocetno = dodaj_prazne_rute(inst, pocetno)

    for ime, algoritam in (("SA", pokreni_sa), ("tabu", tabu_pretraga)):
        pogodaka = 0
        for seed in range(1, 6):
            rjesenje, trosak = algoritam(inst, pocetno, seed, 5000)
            if not ocijeni(inst, rjesenje)["greske"] and abs(trosak - optimum) < 0.01:
                pogodaka += 1
        print(f"  {ime}: našao optimum u {pogodaka} od 5 seedova")
        if pogodaka < 5:
            greske.append(f"{ime} je našao optimum male instance u {pogodaka} od 5 seedova")
    return greske


def ima_poruku(greske, kljuc):
    """Da li neka poruka o grešci sadrži ključnu riječ (velika i mala slova se ne razlikuju)."""
    for g in greske:
        if kljuc in g.lower():
            return True
    return False


def provjeri_pokvarena_rjesenja():
    """Ključna riječ mora biti u poruci. Samo "ima neka greška" nije dovoljno, jer jedno pokvareno
    rješenje često krši više pravila."""
    inst = ucitaj_instancu("logistika_30.json")
    dobro = pocetno_iz_json(inst)
    for m in inst["marketi"]:
        if m["dozvoljena_vozila"] == ["kombi"]:
            samo_kombi = m["id"]  # jedan market do kojeg smije samo kombi

    slucajevi = []  # (opis, ključna riječ, instanca, rješenje)
    r = copy.deepcopy(dobro)
    r[0]["marketi"].pop()
    slucajevi.append(("market nije posjećen", "posjećen", inst, r))
    r = copy.deepcopy(dobro)
    r[1]["marketi"].append(r[0]["marketi"][0])
    slucajevi.append(("market posjećen dvaput", "2 puta", inst, r))
    r = copy.deepcopy(dobro)
    for ruta in r:
        if samo_kombi in ruta["marketi"]:
            ruta["tip"] = "kamion"
    slucajevi.append(("kamion do marketa samo za kombi", "ne smije", inst, r))
    r = copy.deepcopy(dobro)
    for ruta in r:
        ruta["tip"] = "kombi"
    slucajevi.append(("kombi preopterećen", "kapacitet", inst, r))
    r = copy.deepcopy(dobro)
    for ruta in r:
        ruta["marketi"].reverse()  # obrnut redoslijed: neki prozor se propusti
    slucajevi.append(("obrnut redoslijed svih ruta", "prozora", inst, r))

    # Sljedeća dva slučaja koriste ispravno rješenje, ali mijenjaju instancu.
    bez_kombija = copy.deepcopy(inst)
    bez_kombija["flota"]["kombi"]["broj"] = 0
    slucajevi.append(("više kombija nego što ih ima", "vozila", bez_kombija, dobro))
    kratak_dan = copy.deepcopy(inst)
    kratak_dan["centar"]["zatvara_s"] = 12 * 3600
    slucajevi.append(("povratak poslije zatvaranja centra", "povratak", kratak_dan, dobro))

    greske = []
    for opis, kljuc, inst_slucaja, rjesenje in slucajevi:
        mat = (inst_slucaja["indeks"], inst_slucaja["udaljenosti"], inst_slucaja["vremena"])
        u_ocjeni = ima_poruku(ocijeni(inst_slucaja, rjesenje)["greske"], kljuc)
        nezavisno = ima_poruku(greske_rjesenja(inst_slucaja, mat, rjesenje)[0], kljuc)
        if u_ocjeni and nezavisno:
            print(f"Pokvareno ({opis}): uhvaćeno u obje provjere")
        else:
            greske.append(f"nije uhvaćeno: {opis} (ocijeni: {u_ocjeni}, nezavisna provjera: {nezavisno})")
    return greske


def main():
    greske = provjeri_pokvarena_rjesenja() + provjeri_malu_instancu()
    if greske:
        print(f"PALO: {len(greske)} grešaka")
        for g in greske:
            print("  -", g)
        sys.exit(1)
    print("Sve provjere algoritama prošle.")


if __name__ == "__main__":
    main()
