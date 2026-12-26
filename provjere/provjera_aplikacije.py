"""Provjera serverskog dijela aplikacije, bez interneta i bez ORS ključa.

Umjesto openrouteservice i Nominatima koriste se zamjene koje odgovaraju iz sačuvanih matrica i
sačuvanih OSM podataka. Provjerava:
  1. matrice sastavljene iz blokova su iste kao udaljenosti_100_km.csv i vremena_100_s.csv,
  2. nova instanca poštuje upisane podatke, a ostalo popunjava po pravilima,
  3. premala flota i nemoguć prozor se prikazuju kao neuspjeh, a ne kao rješenje,
  4. zadani broj vozila i nosivost se poštuju kad god rješenje postoji,
  5. aplikacija sa seedom 1 daje isti trošak kao eksperimenti.py,
  6. rubni slučajevi: jeftinije vozilo, dalek market, poruka o krivom marketu, različite slučajne tačke,
  7. server odbija nepoznatu instancu, loše parametre, tuđu domenu i zahtjev koji nije JSON,
     a rezultat jednog pokretanja se ne može dobiti pod brojem drugog,
  8. neuspjelo pokretanje iz pokretanja.csv prikazuje se kao neuspjeh, s razlogom.

Pokretanje: python provjere/provjera_aplikacije.py  (oko pola minute)
"""
import csv
import http.client
import json
import queue
import random
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

KORIJEN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KORIJEN / "src"))

import aplikacija
import eksperimenti
import nova_instanca
import pokretanje
import prikupi_matrice
from generisi_podatke import KOLICINE, PJESACKE_ZONE, podaci_marketa, ucitaj_csv
from pocetno import konstruisi_pocetno
from provjera_podataka import greske_prozora
from ruta import haversine_km, ucitaj_matricu
from sa import pokreni_sa

IDS, KM = ucitaj_matricu("udaljenosti_100_km.csv")
_, SEKUNDE = ucitaj_matricu("vremena_100_s.csv")
with open(KORIJEN / "data" / "osm_marketi_100.json", encoding="utf-8") as f:
    ULICE = json.load(f)["reverse"]
TACKE = {red["@id"]: [round(float(red["@lat"]), 6), round(float(red["@lon"]), 6)] for red in ucitaj_csv("lokacije_100.csv")}
TACKE["DEPOT"] = [round(x, 6) for x in aplikacija.centar_konzuma()]
PO_TACKI = {tuple(tacka): id_ for id_, tacka in TACKE.items()}


def lazni_ors(tijelo, kljuc):
    """Odgovara kao ORS, ali iz sačuvanih matrica. Odbija prevelik zahtjev, kao i pravi servis."""
    assert len(tijelo["sources"]) * len(tijelo["destinations"]) <= 3500
    mjesta = [IDS.index(PO_TACKI[(lat, lon)]) for lon, lat in tijelo["locations"]]
    izlaz = {}
    for ime, matrica in (("distances", KM), ("durations", SEKUNDE)):
        izlaz[ime] = []
        for a in tijelo["sources"]:
            red = []
            for b in tijelo["destinations"]:
                red.append(matrica[mjesta[a]][mjesta[b]])
            izlaz[ime].append(red)
    return izlaz


def lazni_nominatim(putanja, parametri):
    return ULICE[PO_TACKI[(parametri["lat"], parametri["lon"])]]


def zahtjev(broj, **flota):
    marketi = [{"ll": TACKE[id_]} for id_ in IDS[1:broj + 1]]
    return {"centar": TACKE["DEPOT"], "marketi": marketi, "flota": flota}


def ocekuj_gresku(tekst, funkcija, *argumenti):
    try:
        funkcija(*argumenti)
    except ValueError as e:
        assert tekst in str(e), e
        return
    raise AssertionError(f"Nema greške sa tekstom: {tekst}")


def sacekaj(p):
    while True:
        stanje = p.stanje()
        if "rezultat" in stanje or "neuspjeh" in stanje:
            return stanje
        time.sleep(0.1)


def provjeri_matrice():
    tacke = [TACKE[id_] for id_ in IDS]
    km, sekunde = nova_instanca.cestovne_matrice(tacke, "")
    assert km == KM and sekunde == SEKUNDE

    def bez_puta(tijelo, kljuc):
        odgovor = lazni_ors(tijelo, kljuc)
        for red in odgovor["durations"]:
            red[2] = None
        return odgovor
    nova_instanca.ors_zahtjev = bez_puta
    ocekuj_gresku("Do marketa 2 nema puta", nova_instanca.cestovne_matrice, tacke[:5], "")
    nova_instanca.ors_zahtjev = lazni_ors
    print("matrice iz blokova: OK")


