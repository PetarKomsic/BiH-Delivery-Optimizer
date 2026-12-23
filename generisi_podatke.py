"""Generiše logistika_30.json i logistika_100.json po pravilima i pravi početno dopustivo rješenje.

Lokacije i matrice se ne mijenjaju. Ulazi:
  - lokacije_100.csv, lokacije_30.csv: marketi obje instance,
  - kandidati_158.csv: svi Konzumi iz OSM-a, za gustinu marketa oko svakog marketa,
  - osm_marketi_100.json: tip prodavnice, tip ulice i naselje iz OSM-a (pravi ga prikupi_osm.py),
  - udaljenosti_100_km.csv, vremena_100_s.csv: cestovne matrice.
Obrazloženje svakog pravila je u PODACI.md. Isti SEED uvijek daje iste podatke.

Pokretanje: python generisi_podatke.py
"""
import csv
import json
import math
import random
from pathlib import Path

from ocjena import ocijeni
from provjere.provjera_matrica import haversine_km
from ruta import simuliraj_rutu, ucitaj_matricu

KORIJEN = Path(__file__).resolve().parent
SEED = 21122026  # datum generisanja, kao što je i stari seed 16112026 bio datum

MIN = 60          # sekundi u minuti; vremena se pišu kao 6 * SAT umjesto 21600
SAT = 60 * MIN
CETVRT = 15 * MIN  # prozori se zaokružuju na četvrt sata, kao ranije
CENTAR = {"id": "DEPOT", "otvara_s": 6 * SAT, "zatvara_s": 18 * SAT}

# Vozač košta poslodavca oko 2.510 KM mjesečno (bruto s doprinosima); 2510 / 21 radni dan ≈ 120 BAM.
VOZAC_PO_DANU = 120
# Fiksni trošak = dnevni trošak vozila (amortizacija, osiguranje: 45 kombi, 90 kamion, kao ranije) + vozač.
# Trošak po km ostaje: gorivo je oko pola (3,40 KM/l × 9,5 l/100 km ≈ 0,32 za kombi,
# × 18 l/100 km ≈ 0,61 za kamion), ostatak su održavanje i gume.
# "broj" se dodaje tek kad je početno rješenje gotovo.
VOZILA = {
    "kombi": {"kapacitet_kg": 1100, "fiksni_trosak_bam": 45 + VOZAC_PO_DANU, "trosak_po_km": 0.65},
    "kamion": {"kapacitet_kg": 4500, "fiksni_trosak_bam": 90 + VOZAC_PO_DANU, "trosak_po_km": 1.2},
}

# OSM tipovi "ulica" koji su pješačka zona: pješačka ulica, zona s prednošću pješaka,
# pješačka staza i trg. Servisni prilaz (service) nije tu: u našim podacima to su
# prolazi kroz parking i prilazi zgradama, do kojih kamion može.
PJESACKE_ZONE = {"pedestrian", "living_street", "footway", "square"}

GUSTINA_RADIJUS_KM = 1.0  # u ovom krugu se broje drugi Konzumi
GUSTINA_CENTAR = 4        # bar 4 druga Konzuma u krugu od 1 km = gusti gradski centar

# Prozor po tipu lokacije: (najraniji početak, najkasniji početak, najkraće, najduže trajanje).
PROZORI = {
    "centar": (6 * SAT, 7 * SAT, 90 * MIN, 120 * MIN),       # počinje najkasnije do 09:00
    "grad": (7 * SAT, 10 * SAT, 90 * MIN, 150 * MIN),
    "van_grada": (9 * SAT, 12 * SAT, 120 * MIN, 180 * MIN),  # kasnije i šire, bez gužve
}

# Dnevna količina robe po formatu prodavnice iz OSM-a (oznaka shop=...), u kg.
KOLICINE = {"convenience": (150, 600), "supermarket": (400, 1500)}
KORAK_KG = 25


def ucitaj_csv(ime_fajla):
    """Vraća redove CSV-a s lokacijama, bez reda za distributivni centar."""
    with open(KORIJEN / ime_fajla, encoding="utf-8") as f:
        return [red for red in csv.DictReader(f) if red["@id"] != "DEPOT"]


def na_cetvrt_gore(s):
    """Zaokružuje vrijeme naviše na četvrt sata (07:03 -> 07:15)."""
    return math.ceil(s / CETVRT) * CETVRT


