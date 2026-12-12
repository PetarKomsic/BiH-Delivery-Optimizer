import math
import random
from ocjena import ocijeni
from susjedi import zamjena
from ruta import ucitaj_instancu
def simulirano_kaljenje(inst, pocetno, seed, iteracije):
    rng = random.Random(seed)
    trenutni = pocetno
    trenutni_trosak = ocijeni(inst, pocetno)["trosak"]

    najbolji = trenutni
    najbolji_trosak = trenutni_trosak

    T = 100

    for i in range(iteracije):
        T*=0.999
        novi = zamjena(trenutni, rng)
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

    najbolji, trosak = simulirano_kaljenje(inst, pocetno, seed=1, iteracije=5000)
    print(f"{trosak:.2f}", ocijeni(inst, najbolji)["greske"])
