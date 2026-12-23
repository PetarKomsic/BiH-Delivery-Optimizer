"""Aplikacija s mapom. Pokretanje: python src/aplikacija.py, pa otvoriti http://localhost:8000

Server koristi samo standardnu biblioteku. Stranica (web/) traži podatke preko adresa koje počinju
s /api/, a server zove iste funkcije kao eksperimenti.py i vraća JSON.
"""
import csv
import itertools
import json
import random
import sys
import threading
import traceback
import urllib.error
import urllib.parse
from functools import lru_cache
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from benchmark import LIU_SHEN_INSTANCE, SOLOMON_INSTANCE, SVE_INSTANCE, najbolje_objavljeno
from eksperimenti import VLASTITE
from generisi_podatke import VOZILA, ucitaj_csv
from nova_instanca import NAJVISE_MARKETA, napravi, naziv_mjesta, sacuvane, ucitaj_novu
from pokretanje import PARAMETRI, Pokretanje, procitaj_parametre, ucitaj_bilo_koju, za_prikaz
from putevi import Mreza

KORIJEN = Path(__file__).resolve().parent.parent
PORT = 8000
SACUVANI_SEED = "1"  # iz rezultati/pokretanja.csv se na početku prikazuje pokretanje s ovim seedom

mreza = Mreza()
pokretanja = {}  # algoritam -> (broj, Pokretanje); za svaki algoritam radi najviše jedno
brojac = itertools.count(1)  # po broju tab u pregledniku zna da je rezultat od njegovog pokretanja
nova = {"poruka": "", "ime": None, "neuspjeh": None}  # dokle je stiglo pravljenje nove instance
brava = threading.Lock()  # zahtjevi stižu u više niti, a pokretanja i nova su zajednički


# ---------- podaci za stranicu ----------

def nazivi_instanci():
    """Lista (ime, naziv) svih instanci: vlastite, nove, pa benchmark."""
    lista = [("logistika_30.json", "Konzum, 30 marketa"), ("logistika_100.json", "Konzum, 100 marketa")]
    lista += [(ime, ucitaj_novu(ime)["naziv"]) for ime in sacuvane()]
    lista += [(ime, f"Solomon {ime}, 100 kupaca") for ime in SOLOMON_INSTANCE]
    lista += [(ime, f"Liu–Shen {ime}, 100 kupaca") for ime in LIU_SHEN_INSTANCE]
    return lista


@lru_cache(maxsize=None)
def konzumi():
    """ID -> tačka, mjesto i ulica za markete i centar vlastitih instanci."""
    with open(KORIJEN / "data" / "osm_marketi_100.json", encoding="utf-8") as f:
        adrese = {str(o["osm_id"]): o["address"] for o in json.load(f)["lookup"]}
    opisi = {}
    for red in ucitaj_csv("lokacije_100.csv"):
        ime, ulica = naziv_mjesta(adrese[red["@id"]])
        opisi[red["@id"]] = {"tacka": [float(red["@lat"]), float(red["@lon"])], "ime": ime, "ulica": ulica}
    return opisi


@lru_cache(maxsize=None)
def centar_konzuma():
    with open(KORIJEN / "data" / "lokacije_100.csv", encoding="utf-8") as f:
        for red in csv.DictReader(f):
            if red["@id"] == "DEPOT":
                return [float(red["@lat"]), float(red["@lon"])]


def opis_mjesta(ime, inst):
    """Vraća (tačka centra, ID marketa -> tačka, ime i ulica). Benchmark tačke su [x, y] u ravni."""
    if ime in VLASTITE:
        return centar_konzuma(), konzumi()
    if ime in SVE_INSTANCE:
        tacke = dict(zip(inst["ids"], inst["koordinate"]))
        return tacke["DEPOT"], {i: {"tacka": t, "ime": f"Kupac {i}", "ulica": ""} for i, t in tacke.items()}
    return inst["centar"]["ll"], {m["id"]: {"tacka": m["ll"], "ime": m["ime"], "ulica": m["ulica"]}
                                  for m in inst["marketi"]}