def na_cetvrt_dolje(s):
    """Zaokružuje vrijeme naniže na četvrt sata (07:13 -> 07:00)."""
    return s // CETVRT * CETVRT


def tip_lokacije(pjesacka_zona, gustina, adresa):
    """Centar (pješačka zona ili gust centar), van grada (osamljen market u selu) ili ostali grad."""
    if pjesacka_zona or gustina >= GUSTINA_CENTAR:
        return "centar"
    # OSM u adresu zaseoka upisuje i općinski grad, pa sama adresa ne kaže da li je market
    # van grada. Zato se traži i da u krugu od 1 km nema nijednog drugog Konzuma.
    if gustina == 0 and ("village" in adresa or "hamlet" in adresa):
        return "van_grada"
    return "grad"


def broj_u_krugu(polozaj, drugi):
    """Koliko tačaka iz liste drugi je najviše GUSTINA_RADIJUS_KM daleko od polozaj."""
    return sum(1 for d in drugi if haversine_km(polozaj, d) <= GUSTINA_RADIJUS_KM)


def podaci_marketa(rng, market_id, ulica, adresa, gustina, format_prodavnice, voznja_od, voznja_do,
                   flota=VOZILA, zadano=None):
    """Podaci jednog marketa po pravilima iz PODACI.md 3.2. Koriste ih generator i aplikacija.

    ulica je Nominatimov odgovor za najbližu ulicu, a voznja_od i voznja_do su sekunde vožnje od centra
    i do centra. U rječniku zadano su vrijednosti koje je korisnik sam upisao u aplikaciji
    (samo_kombi, kolicina_kg, istovar_s, termin_od_s, termin_do_s); one imaju prednost nad pravilom.
    """
    zadano = zadano or {}

    # Pristup: samo kombi ako je market u pješačkoj zoni ili ulica ima OSM zabranu za kamione (hgv=no).
    oznake_ulice = ulica.get("extratags") or {}  # Nominatim šalje null kad oznaka nema
    pjesacka_zona = ulica["type"] in PJESACKE_ZONE
    samo_kombi = zadano.get("samo_kombi", pjesacka_zona or oznake_ulice.get("hgv") == "no")
    dozvoljena = ["kombi"] if samo_kombi else ["kombi", "kamion"]

    # Prozor zavisi od mjesta, ne od pristupa: zabrana za kamione sama ne znači centar grada.
    tip = tip_lokacije(pjesacka_zona, gustina, adresa)

    # Količina: mala prodavnica (convenience) prima manje od supermarketa.
    # Roba mora stati u bar jedno vozilo koje smije do marketa (npr. samo kombi -> najviše 1.100 kg).
    # Nepoznat tip prodavnice (npr. "kiosk" poslije novog preuzimanja) zaustavlja generator
    # s KeyError u KOLICINE, umjesto da tiho postane supermarket.
    donja, gornja = KOLICINE[format_prodavnice]
    nosivosti = [flota[t]["kapacitet_kg"] for t in dozvoljena if flota[t].get("broj") != 0]
    if nosivosti:
        gornja = min(gornja, max(nosivosti))
    donja = min(donja, gornja)
    kolicina = rng.randrange(donja, gornja + 1, KORAK_KG)  # +1 da i gornja granica može ispasti
    kolicina = zadano.get("kolicina_kg", kolicina)
    istovar = (8 + math.ceil(kolicina / 75)) * MIN  # 8 min fiksno + 1 min na započetih 75 kg
    istovar = zadano.get("istovar_s", istovar)

    # Prozor: početak i trajanje iz pravila za tip lokacije, na četvrt sata.
    od_min, od_max, trajanje_min, trajanje_max = PROZORI[tip]
    pocetak = rng.randrange(od_min, od_max + 1, CETVRT)
    trajanje = rng.randrange(trajanje_min, trajanje_max + 1, CETVRT)

    # Dostižnost: prozor ne smije početi prije nego što vozilo iz centra (06:00) uopće stigne,
    # niti završiti tako kasno da se poslije istovara ne stigne nazad do 18:00.
    najraniji = CENTAR["otvara_s"] + math.ceil(voznja_od)
    najkasniji = CENTAR["zatvara_s"] - istovar - math.ceil(voznja_do)
    pocetak = max(pocetak, na_cetvrt_gore(najraniji))
    if "termin_do_s" in zadano:  # upisan je samo kraj, pa se početak pomjera da prozor ostane dug koliko i po pravilu
        pocetak = max(na_cetvrt_gore(najraniji), min(pocetak, zadano["termin_do_s"] - trajanje))
    pocetak = zadano.get("termin_od_s", pocetak)
    kraj = min(max(pocetak, na_cetvrt_gore(najraniji)) + trajanje, na_cetvrt_dolje(najkasniji))
    kraj = zadano.get("termin_do_s", kraj)
    if pocetak > kraj:
        raise ValueError(f"Market {market_id} se ne može poslužiti ni sam: prozor je prazan.")

    return {
        "id": market_id,
        "kolicina_kg": kolicina,
        "istovar_s": istovar,
        "dozvoljena_vozila": dozvoljena,
        "termin_od_s": pocetak,
        "termin_do_s": kraj,
        # Polja ispod algoritmi ne koriste; ostaju da se vidi odakle dolazi svako pravilo.
        "tip_lokacije": tip,
        "format": format_prodavnice,
        "osm_ulica": ulica["type"],
        "gustina_1km": gustina,
    }


