"""Provjera programa za eksperimente lažnim algoritmom.

Lažni algoritam i lažna ocjena postoje samo da se provjere "cijevi"
(pokretanje, sažetak, tabele). Ocjena ovdje NE provjerava prozore ni kapacitet;
pravu ocjenu daje Petrov ruta.py.
Pokretanje: python provjere/provjera_eksperimenti.py
"""

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from benchmark import ucitaj_benchmark
from eksperimenti import pokreni, sazmi, tabela_benchmark, tabela_markdown


def lazni_algoritam(inst, seed, max_evaluacija):
    """Nasumično ispremiješa kupce i reže ih u rute po 10."""
    rng = random.Random(seed)
    ids = [m["id"] for m in inst["marketi"]]
    rng.shuffle(ids)
    tip = next(iter(inst["flota"]))
    return [{"tip": tip, "marketi": ids[i:i + 10]} for i in range(0, len(ids), 10)]


def mnogo_ruta(inst, seed, max_evaluacija):
    """Rute po 5 kupaca, tj. 20 vozila, da tabela pokaže razliku u broju vozila."""
    ids = [m["id"] for m in inst["marketi"]]
    tip = next(iter(inst["flota"]))
    return [{"tip": tip, "marketi": ids[i:i + 5]} for i in range(0, len(ids), 5)]


def algoritam_koji_zaboravi_kupca(inst, seed, max_evaluacija):
    rjesenje = lazni_algoritam(inst, seed, max_evaluacija)
    rjesenje[0]["marketi"].pop()
    return rjesenje


def lazna_ocjena(inst, rjesenje):
    d = inst["udaljenosti"]
    trosak = udaljenost = 0.0
    posjeceni = []
    for ruta in rjesenje:
        put = [0] + [inst["indeks"][m] for m in ruta["marketi"]] + [0]
        km = sum(d[a][b] for a, b in zip(put, put[1:]))
        udaljenost += km
        vozilo = inst["flota"][ruta["tip"]]
        trosak += vozilo["fiksni_trosak_bam"] + vozilo["trosak_po_km"] * km
        posjeceni += ruta["marketi"]
    greske = []
    if len(posjeceni) != len(inst["marketi"]):
        greske.append("Nisu posjećeni svi kupci.")
    return {"trosak": trosak, "udaljenost": udaljenost, "greske": greske}


if __name__ == "__main__":
    greske = []
    inst = ucitaj_benchmark("R101a")

    a = pokreni("lazni", lazni_algoritam, lazna_ocjena, inst, [1, 2, 3], 1000)
    b = pokreni("lazni", lazni_algoritam, lazna_ocjena, inst, [1, 2, 3], 1000)
    if [r["trosak"] for r in a] != [r["trosak"] for r in b]:
        greske.append("Isti seed ne daje isti rezultat.")

    s = sazmi(a)
    if s["dopustivih"] != 3 or not s["najbolji"] <= s["prosjek"] <= s["najgori"]:
        greske.append(f"Pogrešan sažetak: {s}")

    neuspjeh = pokreni("zaboravlja", algoritam_koji_zaboravi_kupca, lazna_ocjena, inst, [1, 2], 1000)
    s2 = sazmi(neuspjeh)
    if s2["dopustivih"] != 0 or s2["prosjek"] is not None:
        greske.append("Nedopustivo rješenje je ušlo u prosjek.")

    solomon = pokreni("mnogo_ruta", mnogo_ruta, lazna_ocjena, ucitaj_benchmark("C101"), [1], 1000)
    sve = a + neuspjeh + solomon
    print(tabela_markdown(sve))
    print()
    tb = tabela_benchmark(sve)
    print(tb)
    if "neuspjeh" not in tb or "+10 vozila" not in tb:
        greske.append("Tabela benchmarka ne prikazuje neuspjeh ili razliku u vozilima.")

    if greske:
        print("\nProvjera NIJE prošla:")
        for g in greske:
            print(" -", g)
        sys.exit(1)
    print("\nSve provjere programa za eksperimente prošle.")