@lru_cache(maxsize=None)
def sacuvana_rjesenja():
    """(instanca, algoritam) -> (rute, parametri) iz rezultata eksperimenata."""
    rjesenja = {}
    with open(KORIJEN / "rezultati" / "pokretanja.csv", encoding="utf-8", newline="") as f:
        for red in csv.DictReader(f):
            if red["seed"] == SACUVANI_SEED:
                parametri = procitaj_parametre(red["algoritam"], {"seed": int(red["seed"]), "budzet": int(red["budzet"])})
                rjesenja[red["instanca"], red["algoritam"]] = (json.loads(red["rute"]), parametri)
    return rjesenja


@lru_cache(maxsize=32)
def instanca_za_stranicu(ime):
    inst = ucitaj_bilo_koju(ime)
    tacka_centra, mjesta = opis_mjesta(ime, inst)
    marketi = {}
    for m in inst["marketi"]:
        marketi[m["id"]] = {
            **mjesta[m["id"]], "kg": m["kolicina_kg"], "istovar": m["istovar_s"],
            "od": m["termin_od_s"], "do": m["termin_do_s"], "vozila": m["dozvoljena_vozila"],
        }
    rezultati = {}
    for algoritam in PARAMETRI:
        if (ime, algoritam) in sacuvana_rjesenja():
            rute, parametri = sacuvana_rjesenja()[ime, algoritam]
            rezultati[algoritam] = {**za_prikaz(inst, rute), "parametri": parametri}
    return {
        "ime": ime, "ravan": ime in SVE_INSTANCE, "solomon": ime in SOLOMON_INSTANCE,
        "centar": {"tacka": tacka_centra, "od": inst["centar"]["otvara_s"], "do": inst["centar"]["zatvara_s"]},
        "flota": inst["flota"], "marketi": marketi, "rezultati": rezultati,
        "objavljeno": najbolje_objavljeno(ime) if ime in SVE_INSTANCE else None,
    }


def oblici_puta(ime, parovi):
    """Za svaki par ID-jeva [od, do] vraća tačke puta između njih."""
    inst = instanca_za_stranicu(ime)
    tacke = {"DEPOT": inst["centar"]["tacka"], **{i: m["tacka"] for i, m in inst["marketi"].items()}}
    return [mreza.put(tacke[od], tacke[do]) for od, do in parovi]


def napravi_u_pozadini(zahtjev):
    """Nova instanca traje oko sekundu po marketu, pa se pravi u posebnoj niti, a stranica pita dokle je."""
    try:
        nova["ime"] = napravi(zahtjev, lambda tekst: nova.update(poruka=tekst))
    except ValueError as e:
        nova["neuspjeh"] = str(e)
    except (urllib.error.URLError, TimeoutError) as e:
        nova["neuspjeh"] = f"Servis nije dostupan, provjeri internet ({e})."
    except Exception:
        traceback.print_exc()
        nova["neuspjeh"] = "Neočekivana greška, ispisana je u terminalu."


# ---------- HTTP ----------

def odgovori_get(putanja, upit):
    if putanja == "/api/pocetak":
        return {"instance": nazivi_instanci(), "vozila": VOZILA, "najvise_marketa": NAJVISE_MARKETA,
                "parametri": {a: {p: v[2] for p, v in lista.items()} for a, lista in PARAMETRI.items()}}
    if putanja == "/api/instanca":
        return instanca_za_stranicu(poznata(upit["ime"]))
    if putanja == "/api/stanje":
        with brava:
            for broj, pokretanje in pokretanja.values():
                if str(broj) == upit["broj"]:
                    return pokretanje.stanje()
        raise ValueError("Računanje je prekinuto, jer je isti algoritam pokrenut u drugom tabu.")
    if putanja == "/api/nova":
        return nova
    raise KeyError(putanja)