def generisi_markete(rng, osm, vremena, indeks):
    """Za svih 100 marketa pravi količinu, istovar, pristup i prozor. Vraća rječnik ID -> market."""
    opisi = {str(o["osm_id"]): o for o in osm["lookup"]}
    kandidati = {k["@id"]: (float(k["@lat"]), float(k["@lon"])) for k in ucitaj_csv("kandidati_158.csv")}
    depot = indeks["DEPOT"]
    marketi = {}
    for red in ucitaj_csv("lokacije_100.csv"):
        market_id = red["@id"]
        opis = opisi[market_id]
        # Gustina: koliko drugih Konzuma (od 158 kandidata) ima u krugu od 1 km.
        drugi = [polozaj for drugi_id, polozaj in kandidati.items() if drugi_id != market_id]
        gustina = broj_u_krugu((float(red["@lat"]), float(red["@lon"])), drugi)
        i = indeks[market_id]
        marketi[market_id] = podaci_marketa(rng, market_id, osm["reverse"][market_id], opis["address"], gustina,
                                            opis["type"], vremena[depot][i], vremena[i][depot])
    return marketi


def konstruisi_pocetno(inst):
    """Pohlepno pravi dopustivo rješenje, rutu po rutu.

    Ruta se puni tako da se uvijek doda market kod kojeg istovar može najranije početi
    (vožnja + čekanje na prozor), ako to ne krši nijedno ograničenje. Dok ima marketa
    do kojih smije samo kombi, nova ruta je kombi i počinje jednim od njih. Ostale rute
    počinju najvećim vozilom (kod nas kamion). Koristi se i za benchmark instance.
    """
    flota = {tip: v for tip, v in inst["flota"].items() if v.get("broj") != 0}  # 0 = firma nema taj tip
    for m in inst["marketi"]:
        if not any(tip in flota for tip in m["dozvoljena_vozila"]):
            raise ValueError(f"Market {m['id']} prima samo {' ili '.join(m['dozvoljena_vozila'])}, a takvog vozila nema u floti.")
    najveci = max(flota, key=lambda t: flota[t]["kapacitet_kg"])
    neposjeceni = [m["id"] for m in inst["marketi"]]
    rute = []
    while neposjeceni:
        samo_kombi = [m for m in neposjeceni if inst["market_po_id"][m]["dozvoljena_vozila"] == ["kombi"]]
        tip = "kombi" if samo_kombi else najveci
        ruta = []
        while True:
            kandidati = samo_kombi if samo_kombi and not ruta else neposjeceni
            najbolji = None  # (početak istovara, ID marketa)
            for market_id in kandidati:
                rezultat = simuliraj_rutu(inst, tip, ruta + [market_id])
                if rezultat["greske"]:
                    continue
                pocetak = rezultat["dostave"][-1]["pocetak_istovara_s"]
                if najbolji is None or pocetak < najbolji[0]:
                    najbolji = (pocetak, market_id)
            if najbolji is None:  # nijedan market više ne staje u ovu rutu
                break
            ruta.append(najbolji[1])
            neposjeceni.remove(najbolji[1])
        if not ruta:
            raise ValueError(f"Nijedan od marketa {neposjeceni} ne može u novu rutu tipa {tip}.")
        rute.append({"tip": tip, "marketi": ruta})

    # Ruta najvećeg vozila prelazi na najmanje u koje roba staje: isti put, manji trošak.
    for ruta in rute:
        teret = sum(inst["market_po_id"][m]["kolicina_kg"] for m in ruta["marketi"])
        if ruta["tip"] == najveci:
            dovoljni = []
            for t in flota:
                smije = all(t in inst["market_po_id"][m]["dozvoljena_vozila"] for m in ruta["marketi"])
                if smije and flota[t]["kapacitet_kg"] >= teret:
                    dovoljni.append(t)
            ruta["tip"] = min(dovoljni, key=lambda t: flota[t]["kapacitet_kg"])
    return rute


