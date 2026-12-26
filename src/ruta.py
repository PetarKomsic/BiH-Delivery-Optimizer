"""Učitavanje instance i simulacija jedne rute iz matrica."""
import csv
import json
import math
from pathlib import Path

PODACI = Path(__file__).resolve().parent.parent / "data"


def haversine_km(a, b):
    """Vazdušna udaljenost u km između dvije tačke (lat, lon)."""
    lat1 = math.radians(a[0])
    lon1 = math.radians(a[1])
    lat2 = math.radians(b[0])
    lon2 = math.radians(b[1])
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def ucitaj_matricu(ime_fajla):
    """Čita CSV matricu i vraća (lista_id, matrica), gdje je matrica[od][do]."""
    with open(PODACI / ime_fajla, encoding="utf-8") as f:
        redovi = list(csv.reader(f))
    lista_id = redovi[0][1:]
    matrica = []
    for red in redovi[1:]:
        matrica.append([float(x) for x in red[1:]])
    return lista_id, matrica


def napravi_indeks(ids):
    """Rječnik: ID lokacije -> redni broj reda i kolone u matricama."""
    indeks = {}
    for i in range(len(ids)):
        indeks[ids[i]] = i
    return indeks


def marketi_po_id(marketi):
    """Rječnik: ID marketa -> svi podaci o tom marketu."""
    rjecnik = {}
    for market in marketi:
        rjecnik[market["id"]] = market
    return rjecnik


def ucitaj_instancu(ime_json):
    """Učitava JSON instancu i dodaje joj matrice i rječnike za traženje po ID-ju."""
    with open(PODACI / ime_json, encoding="utf-8") as f:
        inst = json.load(f)

    lista_id, udaljenosti = ucitaj_matricu("udaljenosti_100_km.csv")
    lista_id_vremena, vremena = ucitaj_matricu("vremena_100_s.csv")
    if lista_id != lista_id_vremena:
        raise ValueError("Matrice udaljenosti i vremena nemaju iste ID-jeve.")

    inst["indeks"] = napravi_indeks(lista_id)
    inst["udaljenosti"] = udaljenosti  # km
    inst["vremena"] = vremena  # sekunde
    inst["market_po_id"] = marketi_po_id(inst["marketi"])
    return inst


def simuliraj_rutu(inst, tip, market_ids):
    """Provozi vozilo kroz markete zadanim redom i vraća vremena, teret, km, trošak i greške.

    Vrijeme vožnje se zaokružuje naviše na cijelu sekundu, kao u podacima. Benchmark instance
    to isključuju u inst["pravila"], jer izvor računa s decimalama.
    """
    vozilo = inst["flota"][tip]
    centar = inst["centar"]
    indeks = inst["indeks"]
    udaljenosti = inst["udaljenosti"]
    vremena = inst["vremena"]
    zaokruzi = True
    if "pravila" in inst:
        zaokruzi = inst["pravila"]["zaokruzi_vrijeme"]

    greske = []
    dostave = []
    vrijeme = centar["otvara_s"]
    teret = 0
    km = 0.0
    trenutna = indeks["DEPOT"]

    for market_id in market_ids:
        market = inst["market_po_id"][market_id]
        sljedeca = indeks[market_id]
        voznja = vremena[trenutna][sljedeca]
        if zaokruzi:
            voznja = math.ceil(voznja)
        vrijeme += voznja
        km += udaljenosti[trenutna][sljedeca]
        dolazak = vrijeme
        pocetak = max(dolazak, market["termin_od_s"])
        if pocetak > market["termin_do_s"]:
            greske.append(f"Market {market_id}: istovar počinje nakon kraja prozora.")
        if tip not in market["dozvoljena_vozila"]:
            greske.append(f"Market {market_id}: vozilo tipa {tip} ne smije do marketa")
        vrijeme = market["istovar_s"] + pocetak
        teret += market["kolicina_kg"]
        trenutna = sljedeca

        dostave.append({"id": market_id, "dolazak_s": dolazak, "pocetak_istovara_s": pocetak})

    voznja = vremena[trenutna][indeks["DEPOT"]]
    if zaokruzi:
        voznja = math.ceil(voznja)
    vrijeme += voznja
    km += udaljenosti[trenutna][indeks["DEPOT"]]
    if vrijeme > centar["zatvara_s"]:
        greske.append("Povratak poslije zatvaranja centra")
    if teret > vozilo["kapacitet_kg"]:
        greske.append("Teret je veći od kapaciteta.")
    trosak = vozilo["fiksni_trosak_bam"] + vozilo["trosak_po_km"] * km

    return {
        "dostave": dostave,
        "povratak_s": vrijeme,
        "teret_kg": teret,
        "udaljenost_km": km,
        "trosak_bam": trosak,
        "greske": greske,
    }


def testiraj(ime_json):
    """Simulira početne rute i ispisuje razlike u odnosu na JSON."""
    inst = ucitaj_instancu(ime_json)
    ukupno = 0
    for ruta in inst["pocetne_rute"]:
        market_ids = []
        for dostava in ruta["dostave"]:
            market_ids.append(dostava["id"])
        rezultat = simuliraj_rutu(inst, ruta["tip"], market_ids)
        ukupno += rezultat["trosak_bam"]

        if rezultat["povratak_s"] != ruta["povratak_s"]:
            print(f"  {ruta['vozilo_id']}: povratak {rezultat['povratak_s']}, a u JSON-u {ruta['povratak_s']}")
        if abs(rezultat["trosak_bam"] - ruta["trosak_bam"]) > 0.01:
            print(f"  {ruta['vozilo_id']}: trošak {rezultat['trosak_bam']:.2f}, a u JSON-u {ruta['trosak_bam']}")
        for greska in rezultat["greske"]:
            print(f"  {ruta['vozilo_id']}: {greska}")

    print(f"{ime_json}: ukupni trošak {ukupno:.2f} BAM")


if __name__ == "__main__":
    testiraj("logistika_30.json")
    testiraj("logistika_100.json")
