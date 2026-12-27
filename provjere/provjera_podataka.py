"""Nezavisna provjera logističkih podataka (logistika_30.json, logistika_100.json).

Provjerava zahtjeve iz zadatka (tačka 3.3), pravila generatora i početna rješenja.
Vremena i troškove ruta računa SVOJOM funkcijom provozaj, a ne funkcijom iz ruta.py:
ako bi ruta.py imao grešku, dva nezavisna računa se ne bi slagala i provjera bi pala.

Pokretanje iz bilo kojeg foldera:  python provjere/provjera_podataka.py
Završava s kodom 1 ako ijedna provjera padne.
"""
import csv
import json
import math
import shutil
import sys
import tempfile
from pathlib import Path

KORIJEN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KORIJEN / "src"))  # da Python nađe generisi_podatke.py

import generisi_podatke
from generisi_podatke import (
    CENTAR, CETVRT, GUSTINA_CENTAR, GUSTINA_RADIJUS_KM, KOLICINE, PJESACKE_ZONE, PROZORI, VOZILA, ucitaj_csv)
from prikupi_osm import red_tabele
from ruta import haversine_km


def ucitaj_matricu(ime_fajla):
    """CSV matrica -> (lista ID-jeva, matrica[od][do]). Namjerno ne koristi ruta.py."""
    with open(KORIJEN / "data" / ime_fajla, encoding="utf-8") as f:
        redovi = list(csv.reader(f))
    ids = redovi[0][1:]
    matrica = []
    for red in redovi[1:]:
        matrica.append([float(x) for x in red[1:]])
    return ids, matrica


def provozaj(podaci, mat, tip, market_ids):
    """Provozi jednu rutu i vrati (dolasci, početci istovara, povratak, teret, km, trošak)."""
    indeks, udaljenosti, vremena = mat
    marketi = {m["id"]: m for m in podaci["marketi"]}
    vozilo = podaci["flota"][tip]
    # Benchmark instance računaju vrijeme s decimalama, naši podaci naviše na cijelu sekundu.
    zaokruzi = podaci.get("pravila", {}).get("zaokruzi_vrijeme", True)
    sada = podaci["centar"]["otvara_s"]  # sva vozila kreću u 06:00
    mjesto = indeks["DEPOT"]
    dolasci = []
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
        dolasci.append(sada)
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
    return dolasci, pocetci, sada, teret, km, trosak


def greske_rjesenja(podaci, mat, rute):
    """Sva ograničenja modela za rješenje (lista {"tip", "marketi"}), računato nezavisno.
    Vraća (lista grešaka, ukupni trošak)."""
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
        _, pocetci, povratak, teret, _, trosak = provozaj(podaci, mat, tip, ruta["marketi"])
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


def ocekivana_polja(opis):
    """Gustina i tip lokacije jednog marketa, izračunati ponovo po pravilima iz PODACI.md 3.2."""
    polozaji = {}  # svi Konzumi, pa i ovaj market
    for red in ucitaj_csv("kandidati_158.csv"):
        polozaji[red["@id"]] = (float(red["@lat"]), float(red["@lon"]))
    gustina = -1  # jer petlja izbroji i sam taj market
    for polozaj in polozaji.values():
        if haversine_km(polozaji[opis["@id"]], polozaj) <= GUSTINA_RADIJUS_KM:
            gustina += 1

    tip = "grad"
    if gustina == 0 and opis["selo"] == "da":
        tip = "van_grada"
    if gustina >= GUSTINA_CENTAR or opis["vrsta_ulice"] in PJESACKE_ZONE:
        tip = "centar"
    return {"tip_lokacije": tip, "gustina_1km": gustina, "format": opis["format"], "osm_ulica": opis["vrsta_ulice"]}


def greske_prozora(m, centar, voznja_od, voznja_do):
    """Početak i trajanje prozora moraju biti u granicama za tip lokacije. Izuzeci su zbog dostižnosti:
    prozor počinje kasnije ako se do marketa ne stiže ranije, a kraći je samo ako počinje najranije što smije,
    a završava kad se vozilo mora vratiti do 18:00."""
    od_min, od_max, trajanje_min, trajanje_max = PROZORI[m["tip_lokacije"]]
    najraniji = math.ceil((centar["otvara_s"] + voznja_od) / CETVRT) * CETVRT
    najkasniji = (centar["zatvara_s"] - m["istovar_s"] - math.ceil(voznja_do)) // CETVRT * CETVRT
    trajanje = m["termin_do_s"] - m["termin_od_s"]
    greske = []
    if not max(od_min, najraniji) <= m["termin_od_s"] <= max(od_max, najraniji):
        greske.append(f"{m['id']}: početak prozora ne prati pravilo za {m['tip_lokacije']}")
    if m["termin_do_s"] > najkasniji:
        greske.append(f"{m['id']}: prozor završava kasnije nego što dopušta povratak do 18:00")
    mora_biti_kraci = m["termin_od_s"] == max(od_min, najraniji) and m["termin_do_s"] == najkasniji
    if trajanje > trajanje_max or (trajanje < trajanje_min and not mora_biti_kraci):
        greske.append(f"{m['id']}: trajanje prozora ne prati pravilo za {m['tip_lokacije']}")
    return greske