def napravi_instancu(ime_fajla, ime_lokacija, marketi, udaljenosti, vremena, indeks):
    """Pravi instancu za markete iz ime_lokacija, njeno početno rješenje i flotu, provjerava je i zapisuje."""
    ids = [red["@id"] for red in ucitaj_csv(ime_lokacija)]
    inst = {
        "centar": CENTAR,
        "flota": {tip: dict(vozilo) for tip, vozilo in VOZILA.items()},
        "marketi": [marketi[m] for m in ids],
        # Polja ispod traži simuliraj_rutu; isto ih dodaje ruta.ucitaj_instancu.
        "indeks": indeks,
        "udaljenosti": udaljenosti,
        "vremena": vremena,
        "market_po_id": {m: marketi[m] for m in ids},
    }
    rute = konstruisi_pocetno(inst)

    # Flota = vozila korištena u početnom rješenju + jedno rezervno po tipu, kao ranije.
    for tip in inst["flota"]:
        inst["flota"][tip]["broj"] = sum(1 for r in rute if r["tip"] == tip) + 1

    greske = ocijeni(inst, rute)["greske"]
    if greske:
        raise RuntimeError(f"{ime_fajla}: početno rješenje nije dopustivo: {greske}")

    pocetne_rute = []
    redni_broj = {tip: 0 for tip in VOZILA}
    for ruta in rute:
        redni_broj[ruta["tip"]] += 1
        rezultat = simuliraj_rutu(inst, ruta["tip"], ruta["marketi"])
        pocetne_rute.append({
            "vozilo_id": f"{ruta['tip']}_{redni_broj[ruta['tip']]:02d}",
            "tip": ruta["tip"],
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
    with open(KORIJEN / ime_fajla, "w", encoding="utf-8") as f:
        json.dump(podaci, f, ensure_ascii=False, indent=2)

    # Kratak sažetak, da se odmah vidi šta je generisano.
    trosak = 0
    for ruta in pocetne_rute:
        trosak += ruta["trosak_bam"]
    broj_po_tipu = {"centar": 0, "grad": 0, "van_grada": 0}
    samo_kombi = 0
    for market in inst["marketi"]:
        broj_po_tipu[market["tip_lokacije"]] += 1
        if market["dozvoljena_vozila"] == ["kombi"]:
            samo_kombi += 1
    print(f"{ime_fajla}: {len(ids)} marketa {broj_po_tipu}, samo kombi {samo_kombi}; "
          f"{len(rute)} ruta (kombi {redni_broj['kombi']}, kamion {redni_broj['kamion']}), "
          f"trošak {trosak:.2f} BAM, flota: kombi {inst['flota']['kombi']['broj']}, "
          f"kamion {inst['flota']['kamion']['broj']}")


def main():
    with open(KORIJEN / "osm_marketi_100.json", encoding="utf-8") as f:
        osm = json.load(f)
    lista_id, udaljenosti = ucitaj_matricu("udaljenosti_100_km.csv")
    _, vremena = ucitaj_matricu("vremena_100_s.csv")
    indeks = {lokacija_id: i for i, lokacija_id in enumerate(lista_id)}

    # Marketi se prave jednom, za svih 100; instanca s 30 je podskup, pa isti market
    # ima iste podatke u obje instance.
    marketi = generisi_markete(random.Random(SEED), osm, vremena, indeks)
    for ime_fajla, ime_lokacija in (("logistika_30.json", "lokacije_30.csv"),
                                    ("logistika_100.json", "lokacije_100.csv")):
        napravi_instancu(ime_fajla, ime_lokacija, marketi, udaljenosti, vremena, indeks)


if __name__ == "__main__":
    main()
