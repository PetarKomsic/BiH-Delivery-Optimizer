"""Provjera da SA i tabu pretraga rade ispravno.

1. Mala instanca (5 marketa iz instance 30): provjera SVIH mogućih rješenja daje pravi
   optimum, a SA i tabu ga moraju naći bar s jednim od pet seedova.
2. Prave instance: svako konačno rješenje SA i tabua provjerava nezavisni proračun iz
   provjera_podataka.py (ne ruta.py), trošak se mora slagati, a isti seed mora dati isti rezultat.
3. Namjerno pokvarena rješenja: ocijeni (sudija koju algoritmi koriste) mora prijaviti grešku.

Pokretanje iz bilo kojeg foldera:  python provjere/provjera_algoritama.py   (oko minute)
Završava s kodom 1 ako ijedna provjera padne.
"""
import copy
import json
import random
import sys
from itertools import permutations, product
from pathlib import Path

KORIJEN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KORIJEN))  # moduli projekta su u korijenu
sys.path.insert(0, str(KORIJEN / "provjere"))

from ocjena import ocijeni  # noqa: E402
from provjera_podataka import greske_rjesenja  # noqa: E402
from ruta import ucitaj_instancu  # noqa: E402
from sa import dodaj_prazne_rute, procijeni_T0, simulirano_kaljenje  # noqa: E402
from tabu import tabu_pretraga  # noqa: E402

MALI_MARKETI = ["679782249", "679782248", "1307550382", "1676579186", "1232188447"]


def pokreni_sa(inst, pocetno, seed, budzet):
    """SA kao u sa.py: T0 iz procjene, alfa tako da temperatura na kraju bude 1."""
    T0 = procijeni_T0(inst, pocetno, random.Random(seed))
    alfa = (1 / T0) ** (1 / budzet)
    return simulirano_kaljenje(inst, pocetno, seed=seed, iteracije=budzet, T0=T0, alfa=alfa)


def pocetno_iz_json(inst):
    """Početno rješenje iz JSON-a plus prazne rute za neiskorištena vozila."""
    rute = []
    for r in inst["pocetne_rute"]:
        rute.append({"tip": r["tip"], "marketi": [d["id"] for d in r["dostave"]]})
    return dodaj_prazne_rute(inst, rute)


def sva_rjesenja(market_ids, tipovi):
    """Sva rješenja za listu marketa: svaki redoslijed, svaka podjela na rute, svaki tip rute."""
    for redoslijed in permutations(market_ids):
        # rez[i] == True znači: poslije i-tog marketa u redoslijedu počinje nova ruta
        for rezovi in product([False, True], repeat=len(market_ids) - 1):
            rute = []
            trenutna = [redoslijed[0]]
            for market_id, rez in zip(redoslijed[1:], rezovi):
                if rez:
                    rute.append(trenutna)
                    trenutna = [market_id]
                else:
                    trenutna.append(market_id)
            rute.append(trenutna)
            for tipovi_ruta in product(tipovi, repeat=len(rute)):
                yield [{"tip": t, "marketi": r} for t, r in zip(tipovi_ruta, rute)]


def provjeri_malu_instancu():
    greske = []
    inst = ucitaj_instancu("logistika_30.json")
    inst["marketi"] = [m for m in inst["marketi"] if m["id"] in MALI_MARKETI]
    for tip in inst["flota"]:
        inst["flota"][tip]["broj"] = 5  # dovoljno da svaki market ima svoje vozilo

    najbolji_trosak = None
    broj_rjesenja = 0
    for rjesenje in sva_rjesenja(MALI_MARKETI, list(inst["flota"])):
        broj_rjesenja += 1
        ocjena = ocijeni(inst, rjesenje)
        if not ocjena["greske"] and (najbolji_trosak is None or ocjena["trosak"] < najbolji_trosak):
            najbolji_trosak = ocjena["trosak"]

    # Početno: svaki market sam, kombijem ako roba stane, inače kamionom.
    pocetno = []
    for m in inst["marketi"]:
        tip = "kombi" if m["kolicina_kg"] <= inst["flota"]["kombi"]["kapacitet_kg"] else "kamion"
        pocetno.append({"tip": tip, "marketi": [m["id"]]})
    pocetno = dodaj_prazne_rute(inst, pocetno)
    trosak_pocetnog = ocijeni(inst, pocetno)["trosak"]
    if najbolji_trosak is None or najbolji_trosak > trosak_pocetnog - 1:
        greske.append("mala instanca nije dobar test: optimum nije bolji od početnog rješenja")

    print(f"Mala instanca: {broj_rjesenja} rješenja provjereno, optimum {najbolji_trosak:.2f} BAM, "
          f"početno {trosak_pocetnog:.2f} BAM")
    for ime, algoritam in (("SA", pokreni_sa), ("tabu", lambda i, p, s, b: tabu_pretraga(i, p, s, b))):
        rezultati = []
        for seed in range(1, 6):
            rjesenje, trosak = algoritam(inst, pocetno, seed, 5000)
            if ocijeni(inst, rjesenje)["greske"]:
                greske.append(f"{ime}, seed {seed}: konačno rješenje male instance nije dopustivo")
            rezultati.append(trosak)
        pogodaka = sum(1 for t in rezultati if abs(t - najbolji_trosak) < 0.01)
        print(f"  {ime}: našao optimum u {pogodaka} od 5 seedova, najgori {max(rezultati):.2f} BAM")
        if pogodaka == 0:
            greske.append(f"{ime} nije našao optimum male instance ni s jednim seedom")
    return greske