def provjeri_instancu(ime_fajla, broj_marketa, mat, osm, tabela):
    """Vraća listu grešaka za jednu instancu."""
    with open(KORIJEN / "data" / ime_fajla, encoding="utf-8") as f:
        podaci = json.load(f)
    indeks, _, vremena = mat
    centar = podaci["centar"]
    depot = indeks["DEPOT"]
    greske = []
    if centar != CENTAR:
        greske.append(f"centar je {centar}, a treba biti {CENTAR}")

    # Tačan broj marketa i nijedan dvaput. Sve ostale provjere idu po listi iz istog fajla,
    # pa bez ovoga market koji nedostaje (ili se ponavlja) ne bi bio primijećen.
    ids = set()
    for m in podaci["marketi"]:
        if m["id"] in ids:
            greske.append(f"market {m['id']} se ponavlja")
        ids.add(m["id"])
    if len(podaci["marketi"]) != broj_marketa:
        greske.append(f"{len(podaci['marketi'])} marketa umjesto {broj_marketa}")

    # Zahtjevi iz zadatka (3.3)
    prozori = set()
    samo_kombi = 0
    for m in podaci["marketi"]:
        prozori.add((m["termin_od_s"], m["termin_do_s"]))
        if m["dozvoljena_vozila"] == ["kombi"]:
            samo_kombi += 1
    if len(prozori) < 2:
        greske.append("vremenski prozori se ne razlikuju između marketa")
    if samo_kombi == 0 or samo_kombi == len(podaci["marketi"]):
        greske.append("ograničenje pristupa nema samo dio marketa")

    for m in podaci["marketi"]:
        mid = m["id"]
        # Roba staje u bar jedno vozilo koje smije doći do marketa.
        staje = False
        for tip in m["dozvoljena_vozila"]:
            if m["kolicina_kg"] <= podaci["flota"][tip]["kapacitet_kg"]:
                staje = True
        if not staje:
            greske.append(f"{mid}: roba ne staje ni u jedno dozvoljeno vozilo")
        # Market se može poslužiti sam: centar -> market -> centar.
        pocetak = max(centar["otvara_s"] + math.ceil(vremena[depot][indeks[mid]]), m["termin_od_s"])
        povratak = pocetak + m["istovar_s"] + math.ceil(vremena[indeks[mid]][depot])
        if pocetak > m["termin_do_s"] or povratak > centar["zatvara_s"]:
            greske.append(f"{mid}: ne može se poslužiti ni sam")

        # Pravila generatora (PODACI.md 3.2)
        donja, gornja = KOLICINE[m["format"]]
        if m["dozvoljena_vozila"] == ["kombi"]:
            gornja = min(gornja, VOZILA["kombi"]["kapacitet_kg"])
        if not donja <= m["kolicina_kg"] <= gornja or m["kolicina_kg"] % 25 != 0:
            greske.append(f"{mid}: količina {m['kolicina_kg']} van pravila za {m['format']}")
        if m["istovar_s"] != (8 + math.ceil(m["kolicina_kg"] / 75)) * 60:
            greske.append(f"{mid}: istovar ne prati pravilo 8 min + 1 min / 75 kg")
        if m["termin_od_s"] % CETVRT != 0 or m["termin_do_s"] % CETVRT != 0:
            greske.append(f"{mid}: prozor nije na četvrt sata")
        for polje, vrijednost in ocekivana_polja(tabela[mid]).items():
            if m[polje] != vrijednost:
                greske.append(f"{mid}: {polje} je {m[polje]}, a po pravilu je {vrijednost}")
        greske += greske_prozora(m, centar, vremena[depot][indeks[mid]], vremena[indeks[mid]][depot])
        ulica = osm["reverse"][mid]
        oznake = ulica.get("extratags")  # None ako ulica nema dodatnih oznaka
        treba_kombi = ulica["type"] in PJESACKE_ZONE
        if oznake and oznake.get("hgv") == "no":
            treba_kombi = True
        if treba_kombi != (m["dozvoljena_vozila"] == ["kombi"]):
            greske.append(f"{mid}: pristup se ne slaže s OSM ulicom ({ulica['type']})")

    # Početno rješenje: vremena i trošak upisani u JSON moraju se slagati s nezavisnim računom.
    rute = []
    ukupno_upisano = 0.0
    for ruta in podaci["pocetne_rute"]:
        ids = [d["id"] for d in ruta["dostave"]]
        rute.append({"tip": ruta["tip"], "marketi": ids})
        dolasci, pocetci, povratak, teret, _, trosak = provozaj(podaci, mat, ruta["tip"], ids)
        if dolasci != [d["dolazak_s"] for d in ruta["dostave"]]:
            greske.append(f"{ruta['vozilo_id']}: upisani dolasci se ne slažu s proračunom")
        if pocetci != [d["pocetak_istovara_s"] for d in ruta["dostave"]]:
            greske.append(f"{ruta['vozilo_id']}: upisani početci istovara se ne slažu")
        if povratak != ruta["povratak_s"] or teret != ruta["teret_kg"]:
            greske.append(f"{ruta['vozilo_id']}: povratak ili teret se ne slaže")
        if abs(trosak - ruta["trosak_bam"]) > 0.01:
            greske.append(f"{ruta['vozilo_id']}: trošak {trosak:.2f}, a upisano {ruta['trosak_bam']}")
        ukupno_upisano += ruta["trosak_bam"]
    greske_rute, ukupno = greske_rjesenja(podaci, mat, rute)
    greske.extend(greske_rute)

    # Flota = vozila iz početnog rješenja + jedno rezervno po tipu.
    for tip, vozilo in podaci["flota"].items():
        koristeno = 0
        for ruta in rute:
            if ruta["tip"] == tip:
                koristeno += 1
        if vozilo["broj"] != koristeno + 1:
            greske.append(f"flota {tip}: {vozilo['broj']} vozila, a početno rješenje koristi {koristeno}")
        for polje, vrijednost in VOZILA[tip].items():
            if vozilo[polje] != vrijednost:
                greske.append(f"flota {tip}: {polje} je {vozilo[polje]}, a po pravilu je {vrijednost}")

    print(f"{ime_fajla}: {len(podaci['marketi'])} marketa, {len(prozori)} različitih prozora, "
          f"samo kombi {samo_kombi}, početno rješenje {ukupno:.2f} BAM (upisano {ukupno_upisano:.2f})")
    return greske


