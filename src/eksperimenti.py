"""Poređenje SA i tabu pretrage na vlastitim i benchmark instancama.

Pokretanje: python src/eksperimenti.py
Pravi rezultati/pokretanja.csv (svako pokretanje, s rutama) i rezultati/tabele.md (tabele za rad).

Pošteno poređenje: isto početno rješenje, isti potezi, isti budžet (broj ocjena) i isti seedovi.
Budžet se mjeri brojem ocjena, a ne vremenom, pa svako ponovno pokretanje daje iste brojeve.
"""
import csv
import json
import random
import statistics
import sys
import time
from multiprocessing import Pool
from pathlib import Path

from benchmark import SVE_INSTANCE, najbolje_objavljeno, odstupanje_posto, ucitaj_benchmark
from ocjena import ocijeni
from pocetno import dodaj_prazne_rute, konstruisi_pocetno, pocetno_iz_json
from ruta import ucitaj_instancu
from sa import pokreni_sa
from tabu import tabu_pretraga

KORIJEN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KORIJEN / "provjere"))
from provjera_podataka import greske_rjesenja

FOLDER_REZULTATA = KORIJEN / "rezultati"
VLASTITE = ["logistika_30.json", "logistika_100.json"]
ALGORITMI = {"SA": pokreni_sa, "tabu": tabu_pretraga}
SEEDOVI = list(range(1, 21))  # različiti od seedova za podešavanje (101-110)
BUDZET = 100000
KOLONE = ["instanca", "algoritam", "seed", "budzet", "dopustivo", "pocetni_trosak", "trosak",
          "udaljenost", "vozila", "vozila_po_tipu", "vrijeme_s", "greske", "rute"]


def ucitaj(ime):
    """Vraća (instanca, početno rješenje) za vlastitu ili benchmark instancu."""
    if ime in VLASTITE:
        inst = ucitaj_instancu(ime)
        return inst, pocetno_iz_json(inst)
    inst = ucitaj_benchmark(ime)
    return inst, dodaj_prazne_rute(inst, konstruisi_pocetno(inst))


def pokreni(ime, ime_algoritma, algoritam, seed, budzet):
    """Jedno pokretanje. Konačno rješenje provjeravaju i ocijeni i nezavisna provjera."""
    inst, pocetno = ucitaj(ime)
    start = time.perf_counter()
    rjesenje, prijavljeni_trosak = algoritam(inst, pocetno, seed, budzet)
    trajanje = time.perf_counter() - start

    ocjena = ocijeni(inst, rjesenje)
    mat = (inst["indeks"], inst["udaljenosti"], inst["vremena"])
    nezavisne_greske, nezavisni_trosak = greske_rjesenja(inst, mat, rjesenje)
    greske = ocjena["greske"] + nezavisne_greske
    if abs(nezavisni_trosak - prijavljeni_trosak) > 0.01:
        greske.append(f"algoritam prijavljuje trošak {prijavljeni_trosak:.2f}, a tačan je {nezavisni_trosak:.2f}")

    rute = []
    vozila_po_tipu = {}
    for ruta in rjesenje:
        if ruta["marketi"]:  # prazna ruta = vozilo se ne koristi
            rute.append(ruta)
            vozila_po_tipu[ruta["tip"]] = vozila_po_tipu.get(ruta["tip"], 0) + 1
    return {
        "instanca": ime, "algoritam": ime_algoritma, "seed": seed, "budzet": budzet,
        "dopustivo": not greske, "pocetni_trosak": ocijeni(inst, pocetno)["trosak"],
        "trosak": nezavisni_trosak, "udaljenost": ocjena["udaljenost"], "vozila": len(rute),
        "vozila_po_tipu": vozila_po_tipu, "vrijeme_s": round(trajanje, 1), "greske": greske, "rute": rute,
    }


def jedan_posao(posao):
    """Jedno pokretanje za Pool. Ako algoritam padne, to je neuspjeh, a ostala pokretanja se nastavljaju."""
    ime, ime_algoritma, seed = posao
    try:
        return pokreni(ime, ime_algoritma, ALGORITMI[ime_algoritma], seed, BUDZET)
    except Exception as e:
        rezultat = {}
        for kolona in KOLONE:
            rezultat[kolona] = None
        rezultat["instanca"] = ime
        rezultat["algoritam"] = ime_algoritma
        rezultat["seed"] = seed
        rezultat["budzet"] = BUDZET
        rezultat["dopustivo"] = False
        rezultat["trosak"] = float("nan")  # nan = nije broj
        rezultat["greske"] = [f"{type(e).__name__}: {e}"]
        return rezultat


