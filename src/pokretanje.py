"""Pokretanje SA i tabua iz aplikacije: u posebnom procesu, s prikazom napretka.

sa.py i tabu.py se ne mijenjaju. Aplikacija samo funkciju ocijeni, koju oni zovu, zamijeni objektom
Pracenje: on pozove pravu ocijeni, a uz to broji ocjene i pamti najbolje rješenje do tada.
Isti seed zato daje isti rezultat u aplikaciji i u eksperimenti.py.
"""
import json
import multiprocessing
import queue
import time

import sa
import tabu
from benchmark import SVE_INSTANCE
from eksperimenti import FOLDER_REZULTATA, VLASTITE, greske_rjesenja, ucitaj
from nova_instanca import ucitaj_novu
from ocjena import ocijeni
from pocetno import broj_ruta, dodaj_prazne_rute, konstruisi_pocetno
from ruta import simuliraj_rutu

# parametar -> (najmanje, najviše, podrazumijevano)
PARAMETRI = {
    "SA": {
        "budzet": (2000, 1000000, 100000),
        "seed": (0, 10**9, 1),
        "p0": (0.01, 0.99, 0.2),
        "T_kraj": (0.001, 1000, 1),
    },
    "tabu": {
        "budzet": (2000, 1000000, 100000),
        "seed": (0, 10**9, 1),
        "broj_kandidata": (1, 500, 20),
        "trajanje_tabu": (0, 500, 20),
    },
}
RAZMAK_S = 0.25  # koliko često se šalje napredak
TOKOVI = FOLDER_REZULTATA / "tokovi.json"  # pravi ga: python src/pokretanje.py


def procitaj_parametre(algoritam, upisano):
    """Provjerava parametre iz aplikacije i dopunjava one koji nisu upisani."""
    parametri = {}
    for ime, (najmanje, najvise, obicno) in PARAMETRI[algoritam].items():
        vrijednost = upisano.get(ime, obicno)
        if type(vrijednost) not in (int, float) or not najmanje <= vrijednost <= najvise:
            raise ValueError(f"Parametar {ime} mora biti broj od {najmanje} do {najvise}.")
        if ime not in ("p0", "T_kraj"):
            if vrijednost != int(vrijednost):
                raise ValueError(f"Parametar {ime} mora biti cijeli broj.")
            vrijednost = int(vrijednost)
        parametri[ime] = vrijednost
    return parametri


def ucitaj_bilo_koju(ime):
    if ime in VLASTITE + SVE_INSTANCE:
        inst, _ = ucitaj(ime)
        return inst
    return ucitaj_novu(ime)


def instanca_i_pocetno(ime):
    """Vraća (prava instanca, instanca za pretragu, početno rješenje).

    Pohlepna konstrukcija ne gleda broj vozila, pa kod male flote početno rješenje može tražiti vozila
    kojih nema, a SA i tabu primaju samo dopustiv početak. Zato pretraga smije koristiti onoliko vozila
    koliko ih traži početno rješenje, ali se roba u vozilima viška kažnjava (vidi Pracenje). Konačno rješenje
    se uvijek provjerava na pravoj floti: ako je vozila i dalje previše, to je neuspjeh.
    """
    if ime in VLASTITE + SVE_INSTANCE:
        inst, pocetno = ucitaj(ime)
        return inst, inst, pocetno
    inst = ucitaj_novu(ime)
    rute = konstruisi_pocetno(inst)
    flota = {}
    for tip, vozilo in inst["flota"].items():
        flota[tip] = dict(vozilo)
        flota[tip]["broj"] = max(vozilo["broj"], broj_ruta(rute, tip))
    za_pretragu = dict(inst)
    za_pretragu["flota"] = flota
    return inst, za_pretragu, dodaj_prazne_rute(za_pretragu, rute)


