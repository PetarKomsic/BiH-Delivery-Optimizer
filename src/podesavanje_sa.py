"""Podešavanje parametara SA: p0 (vjerovatnoća prihvatanja na početku) i temperatura na kraju.

Isti postupak kao u podesavanje_tabu.py (instance, seedovi, budžet i broj kombinacija),
da nijedan algoritam nema prednost. Pokretanje: python src/podesavanje_sa.py (oko 1 minut)
"""
from multiprocessing import Pool

from podesavanje_tabu import BUDZET, SEEDOVI
from ruta import ucitaj_instancu
from sa import pocetno_iz_json, pokreni_sa


def jedno_pokretanje(posao):
    ime_fajla, seed, p0, T_kraj = posao
    inst = ucitaj_instancu(ime_fajla)
    return pokreni_sa(inst, pocetno_iz_json(inst), seed, BUDZET, p0, T_kraj)[1]


def main():
    # Svako pokretanje zavisi samo od seeda i budžeta, pa mogu ići paralelno bez uticaja na rezultat.
    with Pool() as procesi:
        for ime_fajla in ("logistika_30.json", "logistika_100.json"):
            print(f"{ime_fajla} (prosjek / najbolji / najgori, BAM)")
            for p0 in (0.2, 0.5, 0.8):
                for T_kraj in (0.1, 1, 10):
                    poslovi = [(ime_fajla, seed, p0, T_kraj) for seed in SEEDOVI]
                    troskovi = procesi.map(jedno_pokretanje, poslovi)
                    prosjek = sum(troskovi) / len(troskovi)
                    print(f"  p0 {p0}, T na kraju {T_kraj:4}: "
                          f"{prosjek:9.2f} / {min(troskovi):9.2f} / {max(troskovi):9.2f}", flush=True)


if __name__ == "__main__":
    main()