def provjeri_novu():
    z = zahtjev(12)
    z["marketi"].append({"ll": TACKE["2849505901"]})  # jedini market u običnoj ulici sa zabranom za kamione
    z["marketi"][0].update(kolicina_kg=777, istovar_s=1200, termin_od_s=36000, termin_do_s=43200, samo_kombi=True)
    ime = nova_instanca.napravi(z, lambda tekst: None, seed=5)
    inst, _, pocetno = pokretanje.instanca_i_pocetno(ime)
    prvi = inst["marketi"][0]
    assert (prvi["kolicina_kg"], prvi["istovar_s"], prvi["termin_od_s"], prvi["termin_do_s"]) == (777, 1200, 36000, 43200)
    assert prvi["dozvoljena_vozila"] == ["kombi"]
    for m in inst["marketi"][1:]:
        assert KOLICINE[m["format"]][0] <= m["kolicina_kg"] <= KOLICINE[m["format"]][1]
        assert m["istovar_s"] == (8 + -(-m["kolicina_kg"] // 75)) * 60
        i = int(m["id"])
        assert greske_prozora(m, inst["centar"], inst["vremena"][0][i], inst["vremena"][i][0]) == []
        # Pristup zavisi samo od ulice: samo kombi u pješačkoj zoni i u ulici sa zabranom za kamione.
        ulica = ULICE[PO_TACKI[tuple(m["ll"])]]
        oznake = ulica.get("extratags") or {}
        samo_kombi = ulica["type"] in PJESACKE_ZONE or oznake.get("hgv") == "no"
        assert m["osm_ulica"] == ulica["type"]
        assert (m["dozvoljena_vozila"] == ["kombi"]) == samo_kombi, m
    rjesenje, _ = pokreni_sa(inst, pocetno, seed=1, budzet=3000)
    assert not pokretanje.za_prikaz(inst, rjesenje)["greske"]
    isto = nova_instanca.ucitaj_novu(nova_instanca.napravi(z, lambda tekst: None, seed=5))
    assert isto["marketi"] == inst["marketi"], "isti seed mora dati iste podatke"
    print("nova instanca: OK")


def provjeri_neuspjehe():
    ime = nova_instanca.napravi(zahtjev(12, kombi={"broj": 1}, kamion={"broj": 1}), lambda tekst: None, seed=5)
    inst, za_pretragu, pocetno = pokretanje.instanca_i_pocetno(ime)
    rjesenje, _ = pokreni_sa(za_pretragu, pocetno, seed=1, budzet=3000)
    greske = pokretanje.za_prikaz(inst, rjesenje)["greske"]
    assert any("raspoloživo je 1" in g for g in greske), greske

    z = zahtjev(3)
    z["marketi"][1].update(termin_od_s=1000, termin_do_s=2000)  # prije otvaranja centra
    ocekuj_gresku("Nijedan od marketa", nova_instanca.napravi, z, lambda tekst: None)
    ocekuj_gresku("nije u BiH", nova_instanca.procitaj_zahtjev, {"centar": [45.8, 15.9], "marketi": [{"ll": [44, 18]}]})
    ocekuj_gresku("kolicina_kg", nova_instanca.procitaj_zahtjev,
                  {"centar": TACKE["DEPOT"], "marketi": [{"ll": [44, 18], "kolicina_kg": -5}]})
    print("neuspjesi: OK")


def provjeri_flotu():
    """Za svaki od ovih slučajeva rješenje postoji, pa ga oba algoritma moraju naći."""
    skup_kombi = {"broj": 12, "fiksni_trosak_bam": 10000, "trosak_po_km": 100}
    slucajevi = [  # (broj marketa, kg po marketu, flota)
        (12, 500, {"kombi": {"broj": 12}, "kamion": {"broj": 0}}),
        (12, 500, {"kombi": {"broj": 12}, "kamion": {"broj": 1}}),
        (12, 500, {"kombi": {"broj": 0}}),                     # broj kamiona nije zadan
        (12, 500, {"kombi": {"kapacitet_kg": 5000}}),          # kombi nosi više od kamiona
        (12, 1000, {"kamion": {"broj": 1}}),                   # broj kombija nije zadan, a treba ih 8
        (24, 1000, {"kombi": {"broj": 25}, "kamion": {"broj": 2}}),  # početno rješenje traži više kamiona
        (12, 500, {"kombi": skup_kombi, "kamion": {"broj": 1}}),     # kombi je skuplji od svakog kamiona viška
    ]
    for broj, kg, flota in slucajevi:
        z = zahtjev(broj, **flota)
        for m in z["marketi"]:
            m.update(kolicina_kg=kg, samo_kombi=False)
        ime = nova_instanca.napravi(z, lambda tekst: None, seed=5)
        for algoritam in pokretanje.PARAMETRI:
            red = queue.Queue()
            pokretanje._radnik(red, ime, algoritam, pokretanje.procitaj_parametre(algoritam, {"budzet": 20000}))
            while not red.empty():
                poruka = red.get()  # zadnja poruka je rezultat
            assert "rezultat" in poruka and not poruka["rezultat"]["greske"], (broj, kg, flota, algoritam, poruka)

    # Nekoliko marketa samo za kombi: početno rješenje nema dopustivog goreg susjeda za procjenu T0.
    for broj in (1, 3):
        z = zahtjev(broj)
        for m in z["marketi"]:
            m["samo_kombi"] = True
        red = queue.Queue()
        pokretanje._radnik(red, nova_instanca.napravi(z, lambda tekst: None, seed=5), "SA",
                           pokretanje.procitaj_parametre("SA", {"budzet": 5000}))
        while not red.empty():
            poruka = red.get()
        assert "rezultat" in poruka and not poruka["rezultat"]["greske"], (broj, poruka)

    # Kad nema kamiona, slučajna količina mora stati u kombi.
    inst = nova_instanca.ucitaj_novu(nova_instanca.napravi(zahtjev(30, kamion={"broj": 0}), lambda tekst: None, seed=5))
    assert max(m["kolicina_kg"] for m in inst["marketi"]) <= inst["flota"]["kombi"]["kapacitet_kg"]

    z = zahtjev(3, kombi={"broj": 0})
    z["marketi"][0]["samo_kombi"] = True
    ocekuj_gresku("takvog vozila nema u floti", nova_instanca.napravi, z, lambda tekst: None)
    for lose in ({"broj": 2.5}, {"kapacitet_kg": 999.5}):
        ocekuj_gresku("mora biti cijeli broj", nova_instanca.napravi, zahtjev(3, kombi=lose), lambda tekst: None)

    # Upisan samo jedan kraj prozora: drugi se popuni tako da se market može poslužiti.
    for upisano in ({"termin_do_s": 13 * 3600}, {"termin_od_s": 6 * 3600}):
        for seed in range(1, 11):
            z = zahtjev(10)
            for m in z["marketi"]:
                m.update(upisano)
            inst = nova_instanca.ucitaj_novu(nova_instanca.napravi(z, lambda tekst: None, seed=seed))
            for m in inst["marketi"]:
                assert m["termin_od_s"] <= m["termin_do_s"] and upisano.items() <= m.items()
    print("zadana flota i prozori: OK")


def provjeri_rubne_slucajeve():
    # Početno rješenje bira jeftinije vozilo, a ne manje: kombi od 5.000 kg jeftiniji je od kamiona.
    z = zahtjev(12, kombi={"kapacitet_kg": 5000})
    inst = nova_instanca.ucitaj_novu(nova_instanca.napravi(z, lambda tekst: None, seed=5))
    assert [r["tip"] for r in konstruisi_pocetno(inst) if r["tip"] != "kombi"] == []

    # Selo na 217 min vožnje, s istovarom od 3 h, može se poslužiti, pa ga nijedan seed ne smije odbiti.
    selo = {"@id": "1", "format": "supermarket", "vrsta_ulice": "primary", "zabrana_kamiona": "ne", "selo": "da"}
    for seed in range(1, 51):
        podaci_marketa(random.Random(seed), selo, 0, 217 * 60, 217 * 60, zadano={"istovar_s": 3 * 3600})

    # Poruka navodi samo market koji pravi problem: 1.500 kg ne staje u kombi.
    z = zahtjev(4)
    z["marketi"][1].update(samo_kombi=True, kolicina_kg=1500)
    for i in (0, 2, 3):
        z["marketi"][i]["samo_kombi"] = False
    ocekuj_gresku("Nijedan od marketa ['2']", nova_instanca.napravi, z, lambda tekst: None)

    # Slučajno razmješteni marketi su na različitim mjestima dok u području ima slobodnih raskrsnica.
    tacke = aplikacija.mreza.slucajne_tacke(random.Random(1), 100, [[43.8563, 18.4131]])
    assert len({tuple(t) for t in tacke}) == 100
    # Okolina Trebinja ima dovoljno raskrsnica za 100 marketa, iako ih pojedino mjesto nema.
    okolina = []
    with open(KORIJEN / "web" / "podloga.json", encoding="utf-8") as f:
        for grad in json.load(f)["gradovi"]:
            if haversine_km(grad["tacka"], [42.7117, 18.3436]) < 40:  # okolina Trebinja
                okolina.append(grad["tacka"])
    for seed in range(1, 6):
        tacke = aplikacija.mreza.slucajne_tacke(random.Random(seed), 100, okolina)
        assert len({tuple(t) for t in tacke}) == 100
    ocekuj_gresku("Izaberi manji broj", aplikacija.mreza.slucajne_tacke, random.Random(1), 100, okolina[:1])

    # Upisan je samo kraj prozora: početak se pomjera, a trajanje ostaje po pravilu za grad (1,5 do 2,5 h).
    grad = {"@id": "1", "format": "supermarket", "vrsta_ulice": "primary", "zabrana_kamiona": "ne", "selo": "ne"}
    for seed in range(1, 51):
        m = podaci_marketa(random.Random(seed), grad, 0, 3600, 3600, zadano={"termin_do_s": 13 * 3600})
        assert 90 * 60 <= m["termin_do_s"] - m["termin_od_s"] <= 150 * 60

    # Dalek market: bar 1,5 h prozora mora biti prije zadnjeg trenutka za povratak do 18:00.
    # Prvi slučaj ima upisan kraj, a kod drugog (5 h i 45 min vožnje) nije upisano ništa.
    for voznja, zadano in ((4 * 3600, {"termin_do_s": 18 * 3600}), (5 * 3600 + 45 * 60, {})):
        for seed in range(1, 51):
            m = podaci_marketa(random.Random(seed), grad, 0, 3600, voznja, zadano=zadano)
            zadnji_pocetak = 18 * 3600 - voznja - m["istovar_s"]
            assert min(m["termin_do_s"], zadnji_pocetak) - m["termin_od_s"] >= 90 * 60, (voznja, m)
    print("rubni slučajevi: OK")


def provjeri_ponovljivost():
    with open(KORIJEN / "rezultati" / "pokretanja.csv", encoding="utf-8", newline="") as f:
        ocekivano = {r["algoritam"]: float(r["trosak"]) for r in csv.DictReader(f)
                     if r["instanca"] == "logistika_30.json" and r["seed"] == "1"}
    poslovi = {}
    for algoritam in pokretanje.PARAMETRI:
        parametri = pokretanje.procitaj_parametre(algoritam, {})
        poslovi[algoritam] = pokretanje.Pokretanje("logistika_30.json", algoritam, parametri)
    for algoritam, p in poslovi.items():
        rezultat = sacekaj(p)["rezultat"]
        assert abs(rezultat["trosak"] - ocekivano[algoritam]) < 0.01, (algoritam, rezultat["trosak"])
        assert not rezultat["greske"]

    # Zatvoren tab: niko ne čita napredak, a proces ipak mora završiti.
    p = pokretanje.Pokretanje("logistika_30.json", "SA", pokretanje.procitaj_parametre("SA", {}))
    p.proces.join(timeout=60)
    assert not p.proces.is_alive(), "proces je ostao visiti"
    print("isti rezultat kao eksperimenti.py: OK")


def provjeri_server():
    server = aplikacija.ThreadingHTTPServer(("127.0.0.1", 0), aplikacija.Zahtjev)  # 0 = bilo koji slobodan port
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def pitaj(putanja, tijelo=None, vrsta="application/json", **zaglavlja):
        podaci = None if tijelo is None else json.dumps(tijelo).encode()
        z = urllib.request.Request(f"http://127.0.0.1:{server.server_port}{putanja}", data=podaci, headers={"Content-Type": vrsta, **zaglavlja})
        try:
            with urllib.request.urlopen(z, timeout=30) as odgovor:
                return odgovor.status, json.load(odgovor)
        except urllib.error.HTTPError as e:
            return e.code, None

    kod, pocetak = pitaj("/api/pocetak")
    assert kod == 200
    for ime, _ in pocetak["instance"]:
        kod, inst = pitaj(f"/api/instanca?ime={ime}")
        assert kod == 200 and inst["marketi"], ime
        for rezultat in inst["rezultati"].values():
            assert not rezultat["greske"], ime
    assert pitaj("/api/instanca?ime=../aplikacija.py")[0] == 400
    assert pitaj("/api/pokreni", {"ime": "R101", "algoritam": "SA", "parametri": {"budzet": 5}})[0] == 400
    assert pitaj("/api/stani", {}, "text/plain")[0] == 415
    assert pitaj("/api/pocetak", Host="tudja-stranica.com")[0] == 403

    # Zahtjev bez zaglavlja Content-Length mora dobiti poruku o grešci, a ne prekinutu vezu.
    veza = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=30)
    veza.putrequest("POST", "/api/stani")
    veza.putheader("Content-Type", "application/json")
    veza.endheaders()
    assert veza.getresponse().status == 400
    veza.close()

    # Dva taba: drugi pokrene isti algoritam na drugoj instanci. Prvi ne smije dobiti njegov rezultat.
    prvi = pitaj("/api/pokreni", {"ime": "R101", "algoritam": "SA"})[1]["broj"]
    drugi = pitaj("/api/pokreni", {"ime": "C101", "algoritam": "SA"})[1]["broj"]
    assert pitaj(f"/api/stanje?broj={prvi}")[0] == 400
    assert pitaj("/api/stani", {"brojevi": [prvi]})[0] == 200
    assert pitaj(f"/api/stanje?broj={drugi}")[0] == 200  # prvi tab ne može zaustaviti drugi
    assert pitaj("/api/stani", {"brojevi": [drugi]})[0] == 200
    assert pitaj(f"/api/stanje?broj={drugi}")[0] == 400

    kod, putevi = pitaj("/api/putevi", {"ime": "logistika_30.json", "parovi": [["DEPOT", IDS[1]]]})
    assert kod == 200 and len(putevi[0]) > 100  # od centra do Neuma nije prava linija
    server.shutdown()
    print("server: OK")


def provjeri_neuspjelo_pokretanje(folder):
    """Algoritam koji pukne ostavi u CSV-u red bez ruta. Aplikacija i tada mora otvoriti instancu."""
    def pukni(inst, pocetno, seed, budzet):
        raise ValueError("algoritam je pukao")
    pravi_sa = eksperimenti.ALGORITMI["SA"]
    pravi_csv = aplikacija.REZULTATI
    eksperimenti.ALGORITMI["SA"] = pukni
    eksperimenti.FOLDER_REZULTATA = folder
    eksperimenti.spremi([eksperimenti.jedan_posao(("R101", "SA", 1))])
    eksperimenti.ALGORITMI["SA"] = pravi_sa

    aplikacija.REZULTATI = folder / "pokretanja.csv"
    aplikacija.sacuvana_rjesenja.cache_clear()  # zaboravi ono što je već pročitano iz pravog fajla
    aplikacija.instanca_za_stranicu.cache_clear()
    rezultat = aplikacija.instanca_za_stranicu("R101")["rezultati"]["SA"]
    assert rezultat["greske"] == ["ValueError: algoritam je pukao"] and rezultat["rute"] == []
    aplikacija.REZULTATI = pravi_csv
    aplikacija.sacuvana_rjesenja.cache_clear()
    aplikacija.instanca_za_stranicu.cache_clear()
    print("neuspjelo pokretanje: OK")


def provjeri_skriptu_matrica(folder):
    """prikupi_matrice.py mora iz istih ORS odgovora dobiti iste CSV matrice."""
    ids, km = ucitaj_matricu("udaljenosti_100_km.csv")
    tacke = [TACKE[id_] for id_ in ids]
    nove_km, _ = nova_instanca.cestovne_matrice(tacke, "nije potreban")
    prikupi_matrice.upisi(folder / "km.csv", ids, nove_km)
    assert ucitaj_matricu(folder / "km.csv") == (ids, km)
    assert prikupi_matrice.najveca_i_medijan(km, nove_km) == (0, 0)
    print("skripta za matrice: OK")


def main():
    nova_instanca.ors_zahtjev = lazni_ors
    nova_instanca.pitaj = lazni_nominatim
    nova_instanca.ucitaj_kljuc = lambda: "nije potreban"
    provjeri_matrice()
    provjeri_server()
    with tempfile.TemporaryDirectory() as folder:  # probne instance ne ostaju u nove_instance/
        nova_instanca.FOLDER = Path(folder)
        provjeri_novu()
        provjeri_neuspjehe()
        provjeri_flotu()
        provjeri_rubne_slucajeve()
        provjeri_skriptu_matrica(Path(folder))
        provjeri_neuspjelo_pokretanje(Path(folder))
    provjeri_ponovljivost()


if __name__ == "__main__":
    main()
