"""Druga, nezavisna provjera rješenja.

Vremena, teret i trošak računa SVOJOM funkcijom provozaj, a ne funkcijom iz ruta.py: ako bi ruta.py imao
grešku, dva računa se ne bi slagala. Funkciju greske_rjesenja koriste i eksperimenti.py i aplikacija,
za svako konačno rješenje.

Pokretanje: python provjere/provjera_podataka.py   (provjerava početna rješenja obje vlastite instance)
Završava s kodom 1 ako provjera padne.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))  # da Python nađe ruta.py

from pocetno import pocetno_iz_json
from ruta import ucitaj_instancu


def provozaj(podaci, mat, tip, market_ids):
    """Provozi jednu rutu i vrati (početci istovara, povratak, teret, trošak)."""
    indeks, udaljenosti, vremena = mat
    marketi = {m["id"]: m for m in podaci["marketi"]}
    vozilo = podaci["flota"][tip]
    # Benchmark instance računaju vrijeme s decimalama, naši podaci naviše na cijelu sekundu.
    zaokruzi = podaci.get("pravila", {}).get("zaokruzi_vrijeme", True)
    sada = podaci["centar"]["otvara_s"]  # sva vozila kreću u 06:00
    mjesto = indeks["DEPOT"]
    pocetci = []
    teret = 0
    km = 0.0
    for market_id in market_ids:
        sljedece = indeks[market_id]
        voznja = vremena[mjesto][sljedece]
        if zaokruzi:
            voznja = math.ceil(voznja)
        sada += voznja
        km += udaljenosti[mjesto][sljedece]
        sada = max(sada, marketi[market_id]["termin_od_s"])  # čeka ako je stigao prije prozora
        pocetci.append(sada)
        sada += marketi[market_id]["istovar_s"]
        teret += marketi[market_id]["kolicina_kg"]
        mjesto = sljedece
    voznja = vremena[mjesto][indeks["DEPOT"]]
    if zaokruzi:
        voznja = math.ceil(voznja)
    sada += voznja
    km += udaljenosti[mjesto][indeks["DEPOT"]]
    trosak = vozilo["fiksni_trosak_bam"] + vozilo["trosak_po_km"] * km
    return pocetci, sada, teret, trosak


def greske_rjesenja(podaci, mat, rute):
    """Provjerava sva ograničenja modela. Vraća (lista grešaka, ukupni trošak)."""
    marketi = {m["id"]: m for m in podaci["marketi"]}
    centar = podaci["centar"]
    greske = []
    ukupno = 0.0
    posjete = {}
    broj_po_tipu = {}
    for r, ruta in enumerate(rute):
        if not ruta["marketi"]:
            continue  # prazna ruta = vozilo se ne koristi
        tip = ruta["tip"]
        broj_po_tipu[tip] = broj_po_tipu.get(tip, 0) + 1
        pocetci, povratak, teret, trosak = provozaj(podaci, mat, tip, ruta["marketi"])
        ukupno += trosak
        if teret > podaci["flota"][tip]["kapacitet_kg"]:
            greske.append(f"ruta {r}: teret {teret} kg veći od kapaciteta")
        if povratak > centar["zatvara_s"]:
            greske.append(f"ruta {r}: povratak poslije zatvaranja centra")
        for market_id, pocetak in zip(ruta["marketi"], pocetci):
            posjete[market_id] = posjete.get(market_id, 0) + 1
            if pocetak > marketi[market_id]["termin_do_s"]:
                greske.append(f"ruta {r}: istovar u {market_id} počinje poslije kraja prozora")
            if tip not in marketi[market_id]["dozvoljena_vozila"]:
                greske.append(f"ruta {r}: tip {tip} ne smije do {market_id}")
    for market_id in marketi:
        if posjete.get(market_id, 0) != 1:
            greske.append(f"market {market_id} posjećen {posjete.get(market_id, 0)} puta")
    for tip, broj in broj_po_tipu.items():
        if broj > podaci["flota"][tip]["broj"]:
            greske.append(f"tip {tip}: {broj} vozila, a ima ih {podaci['flota'][tip]['broj']}")
    return greske, ukupno


def main():
    sve_greske = []
    for ime_fajla in ("logistika_30.json", "logistika_100.json"):
        inst = ucitaj_instancu(ime_fajla)
        mat = (inst["indeks"], inst["udaljenosti"], inst["vremena"])
        greske, trosak = greske_rjesenja(inst, mat, pocetno_iz_json(inst))
        upisano = 0
        for ruta in inst["pocetne_rute"]:
            upisano += ruta["trosak_bam"]
        if abs(trosak - upisano) > 0.05:  # u fajlu je trošak svake rute zaokružen na dvije decimale
            greske.append(f"trošak je {trosak:.2f}, a u fajlu piše {upisano:.2f}")
        sve_greske += greske

        prozori = set()  # skup: isti prozor se broji jednom
        samo_kombi = 0
        for m in inst["marketi"]:
            prozori.add((m["termin_od_s"], m["termin_do_s"]))
            if m["dozvoljena_vozila"] == ["kombi"]:
                samo_kombi += 1
        print(f"{ime_fajla}: {len(inst['marketi'])} marketa, {len(prozori)} različitih prozora, "
              f"samo kombi {samo_kombi}, početno rješenje {trosak:.2f} BAM, grešaka {len(greske)}")

    if sve_greske:
        for g in sve_greske:
            print("  -", g)
        sys.exit(1)


if __name__ == "__main__":
    main()
