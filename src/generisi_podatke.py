"""Generiše logistika_30.json i logistika_100.json po pravilima i pravi početno dopustivo rješenje.

Lokacije i matrice se ne mijenjaju. Ulazi:
  - lokacije_100.csv, lokacije_30.csv: marketi obje instance,
  - kandidati_158.csv: svi Konzumi iz OSM-a, za gustinu marketa oko svakog marketa,
  - marketi_osm.csv: tip prodavnice, vrsta ulice i da li je market u selu (pravi ga prikupi_osm.py),
  - udaljenosti_100_km.csv, vremena_100_s.csv: cestovne matrice.
Obrazloženje svakog pravila je u PODACI.md. Isti SEED uvijek daje iste podatke.

Pokretanje: python src/generisi_podatke.py
"""
import copy
import csv
import json
import math
import random
from pathlib import Path

from ocjena import ocijeni
from pocetno import broj_ruta, konstruisi_pocetno
from ruta import haversine_km, marketi_po_id, napravi_indeks, simuliraj_rutu, ucitaj_matricu

PODACI = Path(__file__).resolve().parent.parent / "data"
SEED = 21122026  # datum generisanja

MIN = 60  # sekundi
SAT = 60 * MIN
CETVRT = 15 * MIN
CENTAR = {"id": "DEPOT", "otvara_s": 6 * SAT, "zatvara_s": 18 * SAT}

# Fiksni trošak = dnevni trošak vozila + vozač. Računica je u PODACI.md 3.2.
VOZAC_PO_DANU = 120
VOZILA = {
    "kombi": {"kapacitet_kg": 1100, "fiksni_trosak_bam": 45 + VOZAC_PO_DANU, "trosak_po_km": 0.65},
    "kamion": {"kapacitet_kg": 4500, "fiksni_trosak_bam": 90 + VOZAC_PO_DANU, "trosak_po_km": 1.2},
}

# OSM vrste ulica koje su pješačka zona. Do njih smije samo kombi.
PJESACKE_ZONE = {"pedestrian", "living_street", "footway", "square"}

GUSTINA_RADIJUS_KM = 1.0
GUSTINA_CENTAR = 4  # bar toliko drugih Konzuma u krugu = centar grada

# Prozor po tipu lokacije: (najraniji početak, najkasniji početak, najkraće, najduže trajanje).
PROZORI = {
    "centar": (6 * SAT, 7 * SAT, 90 * MIN, 120 * MIN),
    "grad": (7 * SAT, 10 * SAT, 90 * MIN, 150 * MIN),
    "van_grada": (9 * SAT, 12 * SAT, 120 * MIN, 180 * MIN),
}

# Dnevna količina robe u kg po formatu prodavnice (najmanje, najviše).
KOLICINE = {"convenience": (150, 600), "supermarket": (400, 1500)}
KORAK_KG = 25


def ucitaj_csv(ime_fajla):
    """Vraća redove CSV-a s lokacijama, bez reda za distributivni centar."""
    with open(PODACI / ime_fajla, encoding="utf-8") as f:
        redovi = []
        for red in csv.DictReader(f):
            if red["@id"] != "DEPOT":
                redovi.append(red)
    return redovi


def na_cetvrt_gore(s):
    """Zaokružuje vrijeme naviše na četvrt sata (07:03 -> 07:15)."""
    return math.ceil(s / CETVRT) * CETVRT


def na_cetvrt_dolje(s):
    """Zaokružuje vrijeme naniže na četvrt sata (07:13 -> 07:00)."""
    return s // CETVRT * CETVRT


def tip_lokacije(pjesacka_zona, gustina, selo):
    """Centar (pješačka zona ili gust centar), van grada (osamljen market u selu) ili ostali grad."""
    if pjesacka_zona or gustina >= GUSTINA_CENTAR:
        return "centar"
    # OSM uz zaselak upisuje i općinski grad, pa se traži i da u blizini nema drugog Konzuma.
    if gustina == 0 and selo:
        return "van_grada"
    return "grad"


def broj_u_krugu(polozaj, drugi):
    """Koliko tačaka iz liste drugi je najviše GUSTINA_RADIJUS_KM daleko od polozaj."""
    broj = 0
    for tacka in drugi:
        if haversine_km(polozaj, tacka) <= GUSTINA_RADIJUS_KM:
            broj += 1
    return broj


