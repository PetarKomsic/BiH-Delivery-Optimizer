import copy
import math
import random
from ocjena import ocijeni
from ruta import ucitaj_instancu
from susjedi import zamjena, premjestanje, promjena_tipa

def dodaj_prazne_rute(inst, rjesenje):
    """Dodaje praznu rutu za svako vozilo koje rješenje ne koristi."""
    plan = copy.deepcopy(rjesenje)
    for tip, vozilo in inst["flota"].items():
        koristeno = len([r for r in plan if tip==r["tip"]])
        slobodno = vozilo["broj"] - koristeno
        for _ in range(slobodno):
            plan.append({"tip": tip,"marketi": []})
    return plan


def simulirano_kaljenje(inst, pocetno, seed, iteracije):
    rng = random.Random(seed)
    tipovi = list(inst["flota"])
    trenutni = pocetno
    trenutni_trosak = ocijeni(inst, pocetno)["trosak"]

    najbolji = trenutni
    najbolji_trosak = trenutni_trosak

    T = 100

    for i in range(iteracije):
        T*=0.999
        potez = rng.choice(["zamjena", "premjestanje", "tip"])
        if potez == "zamjena":
            novi = zamjena(trenutni, rng)
        elif potez == "premjestanje":
            novi = premjestanje(trenutni, rng)
        else:
            novi = promjena_tipa(trenutni, rng, tipovi)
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
    najbolji, trosak = simulirano_kaljenje(inst, pocetno, seed=1, iteracije=5000)
    print(f"{trosak:.2f}", ocijeni(inst, najbolji)["greske"])
