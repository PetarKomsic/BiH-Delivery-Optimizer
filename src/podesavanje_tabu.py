"""Podešavanje parametara tabu pretrage: broj kandidata i trajanje zabrane.

Koristi seedove 101-110, a ne one za konačno poređenje, da parametri ne budu
"naštimani" baš na seedove na kojima se algoritmi porede.
Budžet je 30.000 ocjena po pokretanju. Pokretanje: python src/podesavanje_tabu.py (nekoliko minuta)
"""
from ruta import ucitaj_instancu
from sa import dodaj_prazne_rute
from tabu import tabu_pretraga

SEEDOVI = list(range(101, 111))  # 10 seedova: s 5 je rasipanje bilo veće od razlika među parametrima
BUDZET = 30000


def main():
    for ime_fajla in ("logistika_30.json", "logistika_100.json"):
        inst = ucitaj_instancu(ime_fajla)
        pocetno = []
        for r in inst["pocetne_rute"]:
            pocetno.append({"tip": r["tip"], "marketi": [d["id"] for d in r["dostave"]]})
        pocetno = dodaj_prazne_rute(inst, pocetno)
        print(f"{ime_fajla} (prosjek / najbolji / najgori, BAM)")
        for broj_kandidata in (5, 10, 20):
            for trajanje_tabu in (5, 10, 20):
                troskovi = []
                for seed in SEEDOVI:
                    _, trosak = tabu_pretraga(inst, pocetno, seed, BUDZET, broj_kandidata, trajanje_tabu)
                    troskovi.append(trosak)
                prosjek = sum(troskovi) / len(troskovi)
                print(f"  kandidata {broj_kandidata:2d}, zabrana {trajanje_tabu:2d}: "
                      f"{prosjek:9.2f} / {min(troskovi):9.2f} / {max(troskovi):9.2f}")


if __name__ == "__main__":
    main()