def izaberi(rezultati, ime, ime_algoritma):
    """Dopustiva pokretanja jednog algoritma na jednoj instanci i broj svih pokretanja.
    Nedopustivo pokretanje je neuspjeh: ne ulazi u prosjek, nego se vidi u koloni Dopustivih."""
    dopustivi = []
    broj_svih = 0
    for r in rezultati:
        if r["instanca"] == ime and r["algoritam"] == ime_algoritma:
            broj_svih += 1
            if r["dopustivo"]:
                dopustivi.append(r)
    return dopustivi, broj_svih


def kolona_brojeva(rezultati, kljuc):
    """Iz svakog rezultata uzima jednu vrijednost, npr. sve troškove."""
    brojevi = []
    for r in rezultati:
        brojevi.append(r[kljuc])
    return brojevi


def permutacijski_test(a, b, ponavljanja=10000):
    """Kolika je vjerovatnoća da razlika prosjeka bude ovolika samo slučajno?

    Ako su algoritmi jednako dobri, svejedno je koji je dao koji rezultat. Zato se svi rezultati
    izmiješaju, podijele ponovo u dvije grupe i broji se koliko puta je razlika bar kao prava.
    """
    rng = random.Random(0)
    prava = abs(statistics.mean(a) - statistics.mean(b))
    svi = a + b
    puta = 0
    for _ in range(ponavljanja):
        rng.shuffle(svi)
        prva_grupa = svi[:len(a)]
        druga_grupa = svi[len(a):]
        razlika = abs(statistics.mean(prva_grupa) - statistics.mean(druga_grupa))
        if razlika >= prava - 1e-9:  # 1e-9 zbog zaokruživanja decimala
            puta += 1
    return (puta + 1) / (ponavljanja + 1)  # + 1: broji se i pravi raspored, pa p nikad nije 0


def tabela_troskova(rezultati, imena):
    redovi = ["| Instanca | Algoritam | Dopustivih | Početno | Prosjek | Najbolji | Najgori | Std | Bez poboljšanja |",
              "|---|---|---|---|---|---|---|---|---|"]
    for ime in imena:
        for ime_algoritma in ALGORITMI:
            dopustivi, broj = izaberi(rezultati, ime, ime_algoritma)
            if not dopustivi:
                redovi.append(f"| {ime} | {ime_algoritma} | 0/{broj} | NEUSPJEH | — | — | — | — | — |")
                continue
            t = kolona_brojeva(dopustivi, "trosak")
            pocetni = dopustivi[0]["pocetni_trosak"]
            isti = 0  # koliko pokretanja nije popravilo početno rješenje
            for trosak in t:
                if trosak > pocetni - 0.01:
                    isti += 1
            std = 0
            if len(t) > 1:
                std = statistics.stdev(t)
            redovi.append(f"| {ime} | {ime_algoritma} | {len(t)}/{broj} | {pocetni:.2f} | {statistics.mean(t):.2f} | "
                          f"{min(t):.2f} | {max(t):.2f} | {std:.2f} | {isti}/{len(t)} |")
    return "\n".join(redovi)


def posto(nase, objavljeno):
    """Odstupanje kao tekst, npr. "6.2 %"."""
    odstupanje = round(odstupanje_posto(nase, objavljeno), 1)
    if odstupanje == 0:
        odstupanje = 0.0  # da ne ispiše -0.0
    return f"{odstupanje:.1f} %"


def tabela_benchmark(rezultati, imena):
    """Odstupanje od najboljeg objavljenog rješenja. Kod Solomona je cilj prvo broj vozila pa
    udaljenost, zato se vozila pišu posebno, a posto se računa za udaljenost."""
    redovi = ["| Instanca | Algoritam | Vozila naše / objavljeno | Najbolje naše | Objavljeno | Odstupanje najboljeg | Odstupanje prosjeka |",
              "|---|---|---|---|---|---|---|"]
    for ime in imena:
        objavljeno = najbolje_objavljeno(ime)
        if "vozila" in objavljeno:  # Solomon
            kljuc = "udaljenost"
        else:  # Liu-Shen
            kljuc = "trosak"
        for ime_algoritma in ALGORITMI:
            dopustivi, _ = izaberi(rezultati, ime, ime_algoritma)
            if not dopustivi:
                redovi.append(f"| {ime} | {ime_algoritma} | NEUSPJEH | — | {objavljeno[kljuc]:.2f} | — | — |")
                continue
            najbolji = dopustivi[0]
            for r in dopustivi:
                if r["trosak"] < najbolji["trosak"]:
                    najbolji = r
            prosjek = statistics.mean(kolona_brojeva(dopustivi, kljuc))
            redovi.append(f"| {ime} | {ime_algoritma} | {najbolji['vozila']} / {objavljeno.get('vozila', '—')} | "
                          f"{najbolji[kljuc]:.2f} | {objavljeno[kljuc]:.2f} | "
                          f"{posto(najbolji[kljuc], objavljeno[kljuc])} | "
                          f"{posto(prosjek, objavljeno[kljuc])} |")
    return "\n".join(redovi)


