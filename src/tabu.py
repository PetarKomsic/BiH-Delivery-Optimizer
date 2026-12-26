"""Tabu pretraga (Poglavlje 04, sekcija 7) na istom zapisu rješenja, potezima i ocjeni kao SA.

U svakoj iteraciji: napravi uzorak slučajnih dopustivih susjeda, idi u najboljeg dopustivog susjeda
koji nije zabranjen (i kad je gori od trenutnog), a zabrani potez koji bi ga poništio.
Zabranjen potez je ipak dozvoljen ako daje najbolje rješenje dosad (aspiracija).
"""
import random

from ocjena import ocijeni
from pocetno import pocetno_iz_json
from ruta import ucitaj_instancu
from sa import slucajni_susjed


def gdje_je(rjesenje):
    """Vraća rječnik: ID marketa -> redni broj rute u kojoj se nalazi."""
    mjesto = {}
    for r in range(len(rjesenje)):
        for market_id in rjesenje[r]["marketi"]:
            mjesto[market_id] = r
    return mjesto


def promjene(staro, novo):
    """Šta je potez promijenio. Vraća (dodano, uklonjeno), liste atributa oblika
    ("market", ID, ruta) = market je u toj ruti, ili ("tip", ruta, tip) = ruta ima taj tip."""
    prije = gdje_je(staro)
    poslije = gdje_je(novo)
    dodano = []
    uklonjeno = []
    for market_id, r in poslije.items():
        if prije[market_id] != r:
            dodano.append(("market", market_id, r))
            uklonjeno.append(("market", market_id, prije[market_id]))
    for r in range(len(staro)):
        if staro[r]["tip"] != novo[r]["tip"]:
            dodano.append(("tip", r, novo[r]["tip"]))
            uklonjeno.append(("tip", r, staro[r]["tip"]))
    return dodano, uklonjeno


def oblik(rjesenje):
    """Rješenje bez rednih brojeva ruta: sortirana lista (tip, marketi) nepraznih ruta.
    Dva rješenja s istim oblikom su isto rješenje, samo su vozila istog tipa zamijenila mjesta."""
    neprazne = []
    for ruta in rjesenje:
        if ruta["marketi"]:
            neprazne.append((ruta["tip"], ruta["marketi"]))
    return sorted(neprazne)


def tabu_pretraga(inst, pocetno, seed, max_ocjena, broj_kandidata=20, trajanje_tabu=20):
    """Vraća (najbolje rješenje, njegov trošak). Ocijeni najviše max_ocjena susjeda (i jednom početno rješenje),
    isto kao SA s toliko iteracija, da poređenje bude pošteno.

    Uzorak susjeda puni se dok se ne nađe broj_kandidata dopustivih, dozvoljenih susjeda.
    Većina susjeda je nedopustiva (na 100 marketa oko 92 %), pa bi u uzorku fiksne veličine
    ostalo jedan-dva dopustiva i "najbolji susjed" bi bio skoro slučajan.
    """
    rng = random.Random(seed)
    tipovi = list(inst["flota"])
    ocjena_pocetnog = ocijeni(inst, pocetno)
    if ocjena_pocetnog["greske"]:
        raise ValueError("Početno rješenje nije dopustivo.")
    trenutni = pocetno
    trenutni_oblik = oblik(pocetno)
    najbolji = pocetno
    najbolji_trosak = ocjena_pocetnog["trosak"]
    tabu = {}  # atribut -> zadnja iteracija u kojoj je zabranjen
    # Potez unutar jedne rute ne mijenja nijedan atribut, pa se pamte i zadnja rješenja.
    nedavni = []
    broj_ocjena = 0
    iteracija = 0

    while broj_ocjena < max_ocjena:
        izabran = None  # najbolji kandidat u ovoj iteraciji
        izabran_trosak = None
        nadjeno = 0
        while nadjeno < broj_kandidata and broj_ocjena < max_ocjena:
            susjed = slucajni_susjed(trenutni, rng, tipovi)
            broj_ocjena += 1  # broji se svaki susjed, i odbačen, pa petlja uvijek završi
            ocjena = ocijeni(inst, susjed)
            if ocjena["greske"]:
                continue
            susjed_oblik = oblik(susjed)
            if susjed_oblik == trenutni_oblik:
                continue  # isto rješenje, nije pravi korak
            dodano, uklonjeno = promjene(trenutni, susjed)
            zabranjen = susjed_oblik in nedavni
            for atribut in dodano:
                if tabu.get(atribut, -1) >= iteracija:
                    zabranjen = True
            if zabranjen and ocjena["trosak"] >= najbolji_trosak:
                continue  # aspiracija: zabranjen prolazi samo ako je najbolji dosad
            nadjeno += 1
            if izabran is None or ocjena["trosak"] < izabran_trosak:
                izabran = susjed
                izabran_trosak = ocjena["trosak"]
                izabran_oblik = susjed_oblik
                izabran_uklonjeno = uklonjeno
        if izabran is None:
            break  # budžet je potrošen, a kandidata nema

        # U najboljeg kandidata idemo i kad je gori od trenutnog rješenja.
        nedavni.append(trenutni_oblik)
        if len(nedavni) > trajanje_tabu:
            nedavni.pop(0)
        trenutni = izabran
        trenutni_oblik = izabran_oblik
        # Market ne smije nazad u staru rutu, a ruta ne smije nazad na stari tip.
        for atribut in izabran_uklonjeno:
            tabu[atribut] = iteracija + trajanje_tabu
        if izabran_trosak < najbolji_trosak:
            najbolji = izabran
            najbolji_trosak = izabran_trosak
        iteracija += 1
    return najbolji, najbolji_trosak


def test_promjene():
    """Premještanje marketa B iz rute 0 u rutu 1 i promjena tipa rute 1."""
    staro = [{"tip": "kombi", "marketi": ["A", "B"]}, {"tip": "kombi", "marketi": ["C"]}]
    novo = [{"tip": "kombi", "marketi": ["A"]}, {"tip": "kamion", "marketi": ["C", "B"]}]
    dodano, uklonjeno = promjene(staro, novo)
    assert dodano == [("market", "B", 1), ("tip", 1, "kamion")], dodano
    assert uklonjeno == [("market", "B", 0), ("tip", 1, "kombi")], uklonjeno


def test_oblik():
    """Zamijenjena mjesta dvije rute istog tipa su isto rješenje, a drugi redoslijed u ruti nije."""
    a = [{"tip": "kombi", "marketi": ["A", "B"]}, {"tip": "kombi", "marketi": []}, {"tip": "kombi", "marketi": ["C"]}]
    b = [{"tip": "kombi", "marketi": ["C"]}, {"tip": "kombi", "marketi": ["A", "B"]}, {"tip": "kombi", "marketi": []}]
    c = [{"tip": "kombi", "marketi": ["B", "A"]}, {"tip": "kombi", "marketi": []}, {"tip": "kombi", "marketi": ["C"]}]
    assert oblik(a) == oblik(b)
    assert oblik(a) != oblik(c)


if __name__ == "__main__":
    test_promjene()
    test_oblik()
    inst = ucitaj_instancu("logistika_30.json")
    najbolji, trosak = tabu_pretraga(inst, pocetno_iz_json(inst), seed=1, max_ocjena=30000)
    greske = ocijeni(inst, najbolji)["greske"]
    if greske:
        print("NEUSPJEH: konačno rješenje krši ograničenja:")
        for g in greske:
            print("  -", g)
    else:
        print(f"Dopustivo rješenje, trošak {trosak:.2f} BAM")
