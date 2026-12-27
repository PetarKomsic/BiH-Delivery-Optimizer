"""Provjera da SA i tabu pretraga rade ispravno.

1. Mala instanca (5 marketa iz instance 30): provjera SVIH mogućih rješenja daje pravi
   optimum, a SA i tabu ga moraju naći sa svih pet seedova.
2. Prave instance: svako konačno rješenje SA i tabua provjerava nezavisni proračun iz
   provjera_podataka.py (ne ruta.py), trošak se mora slagati, a isti seed mora dati isti rezultat.
3. Namjerno pokvarena rješenja: ocijeni (sudija koju algoritmi koriste) i nezavisna provjera
   moraju prijaviti baš to kršenje (traži se ključna riječ u poruci, ne bilo koja greška).
4. Budžet: algoritam ne smije pozvati ocijeni više puta nego što mu budžet dozvoljava.
5. Vremena i granice: ruta.py mora dati ista vremena kao nezavisni proračun, a dolazak tačno na kraj prozora,
   povratak tačno u trenutku zatvaranja i teret jednak kapacitetu su dozvoljeni.

Pokretanje iz bilo kojeg foldera:  python provjere/provjera_algoritama.py   (oko 15 sekundi)
Završava s kodom 1 ako ijedna provjera padne.
"""
import copy
import json
import sys
from itertools import permutations, product
from pathlib import Path

KORIJEN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KORIJEN / "src"))  # moduli projekta
sys.path.insert(0, str(KORIJEN / "provjere"))

import sa  # cijeli modul, da provjera budžeta može zamijeniti sa.ocijeni
import tabu
from benchmark import ucitaj_benchmark
from ocjena import ocijeni
from pocetno import dodaj_prazne_rute, konstruisi_pocetno, pocetno_iz_json
from provjera_podataka import greske_rjesenja, provozaj
from ruta import simuliraj_rutu, ucitaj_instancu
from sa import pokreni_sa
from tabu import tabu_pretraga

BROJ_POZIVA = 0  # koliko puta je pozvana brojeca_ocjena (provjera budžeta)
MALI_MARKETI = ["679782249", "679782248", "1307550382", "1676579186", "1232188447"]


def sva_rjesenja(market_ids, tipovi):
    """Sva rješenja za listu marketa: svaki redoslijed, svaka podjela na rute, svaki tip rute."""
    rjesenja = []
    for redoslijed in permutations(market_ids):
        # Svaki rez kaže da li između dva susjedna marketa počinje nova ruta.
        for rezovi in product([False, True], repeat=len(market_ids) - 1):
            rute = []
            trenutna = [redoslijed[0]]
            for i in range(len(rezovi)):
                market_id = redoslijed[i + 1]
                if rezovi[i]:
                    rute.append(trenutna)
                    trenutna = [market_id]
                else:
                    trenutna.append(market_id)
            rute.append(trenutna)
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
        tip = "kombi"
        if m["kolicina_kg"] > inst["flota"]["kombi"]["kapacitet_kg"]:
            tip = "kamion"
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
        pogodaka = 0
        for trosak in rezultati:
            if abs(trosak - najbolji_trosak) < 0.01:
                pogodaka += 1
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
        with open(KORIJEN / "data" / ime_fajla, encoding="utf-8") as f:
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
                napomena = ""
                if abs(trosak - trosak_pocetnog) < 0.01:
                    napomena = " (bez poboljšanja: budžet je mali)"
                print(f"{ime_fajla} {ime} seed {seed}: {trosak:.2f} BAM, "
                      f"grešaka u nezavisnoj provjeri: {len(nezavisne_greske)}{napomena}")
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
    with open(KORIJEN / "data" / "logistika_30.json", encoding="utf-8") as f:
        podaci = json.load(f)
    mat = (inst["indeks"], inst["udaljenosti"], inst["vremena"])
    dobro = pocetno_iz_json(inst)
    for m in inst["marketi"]:
        if m["dozvoljena_vozila"] == ["kombi"]:
            samo_kombi = m["id"]  # jedan market do kojeg smije samo kombi
    for ruta in dobro:
        if ruta["tip"] == "kamion" and ruta["marketi"]:
            kamion = ruta  # jedna ruta koju vozi kamion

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
        if u_ocjeni and nezavisno:
            print(f"Pokvareno ({opis}): hvataju i ocijeni i nezavisna provjera")
        else:
            greske.append(f"nije uhvaćeno: {opis} (ocijeni: {u_ocjeni}, nezavisna provjera: {nezavisno})")
    return greske


def provjeri_vremena_i_granice():
    greske = []
    for ime_fajla in ("logistika_30.json", "logistika_100.json"):
        inst = ucitaj_instancu(ime_fajla)
        mat = (inst["indeks"], inst["udaljenosti"], inst["vremena"])
        rute = []
        for ruta in pocetno_iz_json(inst):
            if ruta["marketi"]:
                rute.append(ruta)
        for ruta in rute:
            r = simuliraj_rutu(inst, ruta["tip"], ruta["marketi"])
            dobijeno = ([d["dolazak_s"] for d in r["dostave"]], [d["pocetak_istovara_s"] for d in r["dostave"]],
                        r["povratak_s"], r["teret_kg"], r["udaljenost_km"], r["trosak_bam"])
            if dobijeno != provozaj(inst, mat, ruta["tip"], ruta["marketi"]):
                greske.append(f"{ime_fajla}: ruta.py i nezavisni proračun ne daju isto za {ruta['marketi']}")

    # Zadnja ruta: svako ograničenje se spusti tačno na granicu (dozvoljeno), pa za 1 ispod nje (kršenje).
    zadnji = inst["market_po_id"][r["dostave"][-1]["id"]]
    granice = [
        (zadnji, "termin_do_s", r["dostave"][-1]["pocetak_istovara_s"], "prozora"),
        (inst["centar"], "zatvara_s", r["povratak_s"], "povratak"),
        (inst["flota"][ruta["tip"]], "kapacitet_kg", r["teret_kg"], "kapacitet"),
    ]
    for podaci, polje, granica, kljuc in granice:
        staro = podaci[polje]
        for vrijednost, treba_greska in ((granica, False), (granica - 1, True)):
            podaci[polje] = vrijednost
            u_ruti = ima_poruku(simuliraj_rutu(inst, ruta["tip"], ruta["marketi"])["greske"], kljuc)
            nezavisno = ima_poruku(greske_rjesenja(inst, mat, [ruta])[0], kljuc)
            if u_ruti != treba_greska or nezavisno != treba_greska:
                greske.append(f"{polje} = {vrijednost}: greška treba biti {treba_greska}, a ruta.py kaže {u_ruti}")
        podaci[polje] = staro
    print(f"Vremena i granice: grešaka {len(greske)}")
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
    pokreni_sa(inst, pocetno, 1, budzet)  # broji i ocjene potrošene na procjenu T0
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
            print(f"{ime_instance} {ime}: {trosak:.2f}, grešaka u nezavisnoj provjeri: {len(nezavisne_greske)}")
    return greske


def main():
    greske = provjeri_vremena_i_granice() + provjeri_pokvarena_rjesenja() + provjeri_budzet() + provjeri_malu_instancu()
    greske += provjeri_prave_instance() + provjeri_benchmark()
    if greske:
        print(f"PALO: {len(greske)} grešaka")
        for g in greske:
            print("  -", g)
        sys.exit(1)
    print("Sve provjere algoritama prošle.")


if __name__ == "__main__":
    main()
