"""Oblik puta između dvije tačke, samo za crtanje rute na mapi.

Put se traži Dijkstrinim algoritmom po mreži iz putevi_bih.json (pravi je prikupi_puteve.py).
Kilometri i vremena rute dolaze iz ORS matrica, pa nacrtana linija ne utiče ni na jedan broj.
"""
import heapq
import json
import math
import random
from pathlib import Path

PODACI = Path(__file__).resolve().parent.parent / "data"
BRZINA = {0: 110, 1: 65, 2: 50, 3: 35}  # km/h po klasi puta, da se bira magistrala umjesto prečice


def _udaljenost(a, b):
    """Približna udaljenost u stepenima širine. Stepen dužine je u BiH kraći, oko 0,72 stepena širine."""
    return math.hypot(a[0] - b[0], (a[1] - b[1]) * 0.72)


class Mreza:
    def __init__(self):
        with open(PODACI / "putevi_bih.json", encoding="utf-8") as f:
            podaci = json.load(f)
        self.cvorovi = podaci["cvorovi"]
        self.susjedi = [[] for _ in self.cvorovi]  # čvor -> lista (susjed, sati vožnje, međutačke)
        for a, b, klasa, km, tacke in podaci["dionice"]:
            sati = km / BRZINA[klasa]
            # Jednosmjerne ulice se ne gledaju: na mapi se razlika ne vidi.
            self.susjedi[a].append((b, sati, tacke))
            self.susjedi[b].append((a, sati, tacke[::-1]))
        self.zapamceno = {}  # (od, do) -> lista tačaka, jer se iste dionice traže više puta

    def najblizi(self, tacka):
        return min(range(len(self.cvorovi)), key=lambda i: _udaljenost(self.cvorovi[i], tacka))

    def put(self, od, do):
        """Lista tačaka [širina, dužina] najbržeg puta od tačke od do tačke do."""
        kljuc = (tuple(od), tuple(do))
        if kljuc not in self.zapamceno:
            self.zapamceno[kljuc] = [od] + self._dijkstra(self.najblizi(od), self.najblizi(do)) + [do]
        return self.zapamceno[kljuc]

    def _dijkstra(self, start, cilj):
        najbolje = {start: 0}
        prethodni = {}  # čvor -> (čvor iz kojeg smo došli, međutačke)
        red = [(0, start)]
        while red:
            sati, cvor = heapq.heappop(red)
            if cvor == cilj:
                break
            if sati > najbolje[cvor]:
                continue  # zastario zapis: u međuvremenu je nađen brži put do ovog čvora
            for susjed, trajanje, tacke in self.susjedi[cvor]:
                novo = sati + trajanje
                if novo < najbolje.get(susjed, math.inf):
                    najbolje[susjed] = novo
                    prethodni[susjed] = (cvor, tacke)
                    heapq.heappush(red, (novo, susjed))
        # Put se čita unazad, od cilja do starta. Mreža je povezana, pa se do cilja uvijek stigne.
        unazad = [self.cvorovi[cilj]]
        cvor = cilj
        while cvor != start:
            cvor, tacke = prethodni[cvor]
            unazad += tacke[::-1]
            unazad.append(self.cvorovi[cvor])
        return unazad[::-1]

    def slucajne_tacke(self, rng, broj, mjesta):
        """Slučajne raskrsnice u krugu od oko 2 km od slučajnog mjesta. Na putu su, pa ih ORS može spojiti."""
        tacke = []
        while len(tacke) < broj:
            mjesto = rng.choice(mjesta)
            blizu = [c for c in self.cvorovi if _udaljenost(c, mjesto) < 0.018]
            tacke.append(rng.choice(blizu or [self.cvorovi[self.najblizi(mjesto)]]))
        return tacke


if __name__ == "__main__":
    mreza = Mreza()
    sarajevo, mostar = [43.8563, 18.4131], [43.3438, 17.8078]
    put = mreza.put(sarajevo, mostar)
    stepeni = sum(_udaljenost(a, b) for a, b in zip(put, put[1:]))
    km = stepeni * 111.2
    assert put[0] == sarajevo and put[-1] == mostar
    assert 110 < km < 150, km  # cestom je oko 125 km
    assert len(mreza.slucajne_tacke(random.Random(1), 5, [sarajevo])) == 5
    print(f"putevi: OK (Sarajevo–Mostar {km:.0f} km po nacrtanoj liniji)")