def za_prikaz(inst, rjesenje):
    """Rješenje sa svime što stranica prikazuje. Vremena i troškovi se računaju ponovo iz matrica."""
    rute = []
    vozila = {}
    for tip in inst["flota"]:
        vozila[tip] = 0
    for ruta in rjesenje:
        if not ruta["marketi"]:
            continue
        r = simuliraj_rutu(inst, ruta["tip"], ruta["marketi"])
        vozila[ruta["tip"]] += 1
        stanice = []
        for d in r["dostave"]:
            stanice.append([d["id"], d["dolazak_s"], d["pocetak_istovara_s"]])
        rute.append({
            "tip": ruta["tip"], "km": r["udaljenost_km"], "trosak": r["trosak_bam"], "kg": r["teret_kg"],
            "povratak": r["povratak_s"], "stanice": stanice,
        })
    ocjena = ocijeni(inst, rjesenje)
    # Druga, nezavisna provjera istih ograničenja.
    mat = (inst["indeks"], inst["udaljenosti"], inst["vremena"])
    nezavisne_greske, nezavisni_trosak = greske_rjesenja(inst, mat, rjesenje)
    greske = ocjena["greske"]
    if not greske:
        greske = nezavisne_greske
    if abs(nezavisni_trosak - ocjena["trosak"]) > 0.01:
        greske = greske + ["Dvije provjere ne daju isti trošak."]
    return {"trosak": ocjena["trosak"], "km": ocjena["udaljenost"], "vozila": vozila, "greske": greske, "rute": rute}


def kg_viska(inst, rjesenje):
    """Koliko kg robe voze vozila kojih firma nema. Kao višak se uzimaju vozila s najmanje robe.

    Broje se kilogrami, a ne vozila, da se pretrazi isplati i prebaciti samo jedan market iz vozila viška.
    """
    visak = 0
    for tip, vozilo in inst["flota"].items():
        tereti = []  # teret svakog korištenog vozila ovog tipa
        for ruta in rjesenje:
            if ruta["marketi"] and ruta["tip"] == tip:
                teret = 0
                for market_id in ruta["marketi"]:
                    teret += inst["market_po_id"][market_id]["kolicina_kg"]
                tereti.append(teret)
        tereti.sort()
        vozila_viska = len(tereti) - vozilo["broj"]
        if vozila_viska > 0:
            visak += sum(tereti[:vozila_viska])
    return visak


def kazna_po_kg(inst):
    """Kazna u KM za svaki kg u vozilima viška.

    Tolika je da i najlakši market u vozilu viška košta više od najskupljeg mogućeg plana, pa je plan
    bez viška uvijek jeftiniji. Plan ima najviše jedno vozilo i dvije dionice puta po marketu.
    """
    najduza_dionica = 0
    for red in inst["udaljenosti"]:
        najduza_dionica = max(najduza_dionica, max(red))
    fiksni_trosak = 0
    trosak_po_km = 0
    for vozilo in inst["flota"].values():
        fiksni_trosak = max(fiksni_trosak, vozilo["fiksni_trosak_bam"])
        trosak_po_km = max(trosak_po_km, vozilo["trosak_po_km"])
    najskuplji_plan = len(inst["marketi"]) * (fiksni_trosak + 2 * najduza_dionica * trosak_po_km)

    najlaksi = inst["marketi"][0]["kolicina_kg"]
    for market in inst["marketi"]:
        najlaksi = min(najlaksi, market["kolicina_kg"])
    return (najskuplji_plan + 1) / najlaksi


