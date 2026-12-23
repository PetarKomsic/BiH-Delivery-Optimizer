"""Nova instanca iz aplikacije: udaljenosti, vremena i podaci na isti način kao za vlastite instance.

  - udaljenosti i vremena: openrouteservice Matrix API, profil driving-car (kao udaljenosti_100_km.csv),
  - najbliža ulica i naselje: Nominatim (kao osm_marketi_100.json),
  - sve što korisnik nije upisao: ista pravila kao u generisi_podatke.py.

ORS traži besplatan ključ (https://account.heigit.org). Ključ se upiše u fajl ors_kljuc.txt
u korijenu repozitorija. Fajl je u .gitignore, pa ključ ne ide na GitHub.
Napravljena instanca se čuva u data/nove_instance/, s matricama, pa se kasnije otvara i bez interneta.
"""
import json
import random
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

from generisi_podatke import (CENTAR, VOZILA, broj_u_krugu, konstruisi_pocetno, podaci_marketa, ucitaj_csv)
from prikupi_osm import pitaj

KORIJEN = Path(__file__).resolve().parent.parent
FOLDER = KORIJEN / "data" / "nove_instance"
KLJUC = KORIJEN / "ors_kljuc.txt"
# Isti servis i profil s kojim su 16.11.2026 napravljene matrice za vlastite instance.
ORS = "https://api.heigit.org/openrouteservice/v2/matrix/driving-car"
BLOK = 50  # ORS dozvoljava najviše 3.500 parova po zahtjevu, a 50 × 50 = 2.500
NAJVISE_MARKETA = 100

UDIO_SUPERMARKETA = 0.79  # u OSM podacima je 79 od 100 marketa supermarket, a 21 convenience

# Dozvoljene granice za ono što korisnik upiše: polje -> (najmanje, najviše).
GRANICE_MARKETA = {"kolicina_kg": (1, 40000), "istovar_s": (60, 4 * 3600),
                   "termin_od_s": (0, 24 * 3600), "termin_do_s": (0, 24 * 3600)}
CIJELI = ("broj", "kapacitet_kg")
GRANICE_VOZILA = {"broj": (0, 200), "kapacitet_kg": (1, 40000),
                  "fiksni_trosak_bam": (0, 10000), "trosak_po_km": (0, 100)}


# ---------- provjera onoga što je korisnik poslao ----------

def _brojevi(ulaz, granice, naziv):
    """Uzima samo poznata polja koja su upisana i provjerava da su u granicama."""
    izlaz = {}
    for polje, (najmanje, najvise) in granice.items():
        vrijednost = ulaz.get(polje)
        if vrijednost is None:
            continue  # nije upisano, popunjava se po pravilu
        if type(vrijednost) not in (int, float) or not najmanje <= vrijednost <= najvise:
            raise ValueError(f"{naziv}: {polje} mora biti broj od {najmanje} do {najvise}.")
        if polje in CIJELI:
            if vrijednost != int(vrijednost):
                raise ValueError(f"{naziv}: {polje} mora biti cijeli broj.")
            vrijednost = int(vrijednost)
        izlaz[polje] = vrijednost
    return izlaz


def _tacka(ll, naziv):
    """Provjerava par [širina, dužina]. BiH je otprilike između 42,5° i 45,3° N i 15,7° i 19,7° E."""
    ispravno = isinstance(ll, list) and len(ll) == 2 and all(type(x) in (int, float) for x in ll)
    if not ispravno or not (42.4 <= ll[0] <= 45.4 and 15.6 <= ll[1] <= 19.8):
        raise ValueError(f"{naziv} nije u BiH.")
    return [round(ll[0], 6), round(ll[1], 6)]


def procitaj_zahtjev(zahtjev):
    """Provjerava zahtjev iz aplikacije. Vraća (centar, tačke marketa, upisani podaci marketa, upisana flota)."""
    marketi = zahtjev.get("marketi") or []
    if not 1 <= len(marketi) <= NAJVISE_MARKETA:
        raise ValueError(f"Broj marketa mora biti od 1 do {NAJVISE_MARKETA}.")
    centar = _tacka(zahtjev.get("centar"), "Centar")
    tacke = []
    zadano = []
    for i, m in enumerate(marketi, start=1):
        tacke.append(_tacka(m.get("ll"), f"Market {i}"))
        podaci = _brojevi(m, GRANICE_MARKETA, f"Market {i}")
        if type(m.get("samo_kombi")) is bool:
            podaci["samo_kombi"] = m["samo_kombi"]
        zadano.append(podaci)
    flota = {}
    for tip in VOZILA:
        flota[tip] = _brojevi((zahtjev.get("flota") or {}).get(tip) or {}, GRANICE_VOZILA, tip)
    return centar, tacke, zadano, flota


