"""Učitavanje benchmark instanci (Solomon 1987, Liu i Shen 1999).

Instanca se vraća kao rječnik istog oblika kao logistika_30.json, uz matrice,
da je isti kod (simulacija rute, ocjena, SA, tabu) može koristiti bez izmjena.
Razlike u pravilima su zapisane u inst["pravila"].

Jedinice: benchmark nema kilograme ni sekunde. Ključevi ipak zadržavaju
sufikse _kg i _s da kod ostane isti; vrijednosti su apstraktne jedinice izvora.
"""

import json
import math
from pathlib import Path

from ruta import marketi_po_id, napravi_indeks

FOLDER = Path(__file__).resolve().parent.parent / "data" / "benchmark"

# Solomon traži prvo što manje vozila, pa što kraću udaljenost. Udaljenost je uvijek ispod 3.000,
# pa uz ovoliki fiksni trošak jedno vozilo manje vrijedi više od svake uštede na putu.
SOLOMON_FIKSNI_TROSAK = 10000

SOLOMON_INSTANCE = ["C101", "R101", "C201", "R201"]
LIU_SHEN_INSTANCE = ["R101a", "C201a", "RC101a", "RC201a"]
SVE_INSTANCE = SOLOMON_INSTANCE + LIU_SHEN_INSTANCE


def euklidska(a, b):
    """Udaljenost u ravni između dvije tačke (x, y), bez zaokruživanja."""
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _ucitaj_cvorove(ime):
    """Čita Solomonov fajl; čvor 0 je centar, ostali su kupci."""
    with open(FOLDER / "solomon" / f"{ime}.json", "r", encoding="utf-8") as fajl:
        podaci = json.load(fajl)
    return podaci["customers"], podaci["vehicle"]


def _napravi_instancu(ime, cvorovi, flota, pravila):
    """Od čvorova iz izvora pravi rječnik istog oblika kao za naše podatke."""
    depo = cvorovi[0]
    koordinate = []
    for c in cvorovi:
        koordinate.append((c["x"], c["y"]))

    ids = ["DEPOT"]
    marketi = []
    for c in cvorovi[1:]:
        ids.append(str(c["id"]))
        marketi.append({
            "id": str(c["id"]),
            "kolicina_kg": c["demand"],
            "istovar_s": c["service_time"],
            "dozvoljena_vozila": list(flota.keys()),  # benchmark nema ograničenja pristupa
            "termin_od_s": c["ready_time"],
            "termin_do_s": c["due_time"],
        })

    # U izvoru je vrijeme vožnje jednako udaljenosti, pa su matrice iste.
    udaljenosti = []
    vremena = []
    for a in koordinate:
        red = []
        for b in koordinate:
            red.append(euklidska(a, b))
        udaljenosti.append(red)
        vremena.append(red[:])

    return {
        "ime": ime,
        "centar": {"id": "DEPOT", "otvara_s": depo["ready_time"], "zatvara_s": depo["due_time"]},
        "flota": flota,
        "marketi": marketi,
        "market_po_id": marketi_po_id(marketi),
        "ids": ids,
        "indeks": napravi_indeks(ids),
        "koordinate": koordinate,
        "udaljenosti": udaljenosti,
        "vremena": vremena,
        "pravila": pravila,
    }


def ucitaj_solomon(ime):
    cvorovi, vozilo = _ucitaj_cvorove(ime)
    flota = {
        "vozilo": {
            "kapacitet_kg": vozilo["capacity"],
            "fiksni_trosak_bam": SOLOMON_FIKSNI_TROSAK,
            "trosak_po_km": 1,
            "broj": vozilo["number"],
        }
    }
    pravila = {
        "izvor": "Solomon (1987)",
        "cilj": "hijerarhijski: broj vozila, pa udaljenost",
        "zaokruzi_vrijeme": False,
        "neogranicena_flota": False,
    }
    return _napravi_instancu(ime, cvorovi, flota, pravila)


def ucitaj_liu_shen(ime):
    """ime je npr. "RC101a": Solomonova instanca + podklasa troškova a, b ili c."""
    solomon_ime = ime[:-1]  # "RC101a" -> "RC101"
    podklasa = ime[-1]
    grupa = solomon_ime[:-2]  # "RC101" -> "RC1"
    kolone = {"a": 1, "b": 2, "c": 3}
    kolona = kolone[podklasa]

    with open(FOLDER / "liu_shen_flota.json", "r", encoding="utf-8") as fajl:
        tipovi = json.load(fajl)["grupe"][grupa]

    cvorovi, _ = _ucitaj_cvorove(solomon_ime)
    broj_kupaca = len(cvorovi) - 1
    flota = {}
    for tip, vrijednosti in tipovi.items():
        flota[tip] = {
            "kapacitet_kg": vrijednosti[0],
            "fiksni_trosak_bam": vrijednosti[kolona],
            "trosak_po_km": 1,
            "broj": broj_kupaca,  # neograničena flota: više vozila nego kupaca nikad ne treba
        }
    pravila = {
        "izvor": "Liu i Shen (1999), varijanta FD",
        "cilj": "fiksni troškovi + udaljenost",
        "zaokruzi_vrijeme": False,
        "neogranicena_flota": True,
    }
    return _napravi_instancu(ime, cvorovi, flota, pravila)


def ucitaj_benchmark(ime):
    if ime[-1] in "abc":
        return ucitaj_liu_shen(ime)
    return ucitaj_solomon(ime)


def najbolje_objavljeno(ime):
    """Vraća zapis iz data/benchmark/najbolja_rjesenja.json za datu instancu."""
    with open(FOLDER / "najbolja_rjesenja.json", "r", encoding="utf-8") as fajl:
        tabela = json.load(fajl)
    if ime[-1] in "abc":
        kljuc = "liu_shen_fd"
    else:
        kljuc = "solomon"
    return tabela[kljuc]["instance"][ime]


def odstupanje_posto(nase, najbolje):
    """Za koliko posto je naše rješenje lošije od najboljeg objavljenog."""
    return (nase - najbolje) / najbolje * 100


if __name__ == "__main__":
    for ime in SVE_INSTANCE:
        inst = ucitaj_benchmark(ime)
        tipovi = ", ".join(inst["flota"])
        print(f"{ime:7} {len(inst['marketi'])} kupaca, horizont {inst['centar']['zatvara_s']}, "
              f"tipovi: {tipovi}, najbolje: {najbolje_objavljeno(ime)}")
