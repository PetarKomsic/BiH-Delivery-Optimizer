import random


def kopija(rjesenje):
    """Nova lista ruta s novim listama marketa. Brže od copy.deepcopy, koji je trošio oko 40 % vremena."""
    return [{"tip": ruta["tip"], "marketi": ruta["marketi"][:]} for ruta in rjesenje]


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
    plan = kopija(rjesenje)
    neprazne = [i for i in range(len(plan)) if plan[i]["marketi"]]
    r1 = rng.choice(neprazne)
    m1 = rng.randrange(len(plan[r1]["marketi"]))
    r2 = rng.choice(neprazne)
    m2 = rng.randrange(len(plan[r2]["marketi"]))
    plan[r1]["marketi"][m1], plan[r2]["marketi"][m2] = plan[r2]["marketi"][m2], plan[r1]["marketi"][m1]
    return plan

def premjestanje(rjesenje, rng):
    plan = kopija(rjesenje)
    neprazne, prazne = neprazne_i_prazne(plan)
    r1 = rng.choice(neprazne)
    m1 = rng.randrange(len(plan[r1]["marketi"]))
    market = plan[r1]["marketi"].pop(m1)
    r2 = rng.choice(neprazne + prazne)
    m2 = rng.randrange(len(plan[r2]["marketi"]) + 1)
    plan[r2]["marketi"].insert(m2, market)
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
    plan = kopija(rjesenje)
    neprazne = [i for i in range(len(plan)) if plan[i]["marketi"]]
    r = rng.choice(neprazne)
    drugi_tipovi = [t for t in tipovi if t != plan[r]["tip"]]
    plan[r]["tip"] = rng.choice(drugi_tipovi)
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
        assert sorted(svi) == ["A", "B", "C"], novo  # nijedan market nije izgubljen ni dupliran
    print("susjedi: OK")