# ---------- openrouteservice ----------

def ucitaj_kljuc():
    if not KLJUC.exists() or not KLJUC.read_text(encoding="utf-8").strip():
        raise ValueError("Nema openrouteservice ključa. Upiši ga u fajl ors_kljuc.txt u folderu projekta.")
    return KLJUC.read_text(encoding="utf-8").strip()


def ors_zahtjev(tijelo, kljuc):
    zahtjev = urllib.request.Request(ORS, data=json.dumps(tijelo).encode(),
                                     headers={"Authorization": kljuc, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(zahtjev, timeout=60) as odgovor:
            return json.load(odgovor)
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            raise ValueError("openrouteservice ne prihvata ključ iz ors_kljuc.txt.") from e
        if e.code == 429:
            raise ValueError("Potrošen je broj besplatnih openrouteservice zahtjeva. Probaj kasnije.") from e
        opis = e.read().decode("utf-8", "replace")[:300]
        raise ValueError(f"openrouteservice je vratio grešku {e.code}: {opis}") from e


def cestovne_matrice(tacke, kljuc):
    """Matrice km i sekundi između svih tačaka, blok po blok."""
    n = len(tacke)
    lokacije = [[lon, lat] for lat, lon in tacke]  # ORS traži obrnut redoslijed: dužina pa širina
    udaljenosti = [[None] * n for _ in range(n)]
    vremena = [[None] * n for _ in range(n)]
    for i in range(0, n, BLOK):
        for j in range(0, n, BLOK):
            polazista = list(range(i, min(i + BLOK, n)))
            odredista = list(range(j, min(j + BLOK, n)))
            # Šalju se samo tačke ovog bloka, a sources i destinations su njihovi redni brojevi u zahtjevu.
            odgovor = ors_zahtjev({
                "locations": [lokacije[k] for k in polazista + odredista],
                "sources": list(range(len(polazista))),
                "destinations": list(range(len(polazista), len(polazista) + len(odredista))),
                "metrics": ["distance", "duration"],
                "units": "km",
            }, kljuc)
            for a, red_km, red_s in zip(polazista, odgovor["distances"], odgovor["durations"]):
                udaljenosti[a][j:j + BLOK] = red_km
                vremena[a][j:j + BLOK] = red_s
    for k in range(n):
        udaljenosti[k][k] = vremena[k][k] = 0.0

    # ORS vraća null za tačku koju ne može spojiti na put. Takav market ima null do svih ostalih.
    if n > 2 and all(v is None for v in vremena[0][1:]):
        raise ValueError("Od centra nema puta ni do jednog marketa. Pomjeri centar bliže cesti.")
    for k in range(1, n):
        if vremena[0][k] is None or vremena[k][0] is None:
            raise ValueError(f"Do marketa {k} nema puta od centra. Pomjeri ga bliže cesti.")
    for red in udaljenosti + vremena:
        if None in red:
            raise ValueError("openrouteservice nije našao put između neka dva marketa.")
    return udaljenosti, vremena


# ---------- pravljenje i čuvanje instance ----------

CIRILICA = str.maketrans({
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ђ": "đ", "е": "e", "ж": "ž", "з": "z", "и": "i", "ј": "j",
    "к": "k", "л": "l", "љ": "lj", "м": "m", "н": "n", "њ": "nj", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t",
    "ћ": "ć", "у": "u", "ф": "f", "х": "h", "ц": "c", "ч": "č", "џ": "dž", "ш": "š",
    "А": "A", "Б": "B", "В": "V", "Г": "G", "Д": "D", "Ђ": "Đ", "Е": "E", "Ж": "Ž", "З": "Z", "И": "I", "Ј": "J",
    "К": "K", "Л": "L", "Љ": "Lj", "М": "M", "Н": "N", "Њ": "Nj", "О": "O", "П": "P", "Р": "R", "С": "S", "Т": "T",
    "Ћ": "Ć", "У": "U", "Ф": "F", "Х": "H", "Ц": "C", "Ч": "Č", "Џ": "Dž", "Ш": "Š"})


def uredi(naziv):
    """OSM nazivi su nekad na ćirilici, u dva pisma ("Лопаре / Lopare") ili s riječju "MZ" ispred."""
    naziv = naziv.split(" / ")[-1].translate(CIRILICA)
    for ispred in ("MZ ", "Mjesna zajednica ", "Općina ", "Opština ", "Grad "):
        naziv = naziv.removeprefix(ispred)
    return naziv


def naziv_mjesta(adresa):
    """(mjesto, ulica) iz Nominatimove adrese."""
    for vrsta in ("city", "town", "village", "hamlet", "municipality"):
        if vrsta in adresa:
            return uredi(adresa[vrsta]), uredi(adresa.get("road", ""))
    return "Bez naziva", uredi(adresa.get("road", ""))


def najbliza_ulica(i, tacka):
    ulica = pitaj("reverse", {"lat": tacka[0], "lon": tacka[1], "zoom": 17, "format": "jsonv2", "extratags": 1})
    if "error" in ulica:
        raise ValueError(f"OpenStreetMap nema ulicu blizu marketa {i}. Pomjeri ga bliže cesti.")
    return ulica


def napravi(zahtjev, javi, seed=None):
    """Pravi i čuva novu instancu, vraća njeno ime. javi(tekst) prikazuje dokle se stiglo."""
    centar, tacke, zadano, upisana_flota = procitaj_zahtjev(zahtjev)
    kljuc = ucitaj_kljuc()
    seed = seed or random.randrange(1, 10**6)
    rng = random.Random(seed)

    javi("Računam cestovne udaljenosti i vremena")
    udaljenosti, vremena = cestovne_matrice([centar] + tacke, kljuc)

    flota = {tip: {**VOZILA[tip], **upisana_flota[tip]} for tip in VOZILA}
    konzumi = [(float(k["@lat"]), float(k["@lon"])) for k in ucitaj_csv("kandidati_158.csv")]
    marketi = []
    for i, (tacka, upisano) in enumerate(zip(tacke, zadano), start=1):
        javi(f"Tražim ulicu za market {i} od {len(tacke)}")
        ulica = najbliza_ulica(i, tacka)
        adresa = ulica.get("address", {})
        format_prodavnice = "supermarket" if rng.random() < UDIO_SUPERMARKETA else "convenience"
        market = podaci_marketa(rng, str(i), ulica, adresa, broj_u_krugu(tacka, konzumi), format_prodavnice,
                                vremena[0][i], vremena[i][0], flota, upisano)
        mjesto, naziv_ulice = naziv_mjesta(adresa)
        marketi.append({**market, "ll": tacka, "ime": mjesto, "ulica": naziv_ulice})

    sada = datetime.now()
    inst = {
        "ime": f"nova_{sada:%Y-%m-%d_%H%M%S}",
        "naziv": f"Nova, {sada:%d.%m. u %H:%M}, marketa: {len(marketi)}",
        "seed": seed,
        "izvor": "openrouteservice Matrix API (driving-car), Nominatim, pravila iz generisi_podatke.py",
        "centar": {**CENTAR, "ll": centar},
        "flota": flota,
        "marketi": marketi,
        "udaljenosti": udaljenosti,
        "vremena": vremena,
    }
    # Broj vozila koji nije upisan računa se kao za vlastite instance: početno rješenje + jedno rezervno.
    rute = konstruisi_pocetno(dopuni(inst))
    for tip in flota:
        if "broj" not in flota[tip]:
            flota[tip]["broj"] = sum(1 for r in rute if r["tip"] == tip) + 1

    FOLDER.mkdir(exist_ok=True)
    with open(FOLDER / f"{inst['ime']}.json", "w", encoding="utf-8") as f:
        json.dump(inst, f, ensure_ascii=False)
    return inst["ime"]


def dopuni(inst):
    """Dodaje rječnike koje traži simuliraj_rutu, kao ruta.ucitaj_instancu."""
    ids = ["DEPOT"] + [m["id"] for m in inst["marketi"]]
    return {**inst, "indeks": {id_: i for i, id_ in enumerate(ids)},
            "market_po_id": {m["id"]: m for m in inst["marketi"]}}


def sacuvane():
    """Imena sačuvanih novih instanci, najnovija prva."""
    return sorted((f.stem for f in FOLDER.glob("nova_*.json")), reverse=True)


def ucitaj_novu(ime):
    with open(FOLDER / f"{ime}.json", encoding="utf-8") as f:
        return dopuni(json.load(f))