def provjeri_generator():
    """Generator pokrenut u privremenom folderu mora napraviti iste fajlove kao sačuvani."""
    greske = []
    podaci = KORIJEN / "data"
    with tempfile.TemporaryDirectory() as folder:
        for ime in ("lokacije_100.csv", "lokacije_30.csv", "kandidati_158.csv", "marketi_osm.csv"):
            shutil.copy(podaci / ime, folder)
        generisi_podatke.PODACI = Path(folder)
        generisi_podatke.main()
        generisi_podatke.PODACI = podaci
        for ime in ("logistika_30.json", "logistika_100.json"):
            if (Path(folder) / ime).read_text(encoding="utf-8") != (podaci / ime).read_text(encoding="utf-8"):
                greske.append(f"{ime}: generator daje drugačiji fajl od sačuvanog")
    return greske


def main():
    ids, udaljenosti = ucitaj_matricu("udaljenosti_100_km.csv")
    _, vremena = ucitaj_matricu("vremena_100_s.csv")
    indeks = {lokacija_id: i for i, lokacija_id in enumerate(ids)}
    mat = (indeks, udaljenosti, vremena)
    with open(KORIJEN / "data" / "osm_marketi_100.json", encoding="utf-8") as f:
        osm = json.load(f)

    greske = provjeri_generator()
    # Tabela koju čita generator mora se slagati sa sačuvanim OSM odgovorom.
    tabela = {red["@id"]: red for red in ucitaj_csv("marketi_osm.csv")}
    for opis in osm["lookup"]:
        market_id = str(opis["osm_id"])
        if tabela.get(market_id) != red_tabele(market_id, opis["type"], opis["address"], osm["reverse"][market_id]):
            greske.append(f"marketi_osm.csv: red za {market_id} se ne slaže s osm_marketi_100.json")
    for ime_fajla, broj_marketa in (("logistika_30.json", 30), ("logistika_100.json", 100)):
        for g in provjeri_instancu(ime_fajla, broj_marketa, mat, osm, tabela):
            greske.append(f"{ime_fajla}: {g}")

    # Isti market mora imati iste podatke u obje instance.
    with open(KORIJEN / "data" / "logistika_30.json", encoding="utf-8") as f:
        mali = json.load(f)["marketi"]
    with open(KORIJEN / "data" / "logistika_100.json", encoding="utf-8") as f:
        veliki = {m["id"]: m for m in json.load(f)["marketi"]}
    for m in mali:
        if m != veliki[m["id"]]:
            greske.append(f"market {m['id']} nema iste podatke u instancama 30 i 100")

    if greske:
        print(f"PALO: {len(greske)} grešaka")
        for g in greske:
            print("  -", g)
        sys.exit(1)
    print("Sve provjere podataka prošle.")


if __name__ == "__main__":
    main()
