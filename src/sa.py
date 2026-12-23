import copy
import math
import random
from ocjena import ocijeni
from ruta import ucitaj_instancu
from susjedi import zamjena, premjestanje, promjena_tipa, razmjena_repova

def dodaj_prazne_rute(inst, rjesenje):
    """Dodaje praznu rutu za svako vozilo koje rješenje ne koristi."""
    plan = copy.deepcopy(rjesenje)
    for tip, vozilo in inst["flota"].items():
        koristeno = len([r for r in plan if tip==r["tip"]])
        slobodno = vozilo["broj"] - koristeno
        for _ in range(slobodno):
            plan.append({"tip": tip,"marketi": []})
    return plan

def slucajni_susjed(rjesenje, rng, tipovi):
    """Bira jedan od poteza s jednakom vjerovatnoćom i vraća novog susjeda."""
    potezi = ["zamjena", "premjestanje", "repovi"]
    if len(tipovi) > 1:  # Solomonove instance imaju samo jedan tip vozila, pa nema šta da se mijenja
        potezi.append("tip")
    potez = rng.choice(potezi)
    if potez == "zamjena":
        return zamjena(rjesenje, rng)
    elif potez == "premjestanje":
        return premjestanje(rjesenje, rng)
    elif potez == "repovi":
        return razmjena_repova(rjesenje, rng)
    else:
        return promjena_tipa(rjesenje, rng, tipovi)

def procijeni_T0(inst, pocetno, rng, p0=0.5, uzoraka=1000):
    """T0 tako da se prosječno pogoršanje na početku prihvati s vjerovatnoćom p0."""
    tipovi = list(inst["flota"])
    trosak_pocetnog = ocijeni(inst, pocetno)["trosak"]
    pogorsanja = []
    for _ in range(uzoraka):
        novi = slucajni_susjed(pocetno, rng, tipovi)
        ocjena = ocijeni(inst, novi)
        if not ocjena["greske"] and ocjena["trosak"] > trosak_pocetnog:
            pogorsanja.append(ocjena["trosak"] - trosak_pocetnog)
    if not pogorsanja:
        return 1  # nema dopustivog goreg susjeda (npr. nekoliko marketa samo za kombi), pa nema iz čega procijeniti
    prosjek = sum(pogorsanja) / len(pogorsanja)
    return -prosjek / math.log(p0)


def simulirano_kaljenje(inst, pocetno, seed, iteracije, T0, alfa):
    rng = random.Random(seed)
    tipovi = list(inst["flota"])
    ocjena_pocetnog = ocijeni(inst, pocetno)
    if ocjena_pocetnog["greske"]:
        raise ValueError("Početno rješenje nije dopustivo.")
    trenutni = pocetno
    trenutni_trosak = ocjena_pocetnog["trosak"]
    najbolji = trenutni
    najbolji_trosak = trenutni_trosak
    T = T0
    for i in range(iteracije):
        T*=alfa
        novi = slucajni_susjed(trenutni, rng, tipovi)
        ocjena = ocijeni(inst, novi)
        if ocjena["greske"]:
            continue
        delta = ocjena["trosak"] - trenutni_trosak
        if delta <= 0 or rng.random()<math.exp(-delta/T):
            trenutni = novi
            trenutni_trosak = ocjena["trosak"]
            if trenutni_trosak < najbolji_trosak:
                najbolji = trenutni
                najbolji_trosak = trenutni_trosak
    return najbolji, najbolji_trosak


def pokreni_sa(inst, pocetno, seed, budzet, p0=0.2, T_kraj=1):
    """Cijeli SA uz najviše budzet ocjena susjeda, isto kao tabu: ocjene za procjenu T0 se odbijaju.
    Alfa je izabrana tako da temperatura na kraju bude T_kraj. Vraća (rješenje, trošak)."""
    uzoraka = 1000
    T0 = procijeni_T0(inst, pocetno, random.Random(seed), p0, uzoraka)
    iteracije = budzet - uzoraka - 1  # procijeni_T0 ocijeni i početno rješenje
    alfa = (T_kraj / T0) ** (1 / iteracije)
    return simulirano_kaljenje(inst, pocetno, seed, iteracije, T0, alfa)


def pocetno_iz_json(inst):
    """Početno rješenje iz JSON-a plus prazne rute za neiskorištena vozila."""
    rute = []
    for r in inst["pocetne_rute"]:
        rute.append({"tip": r["tip"], "marketi": [d["id"] for d in r["dostave"]]})
    return dodaj_prazne_rute(inst, rute)


if __name__ == "__main__":
    inst = ucitaj_instancu("logistika_30.json")
    najbolji, trosak = pokreni_sa(inst, pocetno_iz_json(inst), seed=1, budzet=200000)
    greske = ocijeni(inst, najbolji)["greske"]
    if greske:
        print("NEUSPJEH: konačno rješenje krši ograničenja:")
        for g in greske:
            print("  -", g)
    else:
        print(f"Dopustivo rješenje, trošak {trosak:.2f} BAM")
