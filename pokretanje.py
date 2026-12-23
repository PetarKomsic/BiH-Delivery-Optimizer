"""Pokretanje SA i tabua iz aplikacije: u posebnom procesu, s prikazom napretka.

sa.py i tabu.py se ne mijenjaju. Aplikacija samo funkciju ocijeni, koju oni zovu, zamijeni objektom
Pracenje: on pozove pravu ocijeni, a uz to broji ocjene i pamti najbolje rješenje do tada.
Isti seed zato daje isti rezultat u aplikaciji i u eksperimenti.py.
"""
import multiprocessing
import queue
import time

import sa
import tabu
from benchmark import SVE_INSTANCE
from eksperimenti import VLASTITE, greske_rjesenja, ucitaj
from generisi_podatke import konstruisi_pocetno
from nova_instanca import ucitaj_novu
from ocjena import ocijeni
from ruta import simuliraj_rutu

# parametar -> (najmanje, najviše, podrazumijevano). Podrazumijevane vrijednosti su iz podešavanja.
ZAJEDNICKI = {"budzet": (2000, 1000000, 100000), "seed": (0, 10**9, 1)}
PARAMETRI = {
    "SA": {**ZAJEDNICKI, "p0": (0.01, 0.99, 0.2), "T_kraj": (0.001, 1000, 1)},
    "tabu": {**ZAJEDNICKI, "broj_kandidata": (1, 500, 20), "trajanje_tabu": (0, 500, 20)},
}
RAZMAK_S = 0.25  # napredak se šalje najviše četiri puta u sekundi
KAZNA = 10000  # BAM po vozilu viška, mnogo više od bilo koje uštede, pa se pretrazi uvijek isplati da ga ukine


def procitaj_parametre(algoritam, upisano):
    """Provjerava parametre iz aplikacije i dopunjava one koji nisu upisani."""
    parametri = {}
    for ime, (najmanje, najvise, obicno) in PARAMETRI[algoritam].items():
        vrijednost = upisano.get(ime, obicno)
        if type(vrijednost) not in (int, float) or not najmanje <= vrijednost <= najvise:
            raise ValueError(f"Parametar {ime} mora biti broj od {najmanje} do {najvise}.")
        parametri[ime] = vrijednost if ime in ("p0", "T_kraj") else int(vrijednost)
    return parametri


def ucitaj_bilo_koju(ime):
    return ucitaj(ime)[0] if ime in VLASTITE + SVE_INSTANCE else ucitaj_novu(ime)


def instanca_i_pocetno(ime):
    """Vraća (prava instanca, instanca za pretragu, početno rješenje).

    Pohlepna konstrukcija ne gleda broj vozila, pa kod male flote početno rješenje može tražiti vozila
    kojih nema, a SA i tabu primaju samo dopustiv početak. Zato pretraga smije koristiti onoliko vozila
    koliko ih traži početno rješenje, ali se svako vozilo viška kažnjava (vidi Pracenje). Konačno rješenje
    se uvijek provjerava na pravoj floti: ako je vozila i dalje previše, to je neuspjeh.
    """
    if ime in VLASTITE + SVE_INSTANCE:
        inst, pocetno = ucitaj(ime)
        return inst, inst, pocetno
    inst = ucitaj_novu(ime)
    rute = konstruisi_pocetno(inst)
    flota = {}
    for tip, vozilo in inst["flota"].items():
        potrebno = sum(1 for r in rute if r["tip"] == tip)
        flota[tip] = {**vozilo, "broj": max(vozilo["broj"], potrebno)}
    za_pretragu = {**inst, "flota": flota}
    return inst, za_pretragu, sa.dodaj_prazne_rute(za_pretragu, rute)


def za_prikaz(inst, rjesenje):
    """Rješenje sa svime što stranica prikazuje. Vremena i troškovi se računaju ponovo iz matrica."""
    rute = []
    vozila = {tip: 0 for tip in inst["flota"]}
    for ruta in rjesenje:
        if not ruta["marketi"]:
            continue
        r = simuliraj_rutu(inst, ruta["tip"], ruta["marketi"])
        vozila[ruta["tip"]] += 1
        rute.append({
            "tip": ruta["tip"], "km": r["udaljenost_km"], "trosak": r["trosak_bam"], "kg": r["teret_kg"],
            "povratak": r["povratak_s"],
            "stanice": [[d["id"], d["dolazak_s"], d["pocetak_istovara_s"]] for d in r["dostave"]],
        })
    ocjena = ocijeni(inst, rjesenje)
    # Druga, nezavisna provjera istih ograničenja (ista kao u eksperimenti.py).
    mat = (inst["indeks"], inst["udaljenosti"], inst["vremena"])
    nezavisne_greske, nezavisni_trosak = greske_rjesenja(inst, mat, rjesenje)
    greske = ocjena["greske"] or nezavisne_greske
    if abs(nezavisni_trosak - ocjena["trosak"]) > 0.01:
        greske = greske + ["Dvije provjere ne daju isti trošak."]
    return {"trosak": ocjena["trosak"], "km": ocjena["udaljenost"], "vozila": vozila, "greske": greske, "rute": rute}


