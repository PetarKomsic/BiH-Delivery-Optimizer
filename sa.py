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
        raise ValueError("Nijedan dopustiv gori susjed, ne mogu procijeniti T0.")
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

if __name__ == "__main__":
    inst = ucitaj_instancu("logistika_30.json")
    pocetno = []
    for r in inst["pocetne_rute"]:
        market_ids = []
        for dostava in r["dostave"]:
            market_ids.append(dostava["id"])
        pocetno.append({"tip": r["tip"], "marketi": market_ids})
    pocetno = dodaj_prazne_rute(inst, pocetno)
    print(len(pocetno), "ruta u planu")
    iteracije = 200000
    T0 = procijeni_T0(inst, pocetno, random.Random(1))
    T_kraj = 1
    alfa = (T_kraj / T0) ** (1 / iteracije)
    print(f"T0 = {T0:.1f}, alfa = {alfa:.5f}")
    najbolji, trosak = simulirano_kaljenje(inst, pocetno, seed=1, iteracije=iteracije, T0=T0, alfa=alfa)
    greske = ocijeni(inst, najbolji)["greske"]
    if greske:
        print("NEUSPJEH: konačno rješenje krši ograničenja:")
        for g in greske:
            print("  -", g)
    else:
        print(f"Dopustivo rješenje, trošak {trosak:.2f} BAM")
