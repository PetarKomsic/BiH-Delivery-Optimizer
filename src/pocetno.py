"""Početno rješenje, od kojeg kreću SA i tabu pretraga.

Za vlastite instance čita se iz JSON-a, a za nove i benchmark instance pravi se pohlepno.
"""
import copy

from ruta import simuliraj_rutu


def broj_ruta(rute, tip):
    """Koliko ruta u listi vozi vozilo zadanog tipa."""
    broj = 0
    for ruta in rute:
        if ruta["tip"] == tip:
            broj += 1
    return broj


def dodaj_prazne_rute(inst, rjesenje):
    """Dodaje praznu rutu za svako vozilo koje rješenje ne koristi."""
    plan = copy.deepcopy(rjesenje)
    for tip, vozilo in inst["flota"].items():
        slobodno = vozilo["broj"] - broj_ruta(plan, tip)
        for _ in range(slobodno):
            plan.append({"tip": tip, "marketi": []})
    return plan


def pocetno_iz_json(inst):
    """Početno rješenje iz JSON-a plus prazne rute za neiskorištena vozila."""
    rute = []
    for ruta in inst["pocetne_rute"]:
        marketi = []
        for dostava in ruta["dostave"]:
            marketi.append(dostava["id"])
        rute.append({"tip": ruta["tip"], "marketi": marketi})
    return dodaj_prazne_rute(inst, rute)


def tipovi_u_floti(inst):
    """Tipovi vozila koje firma ima. Kod nove instance broj još ne mora biti zadan."""
    tipovi = []
    for tip, vozilo in inst["flota"].items():
        if "broj" in vozilo and vozilo["broj"] == 0:
            continue
        tipovi.append(tip)
    return tipovi


def provjeri_pristup(inst, tipovi):
    """Prekida s greškom ako do nekog marketa ne smije nijedno vozilo iz flote."""
    for market in inst["marketi"]:
        ima_vozilo = False
        for tip in market["dozvoljena_vozila"]:
            if tip in tipovi:
                ima_vozilo = True
        if not ima_vozilo:
            dozvoljena = " ili ".join(market["dozvoljena_vozila"])
            raise ValueError(f"Market {market['id']} prima samo {dozvoljena}, a takvog vozila nema u floti.")


def najvece_vozilo(inst, tipovi):
    """Tip vozila s najvećim kapacitetom."""
    najveci = tipovi[0]
    for tip in tipovi:
        if inst["flota"][tip]["kapacitet_kg"] > inst["flota"][najveci]["kapacitet_kg"]:
            najveci = tip
    return najveci


def najbolji_sljedeci(inst, tip, ruta, kandidati):
    """Market kod kojeg istovar može najranije početi ako se doda na kraj rute.
    Vraća None ako nijedan kandidat ne može u rutu."""
    najbolji = None
    najraniji = None
    for market_id in kandidati:
        rezultat = simuliraj_rutu(inst, tip, ruta + [market_id])
        if rezultat["greske"]:
            continue
        zadnja_dostava = rezultat["dostave"][-1]
        pocetak = zadnja_dostava["pocetak_istovara_s"]
        if najbolji is None or pocetak < najraniji:
            najbolji = market_id
            najraniji = pocetak
    return najbolji


def najjeftinije_vozilo(inst, tipovi, marketi):
    """Tip vozila koji istu rutu vozi bez greške i uz najmanji trošak."""
    najbolji_tip = None
    najmanji_trosak = None
    for tip in tipovi:
        rezultat = simuliraj_rutu(inst, tip, marketi)
        if rezultat["greske"]:
            continue
        if najbolji_tip is None or rezultat["trosak_bam"] < najmanji_trosak:
            najbolji_tip = tip
            najmanji_trosak = rezultat["trosak_bam"]
    return najbolji_tip


def konstruisi_pocetno(inst):
    """Pohlepno pravi dopustivo rješenje, rutu po rutu.

    Dok ima marketa do kojih smije samo kombi, nova ruta je kombi i počinje jednim od njih.
    Ostale rute počinju najvećim vozilom. Ruta se puni dok u nju staje još neki market.
    """
    tipovi = tipovi_u_floti(inst)
    provjeri_pristup(inst, tipovi)
    najveci = najvece_vozilo(inst, tipovi)

    neposjeceni = []
    for market in inst["marketi"]:
        neposjeceni.append(market["id"])

    rute = []
    while neposjeceni:
        samo_kombi = []
        for market_id in neposjeceni:
            if inst["market_po_id"][market_id]["dozvoljena_vozila"] == ["kombi"]:
                samo_kombi.append(market_id)
        if samo_kombi:
            tip = "kombi"
            kandidati = samo_kombi
        else:
            tip = najveci
            kandidati = neposjeceni

        ruta = []
        sljedeci = najbolji_sljedeci(inst, tip, ruta, kandidati)
        if sljedeci is None:
            raise ValueError(f"Nijedan od marketa {kandidati} ne može u novu rutu tipa {tip}.")
        while sljedeci is not None:
            ruta.append(sljedeci)
            neposjeceni.remove(sljedeci)
            sljedeci = najbolji_sljedeci(inst, tip, ruta, neposjeceni)

        if tip == najveci:
            tip = najjeftinije_vozilo(inst, tipovi, ruta)
        rute.append({"tip": tip, "marketi": ruta})
    return rute
