"""Aplikacija bez servera, za GitHub Pages: isti Python kod radi u pregledniku pomoću Pyodidea.

Pyodide je Python preveden u WebAssembly. web/python_radnik.js učita projekat i poziva funkcije ispod.
Podaci u oba smjera idu kao JSON tekst, a javi(tekst) šalje poruku stranici dok funkcija još radi.
U pregledniku nema procesa, niti ni mrežnih priključaka, pa se zamjenjuju samo ta tri dijela.
"""
import json
import urllib.error
import urllib.request
from io import BytesIO
from urllib.parse import parse_qsl, urlsplit

import js  # postoji samo u Pyodideu
from pyodide.ffi import JsException, to_js

import aplikacija
import pokretanje


def odgovori(adresa, tijelo):
    """Isto što i server za zahtjev na adresu. Vraća [HTTP kod, podaci]."""
    if tijelo is None:
        dijelovi = urlsplit("/" + adresa)
        upit = dict(parse_qsl(dijelovi.query))
        return json.dumps(aplikacija.odgovor(aplikacija.odgovori_get, dijelovi.path, upit))
    return json.dumps(aplikacija.odgovor(aplikacija.odgovori_post, "/" + adresa, json.loads(tijelo)))


class Red:
    """Umjesto reda između procesa: poruka iz algoritma ide odmah stranici."""

    def __init__(self, javi):
        self.javi = javi

    def put(self, poruka):
        self.javi(json.dumps(poruka))

    def empty(self):
        return True


def pokreni(tijelo, javi):
    zahtjev = json.loads(tijelo)
    red = Red(javi)
    try:
        parametri = pokretanje.procitaj_parametre(zahtjev["algoritam"], zahtjev["parametri"])
    except ValueError as e:
        return red.put({"neuspjeh": str(e)})
    pokretanje._radnik(red, zahtjev["ime"], zahtjev["algoritam"], parametri)


class StanjeNove(dict):
    """Rječnik aplikacija.nova koji svaku promjenu javlja stranici."""

    def __init__(self, javi):
        super().__init__(poruka="", ime=None, neuspjeh=None)
        self.javi = javi

    def __setitem__(self, kljuc, vrijednost):
        self.update(**{kljuc: vrijednost})

    def update(self, **izmjene):
        super().update(**izmjene)
        self.javi(json.dumps(self))


def nova(tijelo, javi):
    aplikacija.nova = StanjeNove(javi)
    aplikacija.napravi_u_pozadini(json.loads(tijelo))


def urlopen(zahtjev, timeout=60):
    """Zamjena za urllib.request.urlopen: preglednik dozvoljava samo svoje zahtjeve (XMLHttpRequest)."""
    xhr = js.XMLHttpRequest.new()
    xhr.open(zahtjev.get_method(), zahtjev.full_url, False)  # False: Python čeka odgovor
    xhr.responseType = "arraybuffer"
    xhr.timeout = timeout * 1000
    for ime, vrijednost in zahtjev.header_items():
        if ime.lower() != "user-agent":  # to zaglavlje postavlja sam preglednik
            xhr.setRequestHeader(ime, vrijednost)
    try:
        xhr.send(to_js(zahtjev.data) if zahtjev.data else None)
    except JsException as e:
        raise urllib.error.URLError("nema odgovora") from e
    odgovor = BytesIO(xhr.response.to_bytes())
    if xhr.status >= 400:
        raise urllib.error.HTTPError(zahtjev.full_url, xhr.status, xhr.statusText, None, odgovor)
    return odgovor


urllib.request.urlopen = urlopen
