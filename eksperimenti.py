"""Pokretanje algoritama više puta i pravljenje tabela za seminarski rad.

Ovaj fajl ne zna ništa o SA ni tabu pretrazi. Dobija dvije funkcije:

  algoritam(inst, seed, max_evaluacija) -> rjesenje
      rjesenje je lista ruta: [{"tip": "kombi", "marketi": ["id1", "id2"]}, ...]

  ocijeni(inst, rjesenje) -> {"trosak": float, "udaljenost": float, "greske": [str, ...]}
      Ovo će biti Petrova funkcija iz ruta.py / validatora. Prazna lista grešaka = dopustivo.

Zašto ocjena ide odvojeno od algoritma: konačno rješenje svakog algoritma
provjerava ista, nezavisna funkcija. Tako algoritam ne može "prijaviti"
bolji trošak nego što stvarno ima, i oba algoritma se mjere istim aršinom.
"""

import csv
import statistics
import time
from pathlib import Path

KORIJEN = Path(__file__).resolve().parent
FOLDER_REZULTATA = KORIJEN / "rezultati"


def pokreni(ime_algoritma, algoritam, ocijeni, inst, seedovi, max_evaluacija):
    """Pokreće algoritam jednom za svaki seed i vraća listu rezultata."""
    rezultati = []
    for seed in seedovi:
        pocetak = time.perf_counter()
        rjesenje = algoritam(inst, seed, max_evaluacija)
        trajanje = time.perf_counter() - pocetak

        ocjena = ocijeni(inst, rjesenje)
        broj_vozila = {}
        for ruta in rjesenje:
            broj_vozila[ruta["tip"]] = broj_vozila.get(ruta["tip"], 0) + 1

        rezultati.append({
            "instanca": inst.get("ime", "?"),
            "algoritam": ime_algoritma,
            "seed": seed,
            "dopustivo": not ocjena["greske"],
            "trosak": ocjena["trosak"],
            "udaljenost": ocjena["udaljenost"],
            "vozila": sum(broj_vozila.values()),
            "vozila_po_tipu": broj_vozila,
            "greske": ocjena["greske"],
            "vrijeme_s": round(trajanje, 3),
            "rjesenje": rjesenje,
        })
    return rezultati


def sazmi(rezultati):
    """Prosjek, najbolji i najgori trošak, samo preko dopustivih pokretanja.

    Nedopustivo pokretanje je neuspjeh: ne ulazi u prosjek, nego se broji posebno.
    """
    dopustivi = [r["trosak"] for r in rezultati if r["dopustivo"]]
    sazetak = {
        "pokretanja": len(rezultati),
        "dopustivih": len(dopustivi),
        "prosjek": None,
        "najbolji": None,
        "najgori": None,
        "std": None,
    }
    if dopustivi:
        sazetak["prosjek"] = statistics.mean(dopustivi)
        sazetak["najbolji"] = min(dopustivi)
        sazetak["najgori"] = max(dopustivi)
        # Standardna devijacija treba bar dvije vrijednosti.
        sazetak["std"] = statistics.stdev(dopustivi) if len(dopustivi) > 1 else 0.0
    return sazetak


def _broj(x):
    return "—" if x is None else f"{x:.2f}"


def tabela_markdown(svi_rezultati):
    """Jedan red po (instanca, algoritam). Spremno za lijepljenje u rad."""
    grupe = {}
    for r in svi_rezultati:
        grupe.setdefault((r["instanca"], r["algoritam"]), []).append(r)

    redovi = [
        "| Instanca | Algoritam | Dopustivih | Prosjek | Najbolji | Najgori | Std |",
        "|---|---|---|---|---|---|---|",
    ]
    for (instanca, algoritam), lista in grupe.items():
        s = sazmi(lista)
        redovi.append(
            f"| {instanca} | {algoritam} | {s['dopustivih']}/{s['pokretanja']} | "
            f"{_broj(s['prosjek'])} | {_broj(s['najbolji'])} | {_broj(s['najgori'])} | {_broj(s['std'])} |"
        )
    return "\n".join(redovi)


def tabela_benchmark(svi_rezultati):
    """Poređenje s najboljim objavljenim rješenjem.

    Solomon: hijerarhijski cilj, pa se pišu vozila i udaljenost najboljeg pokretanja
    (najbolje = najmanje vozila, pa najkraća udaljenost). Postotak se računa samo za
    udaljenost, i to samo kad je broj vozila isti kao u objavljenom rješenju.
    Liu–Shen: obični trošak, pa postotak za najbolje i za prosječno pokretanje.
    """
    from benchmark import najbolje_objavljeno, odstupanje_posto

    grupe = {}
    for r in svi_rezultati:
        grupe.setdefault((r["instanca"], r["algoritam"]), []).append(r)

    redovi = [
        "| Instanca | Algoritam | Naše najbolje | Objavljeno | Odstupanje najbolje | Odstupanje prosjek |",
        "|---|---|---|---|---|---|",
    ]
    for (instanca, algoritam), lista in grupe.items():
        objavljeno = najbolje_objavljeno(instanca)
        dopustivi = [r for r in lista if r["dopustivo"]]
        if not dopustivi:
            redovi.append(f"| {instanca} | {algoritam} | neuspjeh | — | — | — |")
            continue

        if "vozila" in objavljeno:  # Solomon
            najbolji = min(dopustivi, key=lambda r: (r["vozila"], r["udaljenost"]))
            nase = f"{najbolji['vozila']} / {najbolji['udaljenost']:.2f}"
            obj = f"{objavljeno['vozila']} / {objavljeno['udaljenost']:.2f}"
            if najbolji["vozila"] == objavljeno["vozila"]:
                odst = f"{odstupanje_posto(najbolji['udaljenost'], objavljeno['udaljenost']):.2f} %"
            else:
                odst = f"{najbolji['vozila'] - objavljeno['vozila']:+d} vozila"
            redovi.append(f"| {instanca} | {algoritam} | {nase} | {obj} | {odst} | — |")
        else:  # Liu–Shen
            s = sazmi(lista)
            redovi.append(
                f"| {instanca} | {algoritam} | {s['najbolji']:.2f} | {objavljeno['trosak']:.2f} | "
                f"{odstupanje_posto(s['najbolji'], objavljeno['trosak']):.2f} % | "
                f"{odstupanje_posto(s['prosjek'], objavljeno['trosak']):.2f} % |"
            )
    return "\n".join(redovi)


def spremi_csv(svi_rezultati, ime_fajla):
    """Svako pokretanje u jedan red, da se svaki broj iz rada može provjeriti."""
    FOLDER_REZULTATA.mkdir(exist_ok=True)
    putanja = FOLDER_REZULTATA / ime_fajla
    kolone = ["instanca", "algoritam", "seed", "dopustivo", "trosak", "udaljenost",
              "vozila", "vozila_po_tipu", "vrijeme_s", "greske"]
    with open(putanja, "w", encoding="utf-8", newline="") as fajl:
        pisac = csv.DictWriter(fajl, fieldnames=kolone, extrasaction="ignore")
        pisac.writeheader()
        for r in svi_rezultati:
            red = dict(r)
            red["greske"] = " | ".join(r["greske"])
            pisac.writerow(red)
    return putanja
