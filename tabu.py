"""Tabu pretraga (Poglavlje 04, sekcija 7) na istom zapisu rješenja, potezima i ocjeni kao SA.

U svakoj iteraciji: napravi uzorak slučajnih dopustivih susjeda, idi u najboljeg dopustivog susjeda
koji nije zabranjen (i kad je gori od trenutnog), a zabrani potez koji bi ga poništio.
Zabranjen potez je ipak dozvoljen ako daje najbolje rješenje dosad (aspiracija).
"""
import random

from ocjena import ocijeni
from ruta import ucitaj_instancu
from sa import dodaj_prazne_rute, slucajni_susjed


def gdje_je(rjesenje):
    """Vraća rječnik: ID marketa -> redni broj rute u kojoj se nalazi."""
    mjesto = {}
    for r, ruta in enumerate(rjesenje):
        for market_id in ruta["marketi"]:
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
    return sorted((ruta["tip"], ruta["marketi"]) for ruta in rjesenje if ruta["marketi"])


def tabu_pretraga(inst, pocetno, seed, max_ocjena, broj_kandidata=20, trajanje_tabu=20):
    """Vraća (najbolje rješenje, njegov trošak). Troši najviše max_ocjena poziva funkcije ocijeni,
    isto kao SA s toliko iteracija, da poređenje bude pošteno.

    Uzorak susjeda puni se dok se ne nađe broj_kandidata dopustivih, dozvoljenih susjeda.
    Oko 94 % susjeda je nedopustivo, pa bi u uzorku fiksne veličine (npr. 30) ostalo
    jedan-dva dopustiva i "najbolji susjed" bi bio praktično slučajan.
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
    # Tabu lista: atribut -> zadnja iteracija u kojoj je zabranjeno vratiti ga.
    tabu = {}
    # Zadnja rješenja u kojima smo bili. Potez unutar jedne rute ne mijenja nijedan atribut,
    # pa bez ove liste ne bi nikad bio zabranjen i pretraga bi ga mogla odmah poništiti.
    nedavni = []
    broj_ocjena = 0
    iteracija = 0

    while broj_ocjena < max_ocjena:
        izabran = None  # (trošak, susjed, uklonjeni atributi, oblik)
        nadjeno = 0
        while nadjeno < broj_kandidata and broj_ocjena < max_ocjena:
            susjed = slucajni_susjed(trenutni, rng, tipovi)
            broj_ocjena += 1  # broji se i susjed bez promjene, kao kod SA, pa petlja uvijek završi
            ocjena = ocijeni(inst, susjed)
            if ocjena["greske"]:
                continue  # nedopustive odbacujemo, isto kao SA
            # Potez koji vrati isto rješenje (zamjena marketa sa samim sobom ili zamjena dvije cijele
            # rute istog tipa) nije pravi korak: uvijek je dopustiv i pobijedio bi svakog goreg susjeda.
            susjed_oblik = oblik(susjed)
            if susjed_oblik == trenutni_oblik:
                continue
            dodano, uklonjeno = promjene(trenutni, susjed)
            zabranjen = susjed_oblik in nedavni
            for atribut in dodano:
                if tabu.get(atribut, -1) >= iteracija:
                    zabranjen = True
            # Aspiracija: zabranjen potez prolazi samo ako daje najbolje rješenje dosad.
            if zabranjen and ocjena["trosak"] >= najbolji_trosak:
                continue
            nadjeno += 1
            if izabran is None or ocjena["trosak"] < izabran[0]:
                izabran = (ocjena["trosak"], susjed, uklonjeno, susjed_oblik)
        if izabran is None:
            break  # budžet je potrošen prije nego što je nađen ijedan kandidat

        # U najboljeg kandidata idemo i kad je gori od trenutnog rješenja.
        nedavni.append(trenutni_oblik)
        if len(nedavni) > trajanje_tabu:
            nedavni.pop(0)  # pamti se samo zadnjih trajanje_tabu rješenja
        trosak, trenutni, uklonjeno, trenutni_oblik = izabran
        # Zabrani vraćanje: market ne smije nazad u staru rutu, ruta ne smije nazad na stari tip.
        for atribut in uklonjeno:
            tabu[atribut] = iteracija + trajanje_tabu
        if trosak < najbolji_trosak:
            najbolji = trenutni
            najbolji_trosak = trosak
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
    pocetno = []
    for r in inst["pocetne_rute"]:
        pocetno.append({"tip": r["tip"], "marketi": [d["id"] for d in r["dostave"]]})
    pocetno = dodaj_prazne_rute(inst, pocetno)
    najbolji, trosak = tabu_pretraga(inst, pocetno, seed=1, max_ocjena=30000)
    greske = ocijeni(inst, najbolji)["greske"]
    if greske:
        print("NEUSPJEH: konačno rješenje krši ograničenja:")
        for g in greske:
            print("  -", g)
    else:
        print(f"Dopustivo rješenje, trošak {trosak:.2f} BAM")
