"""Izbor parametara za SA i tabu pretragu: za svaku kombinaciju ispisuje prosjek, najbolji i najgori trošak.

Oba algoritma imaju isti postupak (instance, seedovi, budžet i po 9 kombinacija), da nijedan nema prednost.
Seedovi su 101-110, a ne oni za konačno poređenje, da parametri ne budu "naštimani" baš na seedove
na kojima se algoritmi porede.

Pokretanje: python src/podesavanje.py   (oko 2 minute na 12 jezgara)
"""
from multiprocessing import Pool

from pocetno import pocetno_iz_json
from ruta import ucitaj_instancu
from sa import pokreni_sa
from tabu import tabu_pretraga

SEEDOVI = list(range(101, 111))  # s 5 seedova je rasipanje bilo veće od razlika među parametrima
BUDZET = 30000


def jedno_pokretanje(posao):
    """Vraća trošak jednog pokretanja. Oba algoritma primaju svoja dva parametra na zadnja dva mjesta."""
    ime_fajla, funkcija, seed, prvi, drugi = posao
    inst = ucitaj_instancu(ime_fajla)
    _, trosak = funkcija(inst, pocetno_iz_json(inst), seed, BUDZET, prvi, drugi)
    return trosak


def podesi(procesi, algoritam, funkcija, ime1, vrijednosti1, ime2, vrijednosti2):
    """Isprobava sve kombinacije dva parametra jednog algoritma na obje vlastite instance."""
    for ime_fajla in ("logistika_30.json", "logistika_100.json"):
        print(f"{algoritam}, {ime_fajla} (prosjek / najbolji / najgori, BAM)")
        for prvi in vrijednosti1:
            for drugi in vrijednosti2:
                poslovi = []
                for seed in SEEDOVI:
                    poslovi.append((ime_fajla, funkcija, seed, prvi, drugi))
                troskovi = procesi.map(jedno_pokretanje, poslovi)
                prosjek = sum(troskovi) / len(troskovi)
                print(f"  {ime1} {prvi}, {ime2} {drugi}: "
                      f"{prosjek:.2f} / {min(troskovi):.2f} / {max(troskovi):.2f}", flush=True)


def main():
    with Pool() as procesi:  # više pokretanja istovremeno, rezultat ostaje isti
        podesi(procesi, "SA", pokreni_sa, "p0", [0.2, 0.5, 0.8], "T na kraju", [0.1, 1, 10])
        podesi(procesi, "tabu", tabu_pretraga, "kandidata", [5, 10, 20], "zabrana", [5, 10, 20])


if __name__ == "__main__":
    main()