def tabela_razlika(rezultati, imena):
    redovi = ["| Instanca | SA prosjek | Tabu prosjek | Bolji | p |", "|---|---|---|---|---|"]
    for ime in imena:
        dopustivi_sa, svih_sa = izaberi(rezultati, ime, "SA")
        dopustivi_tabu, svih_tabu = izaberi(rezultati, ime, "tabu")
        a = kolona_brojeva(dopustivi_sa, "trosak")
        b = kolona_brojeva(dopustivi_tabu, "trosak")
        # Prosjek samo uspjelih pokretanja nije pošteno porediti, pa se tada niko ne proglašava boljim.
        if not a or not b or len(a) < svih_sa or len(b) < svih_tabu:
            redovi.append(f"| {ime} | — | — | NEUSPJEH, dopustivih: SA {len(a)}/{svih_sa}, tabu {len(b)}/{svih_tabu} | — |")
            continue
        p = permutacijski_test(a, b)
        if p >= 0.05:
            bolji = "nema dokazane razlike"
        elif statistics.mean(a) < statistics.mean(b):
            bolji = "SA"
        else:
            bolji = "tabu"
        redovi.append(f"| {ime} | {statistics.mean(a):.2f} | {statistics.mean(b):.2f} | {bolji} | {p:.4f} |")
    return "\n".join(redovi)


def spremi(rezultati):
    """Zapisuje pokretanja.csv i tabele.md. Vraća tekst tabela."""
    FOLDER_REZULTATA.mkdir(exist_ok=True)
    with open(FOLDER_REZULTATA / "pokretanja.csv", "w", encoding="utf-8", newline="") as f:
        pisac = csv.DictWriter(f, fieldnames=KOLONE)
        pisac.writeheader()
        for r in rezultati:
            red = dict(r)
            for kolona in ("vozila_po_tipu", "greske", "rute"):
                red[kolona] = json.dumps(r[kolona], ensure_ascii=False)
            pisac.writerow(red)
    imena = VLASTITE + SVE_INSTANCE
    tekst = (f"# Rezultati poređenja\n\nNapravljeno komandom `python src/eksperimenti.py`. "
             f"Budžet {BUDZET} ocjena, seedovi {SEEDOVI[0]}–{SEEDOVI[-1]}.\n\n"
             f"## Trošak po pokretanjima\n\n{tabela_troskova(rezultati, imena)}\n\n"
             f"Kod Solomonovih instanci trošak = 10.000 × broj vozila + udaljenost.\n\n"
             f"## Odstupanje od najboljih objavljenih rješenja\n\n{tabela_benchmark(rezultati, SVE_INSTANCE)}\n\n"
             f"Kod Solomona posto važi za udaljenost. Kad imamo više vozila od objavljenog (R101, R201), rješenje je "
             f"lošije već po broju vozila, pa posto udaljenosti nije cijela razlika.\n\n"
             f"## Da li je razlika slučajna (permutacijski test, granica p < 0,05)\n\n{tabela_razlika(rezultati, imena)}\n")
    with open(FOLDER_REZULTATA / "tabele.md", "w", encoding="utf-8") as f:
        f.write(tekst)
    return tekst


def main():
    poslovi = []
    for ime in reversed(VLASTITE + SVE_INSTANCE):  # najsporije instance prve
        for ime_algoritma in ALGORITMI:
            for seed in SEEDOVI:
                poslovi.append((ime, ime_algoritma, seed))
    rezultati = []
    neuspjeha = 0
    with Pool() as procesi:  # više pokretanja istovremeno; mijenja se samo vrijeme_s
        for r in procesi.imap(jedan_posao, poslovi):
            rezultati.append(r)
            opis = f"{len(rezultati)}/{len(poslovi)} {r['instanca']} {r['algoritam']} seed {r['seed']}"
            print(f"{opis}: {r['trosak']:.2f}", flush=True)
            if not r["dopustivo"]:
                neuspjeha += 1
                print("  NEUSPJEH:", "; ".join(r["greske"]), flush=True)
    print(spremi(rezultati))
    if neuspjeha > 0:
        sys.exit(f"{neuspjeha} pokretanja nije dalo dopustivo rješenje.")


if __name__ == "__main__":
    main()
