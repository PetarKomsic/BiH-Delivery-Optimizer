import random


def kopija(rjesenje):
    """Nova lista ruta s novim listama marketa. Brže od copy.deepcopy, koji je trošio oko 40 % vremena."""
    return [{"tip": ruta["tip"], "marketi": ruta["marketi"][:]} for ruta in rjesenje]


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
    neprazne = []
    for i in range(len(plan)):
        if plan[i]["marketi"]:
            neprazne.append(i)
    r1 = rng.choice(neprazne)
    m1 = rng.randrange(len(plan[r1]["marketi"]))
    market = plan[r1]["marketi"].pop(m1)
    r2 = rng.randrange(len(plan))
    m2 = rng.randrange(len(plan[r2]["marketi"]) + 1)
    plan[r2]["marketi"].insert(m2, market)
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
    print("susjedi: OK")
