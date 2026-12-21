"""Provjera da SA i tabu pretraga rade ispravno.

1. Mala instanca (5 marketa iz instance 30): provjera SVIH mogućih rješenja daje pravi
   optimum, a SA i tabu ga moraju naći bar s jednim od pet seedova.
2. Prave instance: svako konačno rješenje SA i tabua provjerava nezavisni proračun iz
   provjera_podataka.py (ne ruta.py), trošak se mora slagati, a isti seed mora dati isti rezultat.
3. Namjerno pokvarena rješenja: ocijeni (sudija koju algoritmi koriste) i nezavisna provjera
   moraju prijaviti baš to kršenje (traži se ključna riječ u poruci, ne bilo koja greška).
4. Budžet: algoritam ne smije pozvati ocijeni više puta nego što mu budžet dozvoljava.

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

import sa  # noqa: E402  (cijeli modul, da provjera budžeta može zamijeniti sa.ocijeni)
import tabu  # noqa: E402
from benchmark import ucitaj_benchmark  # noqa: E402
from generisi_podatke import konstruisi_pocetno  # noqa: E402
from ocjena import ocijeni  # noqa: E402
from provjera_podataka import greske_rjesenja  # noqa: E402
from ruta import ucitaj_instancu  # noqa: E402
from sa import dodaj_prazne_rute, procijeni_T0, simulirano_kaljenje  # noqa: E402
from tabu import tabu_pretraga  # noqa: E402

BROJ_POZIVA = 0  # koliko puta je pozvana brojeca_ocjena (provjera budžeta)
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
    for ime, algoritam in (("SA", pokreni_sa), ("tabu", tabu_pretraga)):
        rezultati = []
        for seed in range(1, 6):
            rjesenje, trosak = algoritam(inst, pocetno, seed, 5000)
            if ocijeni(inst, rjesenje)["greske"]:
                greske.append(f"{ime}, seed {seed}: konačno rješenje male instance nije dopustivo")
            rezultati.append(trosak)
        pogodaka = sum(1 for t in rezultati if abs(t - najbolji_trosak) < 0.01)
        print(f"  {ime}: našao optimum u {pogodaka} od 5 seedova, najgori {max(rezultati):.2f} BAM")
        # Ispravan kod nalazi optimum sa svih 5 seedova. Pokvarene verzije (tabu bez tabu liste,
        # SA koji vraća trenutno umjesto najboljeg) nalaze ga u 1-4, pa traženje 5 od 5 njih hvata.
        if pogodaka < 5:
            greske.append(f"{ime} je našao optimum male instance u {pogodaka} od 5 seedova")
    return greske


def provjeri_prave_instance():
    greske = []
    for ime_fajla in ("logistika_30.json", "logistika_100.json"):
        inst = ucitaj_instancu(ime_fajla)
        with open(KORIJEN / ime_fajla, encoding="utf-8") as f:
            podaci = json.load(f)
        mat = (inst["indeks"], inst["udaljenosti"], inst["vremena"])
        pocetno = pocetno_iz_json(inst)
        trosak_pocetnog = ocijeni(inst, pocetno)["trosak"]
        for ime, algoritam in (("SA", pokreni_sa), ("tabu", tabu_pretraga)):
            for seed in (1, 2, 3):
                rjesenje, trosak = algoritam(inst, pocetno, seed, 10000)
                nezavisne_greske, nezavisni_trosak = greske_rjesenja(podaci, mat, rjesenje)
                for g in nezavisne_greske:
                    greske.append(f"{ime_fajla} {ime} seed {seed}: {g}")
                if abs(nezavisni_trosak - trosak) > 0.01:
                    greske.append(f"{ime_fajla} {ime} seed {seed}: trošak {trosak:.2f}, "
                                  f"nezavisno {nezavisni_trosak:.2f}")
                if trosak > trosak_pocetnog + 0.01:
                    greske.append(f"{ime_fajla} {ime} seed {seed}: gore od početnog rješenja")
                napomena = " (bez poboljšanja: budžet je mali)" if abs(trosak - trosak_pocetnog) < 0.01 else ""
                print(f"{ime_fajla} {ime} seed {seed}: {trosak:.2f} BAM, nezavisna provjera "
                      f"{'OK' if not nezavisne_greske else 'PALA'}{napomena}")
            # Isti seed dva puta mora dati isto (ponovljivost svakog broja u radu).
            _, ponovo = algoritam(inst, pocetno, 1, 10000)
            prvi = algoritam(inst, pocetno, 1, 10000)[1]
            if abs(ponovo - prvi) > 1e-9:
                greske.append(f"{ime_fajla} {ime}: isti seed dao {prvi:.2f} i {ponovo:.2f}")
    return greske


def ima_poruku(greske, kljuc):
    """Da li neka poruka o grešci sadrži ključnu riječ (velika i mala slova se ne razlikuju)."""
    for g in greske:
        if kljuc in g.lower():
            return True
    return False


def provjeri_pokvarena_rjesenja():
    """Svako kršenje mora biti prijavljeno i u ocijeni i u nezavisnoj provjeri, i to baš ono:
    ključna riječ se mora naći u poruci. Samo "ima neka greška" nije dovoljno, jer jedno
    pokvareno rješenje često krši više pravila, pa bi test prošao i bez provjere koju testira."""
    greske = []
    inst = ucitaj_instancu("logistika_30.json")
    with open(KORIJEN / "logistika_30.json", encoding="utf-8") as f:
        podaci = json.load(f)
    mat = (inst["indeks"], inst["udaljenosti"], inst["vremena"])
    dobro = pocetno_iz_json(inst)
    samo_kombi = [m["id"] for m in inst["marketi"] if m["dozvoljena_vozila"] == ["kombi"]][0]
    kamion = [r for r in dobro if r["tip"] == "kamion" and r["marketi"]][0]

    slucajevi = []  # (opis, ključna riječ, rješenje, instanca za ocijeni, podaci za nezavisnu provjeru)
    r = copy.deepcopy(dobro)
    r[0]["marketi"].pop()
    slucajevi.append(("market nije posjećen", "posjećen", r, inst, podaci))
    r = copy.deepcopy(dobro)
    r[1]["marketi"].append(r[0]["marketi"][0])
    slucajevi.append(("market posjećen dvaput", "2 puta", r, inst, podaci))
    r = copy.deepcopy(dobro)
    for ruta in r:
        if samo_kombi in ruta["marketi"]:
            ruta["tip"] = "kamion"
    slucajevi.append(("kamion do marketa samo za kombi", "ne smije", r, inst, podaci))
    r = copy.deepcopy(dobro)
    for ruta in r:
        if ruta["marketi"] == kamion["marketi"]:
            ruta["tip"] = "kombi"
    slucajevi.append(("kombi preopterećen", "kapacitet", r, inst, podaci))
    r = copy.deepcopy(dobro)
    for ruta in r:
        if ruta["marketi"]:
            ruta["marketi"].reverse()  # obrnut redoslijed: neki prozor se propusti
    slucajevi.append(("obrnut redoslijed svih ruta", "prozora", r, inst, podaci))

    # Sljedeća dva slučaja koriste ispravno rješenje, ali mijenjaju instancu.
    # Previše vozila: početno rješenje koristi kombije, a u floti nema nijednog.
    inst2 = copy.deepcopy(inst)
    podaci2 = copy.deepcopy(podaci)
    inst2["flota"]["kombi"]["broj"] = 0
    podaci2["flota"]["kombi"]["broj"] = 0
    slucajevi.append(("više kombija nego što ih ima", "vozila", dobro, inst2, podaci2))
    # Kasni povratak: centar zatvara u 12:00, a rute se vraćaju i poslije podne.
    inst3 = copy.deepcopy(inst)
    podaci3 = copy.deepcopy(podaci)
    inst3["centar"]["zatvara_s"] = 12 * 3600
    podaci3["centar"]["zatvara_s"] = 12 * 3600
    slucajevi.append(("povratak poslije zatvaranja centra", "povratak", dobro, inst3, podaci3))

    for opis, kljuc, rjesenje, inst_slucaja, podaci_slucaja in slucajevi:
        u_ocjeni = ima_poruku(ocijeni(inst_slucaja, rjesenje)["greske"], kljuc)
        nezavisno = ima_poruku(greske_rjesenja(podaci_slucaja, mat, rjesenje)[0], kljuc)
        print(f"Pokvareno ({opis}): ocijeni {'hvata' if u_ocjeni else 'NE HVATA'}, "
              f"nezavisna provjera {'hvata' if nezavisno else 'NE HVATA'}")
        if not u_ocjeni or not nezavisno:
            greske.append(f"nije uhvaćeno: {opis}")
    return greske


def brojeca_ocjena(inst, rjesenje):
    """Ista kao ocijeni, ali broji pozive u BROJ_POZIVA."""
    global BROJ_POZIVA
    BROJ_POZIVA += 1
    return ocijeni(inst, rjesenje)


def provjeri_budzet():
    """Poređenje je pošteno samo ako nijedan algoritam ne dobije više ocjena od budžeta.
    Dozvoljeno je budžet + 2: ocjena početnog rješenja i završna provjera najboljeg."""
    global BROJ_POZIVA
    greske = []
    inst = ucitaj_instancu("logistika_30.json")
    pocetno = pocetno_iz_json(inst)
    budzet = 2000
    # Privremeno zamijeni ocijeni u modulima sa i tabu verzijom koja broji, pa vrati pravu.
    sa.ocijeni = brojeca_ocjena
    tabu.ocijeni = brojeca_ocjena
    BROJ_POZIVA = 0
    simulirano_kaljenje(inst, pocetno, seed=1, iteracije=budzet, T0=100, alfa=0.999)
    broj_sa = BROJ_POZIVA
    BROJ_POZIVA = 0
    tabu_pretraga(inst, pocetno, 1, budzet)
    broj_tabu = BROJ_POZIVA
    sa.ocijeni = ocijeni
    tabu.ocijeni = ocijeni
    print(f"Budžet {budzet}: SA je pozvao ocijeni {broj_sa} puta, tabu {broj_tabu} puta")
    for ime, broj in (("SA", broj_sa), ("tabu", broj_tabu)):
        if broj > budzet + 2:
            greske.append(f"{ime} je potrošio {broj} ocjena uz budžet {budzet}")
    return greske


def provjeri_benchmark():
    """Jedna instanca s jednim tipom vozila (Solomon) i jedna s heterogenom flotom (Liu-Shen):
    početno i konačna rješenja moraju proći nezavisnu provjeru, s istim troškom."""
    greske = []
    for ime_instance in ("R101", "R101a"):
        inst = ucitaj_benchmark(ime_instance)
        mat = (inst["indeks"], inst["udaljenosti"], inst["vremena"])
        pocetno = dodaj_prazne_rute(inst, konstruisi_pocetno(inst))
        rezultati = [("početno", pocetno, ocijeni(inst, pocetno)["trosak"])]
        for ime, algoritam in (("SA", pokreni_sa), ("tabu", tabu_pretraga)):
            rjesenje, trosak = algoritam(inst, pocetno, 1, 5000)
            rezultati.append((ime, rjesenje, trosak))
        for ime, rjesenje, trosak in rezultati:
            nezavisne_greske, nezavisni_trosak = greske_rjesenja(inst, mat, rjesenje)
            for g in nezavisne_greske:
                greske.append(f"{ime_instance} {ime}: {g}")
            if abs(nezavisni_trosak - trosak) > 0.01:
                greske.append(f"{ime_instance} {ime}: trošak {trosak:.2f}, nezavisno {nezavisni_trosak:.2f}")
            print(f"{ime_instance} {ime}: {trosak:.2f}, nezavisna provjera {'OK' if not nezavisne_greske else 'PALA'}")
    return greske


def main():
    greske = provjeri_pokvarena_rjesenja() + provjeri_budzet() + provjeri_malu_instancu()
    greske += provjeri_prave_instance() + provjeri_benchmark()
    if greske:
        print(f"PALO: {len(greske)} grešaka")
        for g in greske:
            print("  -", g)
        sys.exit(1)
    print("Sve provjere algoritama prošle.")


if __name__ == "__main__":
    main()