def visak_vozila(flota, rjesenje):
    """Koliko vozila rješenje koristi preko onoga što firma ima."""
    visak = 0
    for tip, vozilo in flota.items():
        koristi = sum(1 for r in rjesenje if r["marketi"] and r["tip"] == tip)
        visak += max(0, koristi - vozilo["broj"])
    return visak


class Pracenje:
    """Radi isto što i ocijeni, a usput javlja napredak i kažnjava vozila kojih u pravoj floti nema."""

    def __init__(self, red, flota, preskoci):
        self.red = red
        self.flota = flota
        self.preskoci = preskoci  # SA prvo ocijeni 1.001 rješenje samo za procjenu T0, ta se ne pamte
        self.broj = 0
        self.najbolji = None
        self.rute = None
        self.zadnje = time.perf_counter()

    def __call__(self, inst, rjesenje):
        ocjena = ocijeni(inst, rjesenje)
        self.broj += 1
        visak = visak_vozila(self.flota, rjesenje)
        ocjena["trosak"] += KAZNA * visak
        if self.broj > self.preskoci and not ocjena["greske"] and not visak:
            if self.najbolji is None or ocjena["trosak"] < self.najbolji:
                self.najbolji = ocjena["trosak"]
                self.rute = rjesenje
        # Ako stranica ne čita (zatvoren tab), nova poruka se ne šalje, da se red ne napuni i proces ne ostane visiti.
        if time.perf_counter() - self.zadnje > RAZMAK_S and self.red.empty():
            self.zadnje = time.perf_counter()
            rute = [r for r in self.rute or [] if r["marketi"]]
            self.red.put({"ocjena": self.broj, "trosak": self.najbolji, "rute": rute})
        return ocjena


def _radnik(red, ime, algoritam, parametri):
    """Tijelo posebnog procesa. Rezultat ili razlog neuspjeha šalje kroz red."""
    try:
        inst, za_pretragu, pocetno = instanca_i_pocetno(ime)
        start = time.perf_counter()
        if algoritam == "SA":
            sa.ocijeni = Pracenje(red, inst["flota"], preskoci=1001)
            rjesenje, _ = sa.pokreni_sa(za_pretragu, pocetno, parametri["seed"], parametri["budzet"],
                                        parametri["p0"], parametri["T_kraj"])
        else:
            tabu.ocijeni = Pracenje(red, inst["flota"], preskoci=0)
            rjesenje, _ = tabu.tabu_pretraga(za_pretragu, pocetno, parametri["seed"], parametri["budzet"],
                                             parametri["broj_kandidata"], parametri["trajanje_tabu"])
        rezultat = za_prikaz(inst, rjesenje)
        red.put({"rezultat": {**rezultat, "parametri": parametri, "sekundi": time.perf_counter() - start}})
    except ValueError as e:  # nema dopustivog početka ili T0 ne može da se procijeni
        red.put({"neuspjeh": str(e)})


class Pokretanje:
    """Jedno pokretanje algoritma u posebnom procesu, da se stranica ne zamrzne i da se može prekinuti."""

    def __init__(self, ime, algoritam, parametri):
        proces = multiprocessing.get_context("spawn")
        self.red = proces.Queue()
        self.stanje_sada = {"ocjena": 0, "budzet": parametri["budzet"], "trosak": None, "rute": []}
        self.proces = proces.Process(target=_radnik, args=(self.red, ime, algoritam, parametri), daemon=True)
        self.proces.start()

    def stanje(self):
        radi = self.proces.is_alive()  # pita se prije čitanja reda, da se zadnja poruka ne izgubi
        while True:
            try:
                self.stanje_sada.update(self.red.get_nowait())
            except queue.Empty:
                break
        zavrseno = "rezultat" in self.stanje_sada or "neuspjeh" in self.stanje_sada
        if not radi and not zavrseno:
            self.stanje_sada["neuspjeh"] = "Proces s algoritmom je prekinut. Greška je ispisana u terminalu."
        return self.stanje_sada

    def stani(self):
        self.proces.terminate()
        self.proces.join()
