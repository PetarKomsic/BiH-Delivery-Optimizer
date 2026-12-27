"""Crta slike 1, 3, 4 i 5 iz seminarskog rada i ispisuje brojeve iz teksta koje druge skripte ne ispisuju.

Slika 2 je šema poteza, a slika 6 su snimci ekrana aplikacije, pa se ne računaju.
Jedina skripta kojoj treba vanjska biblioteka (matplotlib). Algoritmi se ne mijenjaju: za sliku 4
se samo prati svaka ocjena koju algoritam zatraži.

Pokretanje: uv run --with matplotlib python src/slike.py   (nekoliko minuta)
Slike idu u rezultati/slike/.
"""
import csv
import json
import random
from multiprocessing import Pool

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import sa
import tabu
from eksperimenti import BUDZET, FOLDER_REZULTATA, KORIJEN, SEEDOVI, VLASTITE, ucitaj
from benchmark import SVE_INSTANCE, najbolje_objavljeno, odstupanje_posto
from ocjena import ocijeni
from putevi import Mreza

SLIKE = FOLDER_REZULTATA / "slike"
BOJE = {"SA": "#1f5f99", "tabu": "#d9762b"}
KORAK = 500  # tačka na slici 4 svakih 500 ocjena


def tok(posao):
    """Jedno pokretanje; vraća (ime, algoritam, seed, najbolji trošak poslije svakih KORAK ocjena, konačni)."""
    ime, algoritam, seed = posao
    inst, pocetno = ucitaj(ime)
    modul = sa if algoritam == "SA" else tabu
    # SA prvo troši 1.000 ocjena na procjenu T0 (i ocjenjuje početno dvaput): ta rješenja ne prihvata.
    preskoci = 1002 if algoritam == "SA" else 1
    broj = 0
    najbolji = ocijeni(inst, pocetno)["trosak"]
    tacke = [najbolji]

    def prati(inst, rjesenje):
        nonlocal broj, najbolji
        ocjena = ocijeni(inst, rjesenje)
        broj += 1
        if broj > preskoci and not ocjena["greske"]:
            najbolji = min(najbolji, ocjena["trosak"])
        if broj % KORAK == 0:
            tacke.append(najbolji)
        return ocjena

    modul.ocijeni = prati
    funkcija = sa.pokreni_sa if algoritam == "SA" else tabu.tabu_pretraga
    _, trosak = funkcija(inst, pocetno, seed, BUDZET)
    modul.ocijeni = ocijeni
    return ime, algoritam, seed, tacke[:BUDZET // KORAK + 1], trosak


def rezultati():
    with open(FOLDER_REZULTATA / "pokretanja.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def najjeftinije(redovi):
    najbolji = redovi[0]
    for r in redovi:
        if float(r["trosak"]) < float(najbolji["trosak"]):
            najbolji = r
    return najbolji


def granica(ax):
    podloga = json.loads((KORIJEN / "web" / "podloga.json").read_text(encoding="utf-8"))
    ax.plot([t[1] for t in podloga["granica"]], [t[0] for t in podloga["granica"]], color="#999", lw=0.8)
    ax.set_aspect(1 / 0.72)
    ax.axis("off")


def lokacije(broj):
    """ID marketa (i "DEPOT") -> [širina, dužina]."""
    with open(KORIJEN / "data" / f"lokacije_{broj}.csv", encoding="utf-8") as f:
        return {r["@id"]: [float(r["@lat"]), float(r["@lon"])] for r in csv.DictReader(f)}


def sacuvaj(fig, ime):
    fig.savefig(SLIKE / ime, dpi=220, bbox_inches="tight")
    plt.close(fig)


def slika1():
    sve, male = lokacije(100), lokacije(30)
    fig, ax = plt.subplots(figsize=(6, 5.5))
    granica(ax)
    for ids, boja, opis in ((set(sve) - set(male), BOJE["SA"], "samo u instanci 100"),
                            (set(male) - {"DEPOT"}, BOJE["tabu"], "u obje instance (30)")):
        ax.scatter([sve[i][1] for i in ids], [sve[i][0] for i in ids], s=14, color=boja, label=opis)
    ax.scatter(sve["DEPOT"][1], sve["DEPOT"][0], marker="*", s=180, color="black", label="distributivni centar", zorder=3)
    ax.legend(loc="lower left", frameon=False)
    sacuvaj(fig, "slika1_lokacije.png")


def slika3(redovi):
    fig, ax = plt.subplots(figsize=(7.5, 4))
    for k, (algoritam, pomak) in enumerate((("SA", -0.2), ("tabu", 0.2))):
        for x, ime in enumerate(SVE_INSTANCE):
            objavljeno = najbolje_objavljeno(ime)
            kljuc = "udaljenost" if "vozila" in objavljeno else "trosak"
            r = [x_ for x_ in redovi if x_["instanca"] == ime and x_["algoritam"] == algoritam]
            prosjek = sum(float(x_[kljuc]) for x_ in r) / len(r)
            najbolji = float(najjeftinije(r)[kljuc])
            ax.bar(x + pomak, odstupanje_posto(prosjek, objavljeno[kljuc]), 0.4, color=BOJE[algoritam],
                   label=f"{algoritam}, prosjek" if x == 0 else None)
            ax.hlines(odstupanje_posto(najbolji, objavljeno[kljuc]), x + pomak - 0.2, x + pomak + 0.2,
                      color="black", label="najbolje pokretanje" if x == 0 and k == 0 else None)
    ax.set_xticks(range(len(SVE_INSTANCE)), SVE_INSTANCE)
    ax.set_ylabel("lošije od objavljenog (%)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    sacuvaj(fig, "slika3_odstupanje.png")


def slika4(tokovi, redovi):
    fig, ose = plt.subplots(2, 1, figsize=(7, 6.5), sharex=True)
    for ax, ime, naslov in zip(ose, VLASTITE, ("30 marketa", "100 marketa")):
        for algoritam in BOJE:
            linije = []
            for i, a, seed, tacke, trosak in tokovi:
                if (i, a) != (ime, algoritam):
                    continue
                # Provjera: praćenje mora dati isti konačni trošak kao sačuvani rezultati.
                sacuvani = next(float(r["trosak"]) for r in redovi
                                if (r["instanca"], r["algoritam"], int(r["seed"])) == (i, a, seed))
                assert abs(sacuvani - trosak) < 0.01 and abs(tacke[-1] - trosak) < 0.01, (i, a, seed, tacke[-1], trosak)
                linije.append(tacke)
            prosjek = [sum(kolona) / len(kolona) for kolona in zip(*linije)]
            ax.plot(range(0, len(prosjek) * KORAK, KORAK), prosjek, color=BOJE[algoritam], label=algoritam)
        ax.set_title(naslov)
        ax.set_ylabel("najbolji trošak (BAM)")
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False)
    ose[1].set_xlabel("broj ocjena (prosjek 20 pokretanja)")
    sacuvaj(fig, "slika4_konvergencija.png")


def slika5(redovi):
    mreza = Mreza()
    boje_ruta = list(plt.cm.tab20.colors) + list(plt.cm.tab20b.colors)  # 40 različitih boja; ruta je najviše 26
    for ime, broj in zip(VLASTITE, (30, 100)):
        fig, ax = plt.subplots(figsize=(5, 4.8))
        mjesta = lokacije(broj)
        granica(ax)
        redovi_instance = []
        for r in redovi:
            if r["instanca"] == ime:
                redovi_instance.append(r)
        najbolji = najjeftinije(redovi_instance)
        for k, ruta in enumerate(json.loads(najbolji["rute"])):
            stanice = ["DEPOT"] + ruta["marketi"] + ["DEPOT"]
            boja = boje_ruta[k]
            for od, do in zip(stanice, stanice[1:]):
                put = mreza.put(mjesta[od], mjesta[do])
                ax.plot([t[1] for t in put], [t[0] for t in put], color=boja, lw=0.9)
            ax.scatter([mjesta[i][1] for i in ruta["marketi"]], [mjesta[i][0] for i in ruta["marketi"]],
                       s=8, color=boja, zorder=3)
        ax.scatter(mjesta["DEPOT"][1], mjesta["DEPOT"][0], marker="*", s=120, color="black", zorder=4)
        sacuvaj(fig, f"slika5_rute_{broj}.png")


def brojevi_iz_teksta():
    """Udio nedopustivih susjeda (10.000 susjeda početnog rješenja) i raspon početne temperature."""
    for ime in VLASTITE + SVE_INSTANCE:
        inst, pocetno = ucitaj(ime)
        T0 = [sa.procijeni_T0(inst, pocetno, random.Random(seed), p0=0.2) for seed in SEEDOVI]
        rng = random.Random(1)
        losi = 0
        for _ in range(10000):
            losi += bool(ocijeni(inst, sa.slucajni_susjed(pocetno, rng, list(inst["flota"])))["greske"])
        print(f"{ime}: nedopustivih susjeda {losi / 100:.1f} %, T0 od {min(T0):.0f} do {max(T0):.0f}")


def main():
    SLIKE.mkdir(exist_ok=True)
    redovi = rezultati()
    poslovi = [(ime, a, seed) for ime in VLASTITE for a in BOJE for seed in SEEDOVI]
    with Pool() as procesi:
        tokovi = procesi.map(tok, poslovi)
    slika1()
    slika3(redovi)
    slika4(tokovi, redovi)
    slika5(redovi)
    brojevi_iz_teksta()


if __name__ == "__main__":
    main()