class Pracenje:
    """Radi isto što i ocijeni, a usput javlja napredak i kažnjava vozila kojih u pravoj floti nema."""

    def __init__(self, red, inst, preskoci):
        self.red = red
        self.inst = inst  # prava flota, a ne ona proširena za pretragu
        self.kazna = kazna_po_kg(inst)
        self.preskoci = preskoci  # koliko prvih ocjena se ne pamti (SA ih troši na procjenu T0)
        self.broj = 0
        self.najbolji = None
        self.rute = None
        self.tacke = []  # za graf: [broj ocjena, trošak] za početno rješenje i svako poboljšanje
        self.zadnje = time.perf_counter()

    def __call__(self, inst, rjesenje):
        """Zbog ove metode se objekat poziva kao funkcija: pracenje(inst, rjesenje)."""
        ocjena = ocijeni(inst, rjesenje)
        self.broj += 1
        visak = kg_viska(self.inst, rjesenje)
        ocjena["trosak"] += self.kazna * visak
        if self.broj == 1 and not ocjena["greske"] and not visak:  # oba algoritma prvo ocijene početno rješenje
            self.tacke.append([0, round(ocjena["trosak"], 2)])
        if self.broj > self.preskoci and not ocjena["greske"] and not visak:
            if self.najbolji is None or ocjena["trosak"] < self.najbolji:
                self.najbolji = ocjena["trosak"]
                self.rute = rjesenje
                if not self.tacke or ocjena["trosak"] < self.tacke[-1][1] - 0.005:
                    self.tacke.append([self.broj, round(ocjena["trosak"], 2)])
        # Nova poruka se šalje tek kad stranica pročita staru, da se red ne napuni.
        if time.perf_counter() - self.zadnje > RAZMAK_S and self.red.empty():
            self.zadnje = time.perf_counter()
            rute = []
            if self.rute is not None:
                for ruta in self.rute:
                    if ruta["marketi"]:
                        rute.append(ruta)
            self.red.put({"ocjena": self.broj, "trosak": self.najbolji, "rute": rute, "tacke": self.tacke})
        return ocjena


def _radnik(red, ime, algoritam, parametri):
    """Tijelo posebnog procesa. Rezultat ili razlog neuspjeha šalje kroz red."""
    try:
        inst, za_pretragu, pocetno = instanca_i_pocetno(ime)
    except ValueError as e:  # nema dopustivog početka
        red.put({"neuspjeh": str(e)})
        return
    start = time.perf_counter()
    if algoritam == "SA":
        pracenje = sa.ocijeni = Pracenje(red, inst, preskoci=1001)
        rjesenje, _ = sa.pokreni_sa(za_pretragu, pocetno, parametri["seed"], parametri["budzet"],
                                    parametri["p0"], parametri["T_kraj"])
    else:
        pracenje = tabu.ocijeni = Pracenje(red, inst, preskoci=0)
        rjesenje, _ = tabu.tabu_pretraga(za_pretragu, pocetno, parametri["seed"], parametri["budzet"],
                                         parametri["broj_kandidata"], parametri["trajanje_tabu"])
    rezultat = za_prikaz(inst, rjesenje)
    rezultat["parametri"] = parametri
    rezultat["tacke"] = pracenje.tacke
    rezultat["sekundi"] = time.perf_counter() - start
    red.put({"rezultat": rezultat})


class Pokretanje:
    """Jedno pokretanje algoritma u posebnom procesu, da se stranica ne zamrzne i da se može prekinuti."""

    def __init__(self, ime, algoritam, parametri):
        proces = multiprocessing.get_context("spawn")
        self.red = proces.Queue()
        self.stanje_sada = {"ocjena": 0, "budzet": parametri["budzet"], "trosak": None, "rute": [], "tacke": []}
        self.proces = proces.Process(target=_radnik, args=(self.red, ime, algoritam, parametri), daemon=True)
        self.proces.start()

    def stanje(self):
        radi = self.proces.is_alive()  # prije čitanja reda, da se zadnja poruka ne izgubi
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


def jedan_tok(posao):
    """Graf jednog sačuvanog rješenja (seed 1, podrazumijevani parametri)."""
    ime, algoritam = posao
    red = queue.Queue()
    _radnik(red, ime, algoritam, procitaj_parametre(algoritam, {}))
    poruka = red.get()
    while "rezultat" not in poruka:  # prije rezultata u redu može biti poruka o napretku
        poruka = red.get()
    return ime, algoritam, poruka["rezultat"]["tacke"]


def main():
    """Pravi rezultati/tokovi.json, da aplikacija ima graf i za rješenja koja su već izračunata."""
    poslovi = []
    for ime in VLASTITE + SVE_INSTANCE:
        for algoritam in PARAMETRI:
            poslovi.append((ime, algoritam))
    tokovi = {}
    with multiprocessing.Pool() as procesi:
        for ime, algoritam, tacke in procesi.map(jedan_tok, poslovi, chunksize=1):
            tokovi.setdefault(ime, {})[algoritam] = tacke
    TOKOVI.write_text(json.dumps(tokovi), encoding="utf-8")


if __name__ == "__main__":
    main()