def podaci_marketa(rng, opis, gustina, voznja_od, voznja_do, flota=VOZILA, zadano=None):
    """Podaci jednog marketa po pravilima iz PODACI.md 3.2. Koriste ih generator i aplikacija.

    opis je red iz marketi_osm.csv, a voznja_od i voznja_do su sekunde vožnje od centra i do centra.
    U rječniku zadano su vrijednosti koje je korisnik sam upisao u aplikaciji (samo_kombi, kolicina_kg,
    istovar_s, termin_od_s, termin_do_s); one imaju prednost nad pravilom.
    """
    if zadano is None:
        zadano = {}

    # Pristup: samo kombi u pješačkoj zoni i u ulici sa zabranom za kamione.
    pjesacka_zona = opis["vrsta_ulice"] in PJESACKE_ZONE
    samo_kombi = zadano.get("samo_kombi", pjesacka_zona or opis["zabrana_kamiona"] == "da")
    if samo_kombi:
        dozvoljena = ["kombi"]
    else:
        dozvoljena = ["kombi", "kamion"]
    tip = tip_lokacije(pjesacka_zona, gustina, opis["selo"] == "da")

    # Količina: slučajna po formatu prodavnice, ali mora stati u vozilo koje smije do marketa.
    donja, gornja = KOLICINE[opis["format"]]
    najveca_nosivost = 0
    for t in dozvoljena:
        if flota[t].get("broj") != 0:  # 0 = firma nema taj tip
            najveca_nosivost = max(najveca_nosivost, flota[t]["kapacitet_kg"])
    if najveca_nosivost > 0:
        gornja = min(gornja, najveca_nosivost)
    donja = min(donja, gornja)
    kolicina = rng.randrange(donja, gornja + 1, KORAK_KG)  # + 1: i gornja granica može ispasti
    kolicina = zadano.get("kolicina_kg", kolicina)
    istovar = (8 + math.ceil(kolicina / 75)) * MIN  # 8 min fiksno + 1 min na započetih 75 kg
    istovar = zadano.get("istovar_s", istovar)

    # Prozor: slučajan početak i trajanje po tipu lokacije.
    od_min, od_max, trajanje_min, trajanje_max = PROZORI[tip]
    pocetak = rng.randrange(od_min, od_max + 1, CETVRT)
    trajanje = rng.randrange(trajanje_min, trajanje_max + 1, CETVRT)

    # Vozilo kreće u 06:00 i vraća se do 18:00, pa istovar mora početi između najraniji i najkasniji.
    najraniji = na_cetvrt_gore(CENTAR["otvara_s"] + math.ceil(voznja_od))
    najkasniji = na_cetvrt_dolje(CENTAR["zatvara_s"] - istovar - math.ceil(voznja_do))
    if "termin_do_s" in zadano:  # korisnik je upisao kraj, pa se početak računa od njega
        pocetak = min(zadano["termin_do_s"], najkasniji) - trajanje  # poslije najkasniji prozor ne vrijedi
    elif pocetak + trajanje_min > najkasniji:  # do kraja ne bi ostao ni najkraći prozor, pa počinje ranije
        pocetak = najkasniji - trajanje
        if pocetak < od_min < najkasniji:  # ranije od pravila samo ako drugačije ne može
            pocetak = od_min
    if pocetak < najraniji:
        pocetak = najraniji
    if "termin_od_s" in zadano:
        pocetak = zadano["termin_od_s"]

    kraj = max(pocetak, najraniji) + trajanje
    if kraj > najkasniji:
        kraj = najkasniji
    if "termin_do_s" in zadano:
        kraj = zadano["termin_do_s"]
    if pocetak > kraj:
        raise ValueError(f"Market {opis['@id']} se ne može poslužiti ni sam: prozor je prazan.")

    return {
        "id": opis["@id"],
        "kolicina_kg": kolicina,
        "istovar_s": istovar,
        "dozvoljena_vozila": dozvoljena,
        "termin_od_s": pocetak,
        "termin_do_s": kraj,
        # Polja ispod algoritmi ne koriste, samo pokazuju odakle dolazi pravilo.
        "tip_lokacije": tip,
        "format": opis["format"],
        "osm_ulica": opis["vrsta_ulice"],
        "gustina_1km": gustina,
    }


