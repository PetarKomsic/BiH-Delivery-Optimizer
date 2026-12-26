import random


def kopija(rjesenje):
    """Nova lista ruta s novim listama marketa. Mnogo brže od copy.deepcopy."""
    plan = []
    for ruta in rjesenje:
        plan.append({"tip": ruta["tip"], "marketi": ruta["marketi"][:]})
    return plan


def neprazne_i_prazne(plan):
    """Vraća (redni brojevi ruta s marketima, po jedna prazna ruta za svaki tip vozila).

    Prazne rute istog tipa su iste, pa je dovoljna jedna. Inače na instancama s velikom
    flotom (Liu-Shen) skoro svaki potez otvara novo vozilo umjesto da popravlja rute.
    """
    neprazne = []
    prazne = {}  # tip -> redni broj prazne rute
    for i in range(len(plan)):
        if plan[i]["marketi"]:
            neprazne.append(i)
        else:
            prazne[plan[i]["tip"]] = i
    return neprazne, list(prazne.values())


def zamjena(rjesenje, rng):
    """Dva slučajna marketa zamijene mjesta, u istoj ruti ili između dvije rute."""
    plan = kopija(rjesenje)
    neprazne = []
    for ruta in plan:
        if ruta["marketi"]:
            neprazne.append(ruta["marketi"])
    a = rng.choice(neprazne)  # a i b su liste iz plana, pa se njihovom izmjenom mijenja i plan
    i = rng.randrange(len(a))
    b = rng.choice(neprazne)
    j = rng.randrange(len(b))
    a[i], b[j] = b[j], a[i]
    return plan


def premjestanje(rjesenje, rng):
    """Jedan slučajan market prelazi na slučajno mjesto u istoj ili drugoj ruti, ili u prazno vozilo."""
    plan = kopija(rjesenje)
    neprazne, prazne = neprazne_i_prazne(plan)
    a = plan[rng.choice(neprazne)]["marketi"]
    market = a.pop(rng.randrange(len(a)))
    b = plan[rng.choice(neprazne + prazne)]["marketi"]
    b.insert(rng.randrange(len(b) + 1), market)  # + 1: može i na kraj rute
    return plan


def razmjena_repova(rjesenje, rng):
    """Presiječe dvije rute i zamijeni im krajeve: A1+A2, B1+B2 -> A1+B2, B1+A2.

    Pomjera više marketa odjednom, pa može spojiti dvije rute ili podijeliti jednu (s praznom).
    Smjer vožnje se ne obrće, što je važno jer matrice nisu simetrične.
    """
    plan = kopija(rjesenje)
    neprazne, prazne = neprazne_i_prazne(plan)
    r1 = rng.choice(neprazne)
    r2 = rng.choice(neprazne + prazne)
    if r1 == r2:
        return plan
    a = plan[r1]["marketi"]
    b = plan[r2]["marketi"]
    i = rng.randrange(len(a) + 1)
    j = rng.randrange(len(b) + 1)
    plan[r1]["marketi"] = a[:i] + b[j:]
    plan[r2]["marketi"] = b[:j] + a[i:]
    return plan


def promjena_tipa(rjesenje, rng, tipovi):
    """Jedna slučajna ruta dobija vozilo drugog tipa."""
    plan = kopija(rjesenje)
    neprazne = []
    for ruta in plan:
        if ruta["marketi"]:
            neprazne.append(ruta)
    izabrana = rng.choice(neprazne)
    drugi_tipovi = []
    for tip in tipovi:
        if tip != izabrana["tip"]:
            drugi_tipovi.append(tip)
    izabrana["tip"] = rng.choice(drugi_tipovi)
    return plan


if __name__ == "__main__":
    rng = random.Random(1)
    s_praznom = [
        {"tip": "kamion", "marketi": []},
        {"tip": "kombi", "marketi": ["A", "B"]},
        {"tip": "kombi", "marketi": ["C"]},
    ]
    for _ in range(100):
        zamjena(s_praznom, rng)
        premjestanje(s_praznom, rng)
        promjena_tipa(s_praznom, rng, ["kombi", "kamion"])
        novo = razmjena_repova(s_praznom, rng)
        svi = []
        for ruta in novo:
            svi.extend(ruta["marketi"])
        assert sorted(svi) == ["A", "B", "C"], novo
    print("susjedi: OK")
