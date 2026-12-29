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

from generisi_podatke import CENTAR, VOZILA, broj_u_krugu, podaci_marketa, ucitaj_csv
from pocetno import broj_ruta, konstruisi_pocetno
from prikupi_osm import pitaj, red_tabele
from ruta import marketi_po_id, napravi_indeks

KORIJEN = Path(__file__).resolve().parent.parent
FOLDER = KORIJEN / "data" / "nove_instance"
KLJUC = KORIJEN / "ors_kljuc.txt"
ORS = "https://api.heigit.org/openrouteservice/v2/matrix/driving-car"
BLOK = 50  # ORS dozvoljava najviše 3.500 parova po zahtjevu, a 50 × 50 = 2.500
NAJVISE_MARKETA = 100

UDIO_SUPERMARKETA = 0.79  # u našim podacima je 79 od 100 marketa supermarket

# Dozvoljene granice za ono što korisnik upiše: polje -> (najmanje, najviše).
GRANICE_MARKETA = {"kolicina_kg": (1, 40000), "istovar_s": (60, 4 * 3600),
                   "termin_od_s": (0, 24 * 3600), "termin_do_s": (0, 24 * 3600)}
CIJELI = ("broj", "kapacitet_kg")
GRANICE_VOZILA = {"broj": (0, 200), "kapacitet_kg": (1, 40000),
                  "fiksni_trosak_bam": (0, 10000), "trosak_po_km": (0, 100)}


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
    ispravno = (type(ll) is list and len(ll) == 2
                and type(ll[0]) in (int, float) and type(ll[1]) in (int, float))
    if not ispravno or not (42.4 <= ll[0] <= 45.4 and 15.6 <= ll[1] <= 19.8):
        raise ValueError(f"{naziv} nije u BiH.")
    return [round(ll[0], 6), round(ll[1], 6)]


def provjeri_upisano(zadano, flota):
    """Prekida s greškom ako se upisani podaci međusobno isključuju.

    Provjerava se na početku, jer pravljenje instance sa 100 marketa traje skoro dvije minute.
    """
    nosivost = {}  # tip -> koliko kg nosi, 0 ako firma nema taj tip
    for tip in VOZILA:
        nosivost[tip] = flota[tip].get("kapacitet_kg", VOZILA[tip]["kapacitet_kg"])
        if flota[tip].get("broj") == 0:
            nosivost[tip] = 0

    for i, podaci in enumerate(zadano, start=1):
        najvise = max(nosivost.values())
        if podaci.get("samo_kombi"):
            najvise = nosivost["kombi"]
        if najvise == 0:
            raise ValueError(f"Market {i}: u floti nema vozila koje smije do njega.")
        if podaci.get("kolicina_kg", 0) > najvise:
            raise ValueError(f"Market {i}: količina {podaci['kolicina_kg']} kg ne staje u vozilo. "
                             f"Do njega se može dovesti najviše {najvise} kg.")
        if "termin_od_s" in podaci and "termin_do_s" in podaci:
            if podaci["termin_od_s"] > podaci["termin_do_s"]:
                raise ValueError(f"Market {i}: početak prozora je poslije kraja.")


def procitaj_zahtjev(zahtjev):
    """Provjerava zahtjev iz aplikacije. Vraća (centar, tačke marketa, upisani podaci marketa, upisana flota)."""
    marketi = zahtjev.get("marketi")
    if not marketi or len(marketi) > NAJVISE_MARKETA:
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
    upisana_flota = zahtjev.get("flota")
    for tip in VOZILA:
        flota[tip] = {}  # ostaje prazno ako korisnik nije upisao ništa za ovaj tip
        if upisana_flota and upisana_flota.get(tip):
            flota[tip] = _brojevi(upisana_flota[tip], GRANICE_VOZILA, tip)
    provjeri_upisano(zadano, flota)
    return centar, tacke, zadano, flota


def ucitaj_kljuc():
    """Čita ORS ključ iz fajla ors_kljuc.txt."""
    kljuc = ""
    if KLJUC.exists():
        # utf-8-sig preskače oznaku koju Notepad stavi na početak, a znakovi koji se ne mogu pročitati postaju "\ufffd".
        kljuc = KLJUC.read_text(encoding="utf-8-sig", errors="replace").strip()
    if kljuc == "":
        raise ValueError("Nema openrouteservice ključa. Upiši ga u fajl ors_kljuc.txt u folderu projekta.")
    if not kljuc.isascii() or len(kljuc.split()) > 1:
        raise ValueError("openrouteservice ključ nije ispravan. Upiši samo ključ, bez razmaka i drugog teksta.")
    return kljuc