def generisi_markete(rng, vremena, indeks):
    """Za svih 100 marketa pravi količinu, istovar, pristup i prozor. Vraća rječnik ID -> market."""
    opisi = {}
    for red in ucitaj_csv("marketi_osm.csv"):
        opisi[red["@id"]] = red
    kandidati = ucitaj_csv("kandidati_158.csv")
    depot = indeks["DEPOT"]
    marketi = {}
    for red in ucitaj_csv("lokacije_100.csv"):
        market_id = red["@id"]
        polozaj = (float(red["@lat"]), float(red["@lon"]))
        drugi = []  # položaji svih ostalih Konzuma
        for kandidat in kandidati:
            if kandidat["@id"] != market_id:
                drugi.append((float(kandidat["@lat"]), float(kandidat["@lon"])))
        gustina = broj_u_krugu(polozaj, drugi)
        i = indeks[market_id]
        marketi[market_id] = podaci_marketa(rng, opisi[market_id], gustina, vremena[depot][i], vremena[i][depot])
    return marketi


def napravi_instancu(ime_fajla, ime_lokacija, marketi, udaljenosti, vremena, indeks):
    """Pravi instancu za markete iz ime_lokacija, njeno početno rješenje i flotu, provjerava je i zapisuje."""
    izabrani = []
    for red in ucitaj_csv(ime_lokacija):
        izabrani.append(marketi[red["@id"]])
    inst = {
        "centar": CENTAR,
        "flota": copy.deepcopy(VOZILA),
        "marketi": izabrani,
        # Polja ispod traži simuliraj_rutu.
        "indeks": indeks,
        "udaljenosti": udaljenosti,
        "vremena": vremena,
        "market_po_id": marketi_po_id(izabrani),
    }
    rute = konstruisi_pocetno(inst)

    # Flota = vozila iz početnog rješenja + jedno rezervno po tipu.
    for tip in inst["flota"]:
        inst["flota"][tip]["broj"] = broj_ruta(rute, tip) + 1

    greske = ocijeni(inst, rute)["greske"]
    if greske:
        raise RuntimeError(f"{ime_fajla}: početno rješenje nije dopustivo: {greske}")

    pocetne_rute = []
    redni_broj = {"kombi": 0, "kamion": 0}
    for ruta in rute:
        tip = ruta["tip"]
        redni_broj[tip] += 1
        rezultat = simuliraj_rutu(inst, tip, ruta["marketi"])
        pocetne_rute.append({
            "vozilo_id": f"{tip}_{redni_broj[tip]:02d}",  # npr. kombi_01
            "tip": tip,
            "polazak_s": CENTAR["otvara_s"],
            "povratak_s": rezultat["povratak_s"],
            "teret_kg": rezultat["teret_kg"],
            "udaljenost_km": round(rezultat["udaljenost_km"], 2),
            "trosak_bam": round(rezultat["trosak_bam"], 2),
            "dostave": rezultat["dostave"],
        })

    podaci = {
        "seed": SEED,
        "generator": "generisi_podatke.py",
        "jedinice": {"vrijeme": "sekunde od ponoci", "roba": "kg", "valuta": "BAM"},
        "centar": CENTAR,
        "flota": inst["flota"],
        "marketi": inst["marketi"],
        "pocetne_rute": pocetne_rute,
    }
    with open(PODACI / ime_fajla, "w", encoding="utf-8") as f:
        json.dump(podaci, f, ensure_ascii=False, indent=2)

    # Kratak sažetak za ispis.
    trosak = 0
    for ruta in pocetne_rute:
        trosak += ruta["trosak_bam"]
    broj_po_tipu = {"centar": 0, "grad": 0, "van_grada": 0}
    samo_kombi = 0
    for market in inst["marketi"]:
        broj_po_tipu[market["tip_lokacije"]] += 1
        if market["dozvoljena_vozila"] == ["kombi"]:
            samo_kombi += 1
    print(f"{ime_fajla}: {len(izabrani)} marketa {broj_po_tipu}, samo kombi {samo_kombi}; "
          f"{len(rute)} ruta (kombi {redni_broj['kombi']}, kamion {redni_broj['kamion']}), "
          f"trošak {trosak:.2f} BAM, flota: kombi {inst['flota']['kombi']['broj']}, "
          f"kamion {inst['flota']['kamion']['broj']}")


def main():
    lista_id, udaljenosti = ucitaj_matricu("udaljenosti_100_km.csv")
    _, vremena = ucitaj_matricu("vremena_100_s.csv")
    indeks = napravi_indeks(lista_id)

    # Marketi se prave jednom, za svih 100, pa isti market ima iste podatke u obje instance.
    marketi = generisi_markete(random.Random(SEED), vremena, indeks)
    napravi_instancu("logistika_30.json", "lokacije_30.csv", marketi, udaljenosti, vremena, indeks)
    napravi_instancu("logistika_100.json", "lokacije_100.csv", marketi, udaljenosti, vremena, indeks)


if __name__ == "__main__":
    main()