def odgovori_post(putanja, tijelo):
    if putanja == "/api/pokreni":
        algoritam = tijelo["algoritam"]
        parametri = procitaj_parametre(algoritam, tijelo.get("parametri", {}))
        ime = poznata(tijelo["ime"])
        with brava:
            if algoritam in pokretanja:
                pokretanja[algoritam][1].stani()
            broj = next(brojac)
            pokretanja[algoritam] = (broj, Pokretanje(ime, algoritam, parametri))
        return {"broj": broj}
    if putanja == "/api/stani":
        with brava:
            for algoritam, (broj, pokretanje) in list(pokretanja.items()):
                if broj in tijelo["brojevi"]:
                    pokretanje.stani()
                    del pokretanja[algoritam]
        return {}
    if putanja == "/api/putevi":
        return oblici_puta(poznata(tijelo["ime"]), tijelo["parovi"])
    if putanja == "/api/razmjesti":
        broj = int(tijelo["broj"])
        if not 1 <= broj <= NAJVISE_MARKETA:
            raise ValueError(f"Broj marketa mora biti od 1 do {NAJVISE_MARKETA}.")
        return mreza.slucajne_tacke(random.Random(), broj, tijelo["mjesta"])
    if putanja == "/api/nova":
        with brava:
            if nova["poruka"] and not nova["ime"] and not nova["neuspjeh"]:
                raise ValueError("Jedna nova instanca se već pravi.")
            nova.update(poruka="Provjeravam podatke", ime=None, neuspjeh=None)
        threading.Thread(target=napravi_u_pozadini, args=(tijelo,), daemon=True).start()
        return {}
    raise KeyError(putanja)


def odgovor(funkcija, *argumenti):
    """Poziva funkciju i vraća (HTTP kod, podaci). Grešku pretvara u poruku za stranicu."""
    try:
        return 200, funkcija(*argumenti)
    except ValueError as e:
        return 400, {"greska": str(e)}
    except KeyError as e:
        return 404, {"greska": f"Nema: {e}"}
    except Exception:
        traceback.print_exc()
        return 500, {"greska": "Greška na serveru, ispisana je u terminalu."}


def poznata(ime):
    """Ime instance dolazi iz preglednika, pa mora biti s liste, da se ne može otvoriti bilo koji fajl."""
    if ime not in [i for i, _ in nazivi_instanci()]:
        raise ValueError(f"Nepoznata instanca {ime}.")
    return ime


class Zahtjev(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(KORIJEN / "web"), **kwargs)

    def domaci(self):
        """Prima samo zahtjeve upućene na localhost, da tuđa stranica ne može preko svoje domene čitati server."""
        port = self.server.server_port
        if self.headers.get("Host") in (f"localhost:{port}", f"127.0.0.1:{port}"):
            return True
        self.posalji(403, b'{"greska": "Aplikacija radi samo na localhost."}')
        return False

    def do_GET(self):
        if not self.domaci():
            return
        adresa = urllib.parse.urlsplit(self.path)
        if adresa.path == "/putevi_bih.json":
            self.posalji(200, (KORIJEN / "data" / "putevi_bih.json").read_bytes())
        elif adresa.path.startswith("/api/"):
            self.odgovori(odgovori_get, adresa.path, dict(urllib.parse.parse_qsl(adresa.query)))
        else:
            super().do_GET()

    def do_POST(self):
        if not self.domaci():
            return
        # Druge stranice u pregledniku ne mogu poslati JSON na ovaj server bez dozvole, pa se samo on prima.
        if self.headers.get("Content-Type") != "application/json":
            return self.posalji(415, b'{"greska": "Ocekujem JSON."}')
        try:
            tijelo = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        except ValueError:
            return self.posalji(400, b'{"greska": "Neispravan JSON."}')
        self.odgovori(odgovori_post, self.path, tijelo)

    def odgovori(self, funkcija, *argumenti):
        kod, podaci = odgovor(funkcija, *argumenti)
        self.posalji(kod, json.dumps(podaci, ensure_ascii=False).encode())

    def posalji(self, kod, bajtovi):
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(bajtovi)))
        self.end_headers()
        self.wfile.write(bajtovi)

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")  # poslije izmjene koda preglednik ne drži staru stranicu
        super().end_headers()

    def log_message(self, *args):
        pass  # bez ispisa svakog zahtjeva; greške se ipak ispisuju


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    server = ThreadingHTTPServer(("127.0.0.1", port), Zahtjev)
    print(f"Aplikacija radi na http://localhost:{port}  (Ctrl+C za kraj)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