def ors_zahtjev(tijelo, kljuc):
    """Šalje jedan zahtjev openrouteservice-u. Grešku servisa pretvara u razumljivu poruku."""
    zahtjev = urllib.request.Request(ORS, data=json.dumps(tijelo).encode(),
                                     headers={"Authorization": kljuc, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(zahtjev, timeout=60) as odgovor:
            return json.load(odgovor)
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            raise ValueError("openrouteservice ne prihvata upisani ključ.") from e
        if e.code == 429:
            raise ValueError("Potrošen je broj besplatnih openrouteservice zahtjeva. Probaj kasnije.") from e
        opis = e.read().decode("utf-8", "replace")[:300]
        raise ValueError(f"openrouteservice je vratio grešku {e.code}: {opis}") from e
    except ValueError as e:  # odgovor nije JSON
        raise ValueError("openrouteservice nije vratio ispravan odgovor. Probaj kasnije.") from e


def prazna_matrica(n):
    """Matrica n × n u kojoj još nema vrijednosti."""
    matrica = []
    for _ in range(n):
        matrica.append([None] * n)
    return matrica


def cestovne_matrice(tacke, kljuc):
    """Matrice km i sekundi između svih tačaka, blok po blok."""
    n = len(tacke)
    udaljenosti = prazna_matrica(n)
    vremena = prazna_matrica(n)
    for i in range(0, n, BLOK):
        for j in range(0, n, BLOK):
            polazista = list(range(i, min(i + BLOK, n)))
            odredista = list(range(j, min(j + BLOK, n)))
            lokacije = []
            for k in polazista + odredista:
                sirina, duzina = tacke[k]
                lokacije.append([duzina, sirina])  # ORS traži obrnut redoslijed
            # sources i destinations su redni brojevi u listi locations.
            odgovor = ors_zahtjev({
                "locations": lokacije,
                "sources": list(range(len(polazista))),
                "destinations": list(range(len(polazista), len(polazista) + len(odredista))),
                "metrics": ["distance", "duration"],
                "units": "km",
            }, kljuc)
            for r in range(len(polazista)):
                red = polazista[r]
                udaljenosti[red][j:j + BLOK] = odgovor["distances"][r]
                vremena[red][j:j + BLOK] = odgovor["durations"][r]
    for k in range(n):
        udaljenosti[k][k] = 0.0
        vremena[k][k] = 0.0

    # ORS vraća None za tačku koju ne može spojiti na put.
    if n > 2 and vremena[0][1:] == [None] * (n - 1):
        raise ValueError("Od centra nema puta ni do jednog marketa. Pomjeri centar bliže cesti.")
    for k in range(1, n):
        if vremena[0][k] is None or vremena[k][0] is None:
            raise ValueError(f"Do marketa {k} nema puta od centra. Pomjeri market ili centar bliže cesti.")
    for red in udaljenosti + vremena:
        if None in red:
            raise ValueError("openrouteservice nije našao put između neka dva marketa.")
    return udaljenosti, vremena


def provjeri_daljinu(vremena):
    """Prekida s greškom ako do nekog marketa vožnja tamo i nazad ne stane u radno vrijeme centra.

    Provjerava se prije traženja ulica, jer ono za 100 marketa traje skoro dvije minute.
    """
    predaleko = []
    for i in range(1, len(vremena)):  # 0 je centar
        if vremena[0][i] + vremena[i][0] > CENTAR["zatvara_s"] - CENTAR["otvara_s"]:
            predaleko.append(str(i))
    if predaleko:
        raise ValueError(f"Predaleko od centra su marketi: {', '.join(predaleko)}. Vožnja tamo i nazad traje duže "
                         "od radnog vremena centra. Ukloni ih ili pomjeri centar.")


# Ćirilica -> latinica, za nazive iz OSM-a.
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
    try:
        ulica = pitaj("reverse", {"lat": tacka[0], "lon": tacka[1], "zoom": 17, "format": "jsonv2", "extratags": 1})
    except urllib.error.HTTPError as e:
        raise ValueError(f"OpenStreetMap servis je vratio grešku {e.code}. Probaj kasnije.") from e
    except ValueError as e:  # odgovor nije JSON
        raise ValueError("OpenStreetMap servis nije vratio ispravan odgovor. Probaj kasnije.") from e
    if "error" in ulica:
        raise ValueError(f"OpenStreetMap nema ulicu blizu marketa {i}. Pomjeri ga bliže cesti.")
    return ulica


def napravi(zahtjev, javi, seed=None):
    """Pravi i čuva novu instancu, vraća njeno ime. javi(tekst) prikazuje dokle se stiglo."""
    centar, tacke, zadano, upisana_flota = procitaj_zahtjev(zahtjev)
    kljuc = ucitaj_kljuc()
    if seed is None:
        seed = random.randrange(1, 10**6)
    rng = random.Random(seed)

    javi("Računam cestovne udaljenosti i vremena")
    udaljenosti, vremena = cestovne_matrice([centar] + tacke, kljuc)
    provjeri_daljinu(vremena)

    flota = {}
    for tip in VOZILA:
        flota[tip] = dict(VOZILA[tip])
        flota[tip].update(upisana_flota[tip])  # upisane vrijednosti zamjenjuju naše
    konzumi = []
    for red in ucitaj_csv("kandidati_158.csv"):
        konzumi.append((float(red["@lat"]), float(red["@lon"])))

    marketi = []
    for i in range(1, len(tacke) + 1):  # 0 je centar
        tacka = tacke[i - 1]
        javi(f"Tražim ulicu za market {i} od {len(tacke)}")
        ulica = najbliza_ulica(i, tacka)
        adresa = ulica.get("address", {})
        format_prodavnice = "convenience"
        if rng.random() < UDIO_SUPERMARKETA:
            format_prodavnice = "supermarket"
        opis = red_tabele(str(i), format_prodavnice, adresa, ulica)
        gustina = broj_u_krugu(tacka, konzumi)
        market = podaci_marketa(rng, opis, gustina, vremena[0][i], vremena[i][0], flota, zadano[i - 1])
        mjesto, naziv_ulice = naziv_mjesta(adresa)
        market["ll"] = tacka
        market["ime"] = mjesto
        market["ulica"] = naziv_ulice
        marketi.append(market)

    podaci_centra = dict(CENTAR)
    podaci_centra["ll"] = centar
    sada = datetime.now()
    inst = {
        "ime": f"nova_{sada:%Y-%m-%d_%H%M%S}",
        "naziv": f"Nova, {sada:%d.%m. u %H:%M}, marketa: {len(marketi)}",
        "seed": seed,
        "izvor": "openrouteservice Matrix API (driving-car), Nominatim, pravila iz generisi_podatke.py",
        "centar": podaci_centra,
        "flota": flota,
        "marketi": marketi,
        "udaljenosti": udaljenosti,
        "vremena": vremena,
    }
    # Ako broj vozila nije upisan: vozila iz početnog rješenja + jedno rezervno, kao za naše instance.
    rute = konstruisi_pocetno(dopuni(inst))
    premalo_upisanih = False
    for tip in flota:
        if "broj" in flota[tip] and broj_ruta(rute, tip) > flota[tip]["broj"]:
            premalo_upisanih = True
    for tip in flota:
        if "broj" not in flota[tip]:
            flota[tip]["broj"] = broj_ruta(rute, tip) + 1
            if premalo_upisanih:  # ovaj tip mora zamijeniti vozila koja nedostaju, a više od jednog po marketu ne treba
                flota[tip]["broj"] = len(marketi)

    FOLDER.mkdir(exist_ok=True)
    with open(FOLDER / f"{inst['ime']}.json", "w", encoding="utf-8") as f:
        json.dump(inst, f, ensure_ascii=False)
    return inst["ime"]


def dopuni(inst):
    """Vraća kopiju instance s rječnicima koje traži simuliraj_rutu, kao ruta.ucitaj_instancu."""
    ids = ["DEPOT"]
    for market in inst["marketi"]:
        ids.append(market["id"])
    puna = dict(inst)
    puna["indeks"] = napravi_indeks(ids)
    puna["market_po_id"] = marketi_po_id(inst["marketi"])
    return puna


def sacuvane():
    """Imena sačuvanih novih instanci, najnovija prva."""
    imena = []
    for fajl in FOLDER.glob("nova_*.json"):
        imena.append(fajl.stem)  # stem = ime bez .json
    return sorted(imena, reverse=True)


def ucitaj_novu(ime):
    with open(FOLDER / f"{ime}.json", encoding="utf-8") as f:
        return dopuni(json.load(f))
