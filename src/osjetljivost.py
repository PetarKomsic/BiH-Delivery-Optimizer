"""Koliko rezultat poređenja zavisi od izabranih parametara.

U podesavanje.py su p0 = 0,2 i 20 kandidata na rubu ispitanog raspona. Ovdje se zato probaju i vrijednosti
izvan njega, za oba algoritma, na svih 10 instanci i s istim seedovima i budžetom kao u eksperimenti.py.
Parametri u glavnom poređenju se zbog ovoga ne mijenjaju.

Pokretanje: python src/osjetljivost.py   (oko 20 minuta na 12 jezgara)
Pravi rezultati/osjetljivost.md. Redovi "iz poređenja" čitaju se iz rezultati/pokretanja.csv.
"""
import csv
import statistics
from multiprocessing import Pool

from benchmark import SVE_INSTANCE
from eksperimenti import (ALGORITMI, BUDZET, FOLDER_REZULTATA, SEEDOVI, VLASTITE,
                          izaberi, kolona_brojeva, permutacijski_test, ucitaj)
from ocjena import ocijeni

# (algoritam, opis, vrijednost prvog parametra); drugi parametar ostaje kao u poređenju
VARIJANTE = [
    ("SA", "p0 = 0,01", 0.01),
    ("SA", "p0 = 0,0001", 0.0001),
    ("tabu", "5 kandidata", 5),
    ("tabu", "60 kandidata", 60),
]
IZ_POREDJENJA = {"SA": "p0 = 0,2 (iz poređenja)", "tabu": "20 kandidata (iz poređenja)"}


def jedno_pokretanje(posao):
    """Vraća trošak jednog pokretanja. Nedopustivo rješenje prekida program."""
    ime, algoritam, parametar, seed = posao
    inst, pocetno = ucitaj(ime)
    rjesenje, trosak = ALGORITMI[algoritam](inst, pocetno, seed, BUDZET, parametar)
    greske = ocijeni(inst, rjesenje)["greske"]
    if greske:
        raise RuntimeError(f"{ime} {algoritam} seed {seed}: {greske}")
    return trosak


def ucitaj_poredjenje():
    """Čita pokretanja.csv i vraća troškove: (instanca, algoritam) -> lista."""
    redovi = []
    with open(FOLDER_REZULTATA / "pokretanja.csv", encoding="utf-8") as f:
        for red in csv.DictReader(f):
            red["trosak"] = float(red["trosak"])
            red["dopustivo"] = red["dopustivo"] == "True"
            redovi.append(red)
    troskovi = {}
    for ime in VLASTITE + SVE_INSTANCE:
        for algoritam in ALGORITMI:
            dopustivi, _ = izaberi(redovi, ime, algoritam)
            troskovi[(ime, algoritam)] = kolona_brojeva(dopustivi, "trosak")
    return troskovi


def red_tabele(ime, algoritam, opis, t, protivnik, p):
    """protivnik su troškovi drugog algoritma iz poređenja; p kaže je li razlika prema njemu slučajna."""
    return (f"| {ime} | {algoritam} | {opis} | {statistics.mean(t):.2f} | {min(t):.2f} | {max(t):.2f} | "
            f"{statistics.mean(t) - statistics.mean(protivnik):+.2f} | {p:.4f} |")


def main():
    poslovi = []
    for ime in VLASTITE + SVE_INSTANCE:
        for algoritam, _, parametar in VARIJANTE:
            for seed in SEEDOVI:
                poslovi.append((ime, algoritam, parametar, seed))
    with Pool() as procesi:
        rezultati = procesi.map(jedno_pokretanje, poslovi, chunksize=1)

    novi = {}  # (instanca, algoritam, parametar) -> lista troškova
    for i in range(len(poslovi)):
        ime, algoritam, parametar, _ = poslovi[i]
        novi.setdefault((ime, algoritam, parametar), []).append(rezultati[i])

    stari = ucitaj_poredjenje()
    drugi = {"SA": "tabu", "tabu": "SA"}
    redovi = ["| Instanca | Algoritam | Parametar | Prosjek | Najbolji | Najgori | Razlika prosjeka | p |",
              "|---|---|---|---|---|---|---|---|"]
    for ime in VLASTITE + SVE_INSTANCE:
        for algoritam in ALGORITMI:
            protivnik = stari[(ime, drugi[algoritam])]
            # isti redoslijed grupa kao u eksperimenti.py, da p bude jednak onom u tabele.md
            p = permutacijski_test(stari[(ime, "SA")], stari[(ime, "tabu")])
            redovi.append(red_tabele(ime, algoritam, IZ_POREDJENJA[algoritam], stari[(ime, algoritam)], protivnik, p))
            for algoritam_varijante, opis, parametar in VARIJANTE:
                if algoritam_varijante == algoritam:
                    t = novi[(ime, algoritam, parametar)]
                    p = permutacijski_test(t, protivnik)
                    redovi.append(red_tabele(ime, algoritam, opis, t, protivnik, p))

    tekst = (f"# Osjetljivost na parametre\n\nNapravljeno komandom `python src/osjetljivost.py`. "
             f"Budžet {BUDZET} ocjena, seedovi {SEEDOVI[0]}–{SEEDOVI[-1]}.\n\n"
             "Razlika prosjeka i p računaju se prema drugom algoritmu s parametrima iz poređenja. "
             "Negativna razlika znači da je ovaj red jeftiniji.\n\n" + "\n".join(redovi) + "\n")
    with open(FOLDER_REZULTATA / "osjetljivost.md", "w", encoding="utf-8") as f:
        f.write(tekst)
    print(tekst)


if __name__ == "__main__":
    main()
