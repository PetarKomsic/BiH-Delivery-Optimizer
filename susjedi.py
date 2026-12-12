import copy
import random
def zamjena(rjesenje, rng):
    plan = copy.deepcopy(rjesenje)
    r1 = rng.randrange(len(plan))
    m1 = rng.randrange(len(plan[r1]["marketi"]))
    r2 = rng.randrange(len(plan))
    m2 = rng.randrange(len(plan[r2]["marketi"]))
    plan[r1]["marketi"][m1],plan[r2]["marketi"][m2] = plan[r2]["marketi"][m2],plan[r1]["marketi"][m1]
    return plan
if __name__ == "__main__":
    rjesenje = [
        {"tip": "kombi", "marketi": ["A", "B", "C"]},
        {"tip": "kamion", "marketi": ["D", "E"]},
    ]
    rng = random.Random(1)
    print(zamjena(rjesenje, rng))
    print(rjesenje)