def provjeri_prave_instance():
    greske = []
    for ime_fajla in ("logistika_30.json", "logistika_100.json"):
        inst = ucitaj_instancu(ime_fajla)
        with open(KORIJEN / ime_fajla, encoding="utf-8") as f:
            podaci = json.load(f)
        mat = (inst["indeks"], inst["udaljenosti"], inst["vremena"])
        pocetno = pocetno_iz_json(inst)
        for ime, algoritam in (("SA", pokreni_sa), ("tabu", lambda i, p, s, b: tabu_pretraga(i, p, s, b))):
            for seed in (1, 2, 3):
                rjesenje, trosak = algoritam(inst, pocetno, seed, 10000)
                nezavisne_greske, nezavisni_trosak = greske_rjesenja(podaci, mat, rjesenje)
                for g in nezavisne_greske:
                    greske.append(f"{ime_fajla} {ime} seed {seed}: {g}")
                if abs(nezavisni_trosak - trosak) > 0.01:
                    greske.append(f"{ime_fajla} {ime} seed {seed}: trošak {trosak:.2f}, "
                                  f"nezavisno {nezavisni_trosak:.2f}")
                print(f"{ime_fajla} {ime} seed {seed}: {trosak:.2f} BAM, nezavisna provjera "
                      f"{'OK' if not nezavisne_greske else 'PALA'}")
            # Isti seed dva puta mora dati isto (ponovljivost svakog broja u radu).
            _, ponovo = algoritam(inst, pocetno, 1, 10000)
            prvi = algoritam(inst, pocetno, 1, 10000)[1]
            if abs(ponovo - prvi) > 1e-9:
                greske.append(f"{ime_fajla} {ime}: isti seed dao {prvi:.2f} i {ponovo:.2f}")
    return greske


def provjeri_pokvarena_rjesenja():
    """Svaka vrsta kršenja mora biti prijavljena i u ocijeni i u nezavisnoj provjeri."""
    greske = []
    inst = ucitaj_instancu("logistika_30.json")
    with open(KORIJEN / "logistika_30.json", encoding="utf-8") as f:
        podaci = json.load(f)
    mat = (inst["indeks"], inst["udaljenosti"], inst["vremena"])
    dobro = pocetno_iz_json(inst)
    samo_kombi = [m["id"] for m in inst["marketi"] if m["dozvoljena_vozila"] == ["kombi"]][0]
    kamion = [r for r in dobro if r["tip"] == "kamion" and r["marketi"]][0]

    pokvarena = {}
    r = copy.deepcopy(dobro)
    r[0]["marketi"].pop()
    pokvarena["market nije posjećen"] = r
    r = copy.deepcopy(dobro)
    r[1]["marketi"].append(r[0]["marketi"][0])
    pokvarena["market posjećen dvaput"] = r
    r = copy.deepcopy(dobro)
    for ruta in r:
        if samo_kombi in ruta["marketi"]:
            ruta["tip"] = "kamion"
    pokvarena["kamion do marketa samo za kombi"] = r
    r = copy.deepcopy(dobro)
    for ruta in r:
        if ruta["marketi"] == kamion["marketi"]:
            ruta["tip"] = "kombi"
    pokvarena["kombi preopterećen"] = r
    r = copy.deepcopy(dobro)
    for ruta in r:
        if ruta["marketi"]:
            ruta["marketi"].reverse()  # obrnut redoslijed: neki prozor se propusti
    pokvarena["obrnut redoslijed svih ruta"] = r
    r = copy.deepcopy(dobro)
    jedan_po_ruti = []
    for ruta in r:
        for market_id in ruta["marketi"]:
            jedan_po_ruti.append({"tip": "kombi", "marketi": [market_id]})
    pokvarena["više kombija nego što ih ima"] = jedan_po_ruti

    for opis, rjesenje in pokvarena.items():
        u_ocjeni = bool(ocijeni(inst, rjesenje)["greske"])
        nezavisno = bool(greske_rjesenja(podaci, mat, rjesenje)[0])
        print(f"Pokvareno ({opis}): ocijeni {'hvata' if u_ocjeni else 'NE HVATA'}, "
              f"nezavisna provjera {'hvata' if nezavisno else 'NE HVATA'}")
        if not u_ocjeni or not nezavisno:
            greske.append(f"nije uhvaćeno: {opis}")
    return greske


def main():
    greske = provjeri_pokvarena_rjesenja() + provjeri_malu_instancu() + provjeri_prave_instance()
    if greske:
        print(f"PALO: {len(greske)} grešaka")
        for g in greske:
            print("  -", g)
        sys.exit(1)
    print("Sve provjere algoritama prošle.")


if __name__ == "__main__":
    main()
