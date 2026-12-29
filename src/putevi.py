"""Oblik puta između dvije tačke, samo za crtanje rute na mapi.

Put se traži Dijkstrinim algoritmom po mreži iz putevi_bih.json (preuzeta iz OpenStreetMapa 23.12.2026).
Kilometri i vremena rute dolaze iz ORS matrica, pa nacrtana linija ne utiče ni na jedan broj.
"""
import heapq
import json
import math
import random
from pathlib import Path

PODACI = Path(__file__).resolve().parent.parent / "data"
BRZINA = {0: 110, 1: 65, 2: 50, 3: 35}  # km/h po klasi puta


def _udaljenost(a, b):
    """Približna udaljenost u stepenima širine. Stepen dužine je u BiH kraći, oko 0,72 stepena širine."""
    return math.hypot(a[0] - b[0], (a[1] - b[1]) * 0.72)


def u_granici(tacka, granica):
    """Da li je tačka unutar granice: broji se koliko puta linija prema istoku siječe granicu (neparno = unutra)."""
    sirina, duzina = tacka
    unutra = False
    for i in range(len(granica)):
        s1, d1 = granica[i - 1]  # za i = 0 to je zadnja tačka, pa je granica zatvorena
        s2, d2 = granica[i]
        if (s1 > sirina) != (s2 > sirina):  # krajevi ivice su na različitim stranama linije
            presjek = d1 + (d2 - d1) * (sirina - s1) / (s2 - s1)
            if duzina < presjek:
                unutra = not unutra
    return unutra


class Mreza:
    def __init__(self):
        with open(PODACI / "putevi_bih.json", encoding="utf-8") as f:
            podaci = json.load(f)
        self.cvorovi = podaci["cvorovi"]
        self.susjedi = []  # čvor -> lista (susjed, sati vožnje, međutačke)
        for _ in self.cvorovi:
            self.susjedi.append([])
        for a, b, klasa, km, tacke in podaci["dionice"]:
            sati = km / BRZINA[klasa]
            self.susjedi[a].append((b, sati, tacke))
            self.susjedi[b].append((a, sati, tacke[::-1]))
        self.zapamceno = {}  # (od, do) -> lista tačaka

    def najblizi(self, tacka):
        """Redni broj čvora koji je najbliži tački."""
        najbolji = 0
        najmanja = math.inf
        for i in range(len(self.cvorovi)):
            udaljenost = _udaljenost(self.cvorovi[i], tacka)
            if udaljenost < najmanja:
                najbolji = i
                najmanja = udaljenost
        return najbolji

    def put(self, od, do):
        """Lista tačaka [širina, dužina] najbržeg puta od tačke od do tačke do."""
        kljuc = (tuple(od), tuple(do))
        if kljuc not in self.zapamceno:
            self.zapamceno[kljuc] = [od] + self._dijkstra(self.najblizi(od), self.najblizi(do)) + [do]
        return self.zapamceno[kljuc]

    def _dijkstra(self, start, cilj):
        """Najbrži put po mreži. heapq uvijek vraća čvor s najmanje sati vožnje."""
        najbolje = {start: 0}
        prethodni = {}  # čvor -> (čvor iz kojeg smo došli, međutačke)
        red = [(0, start)]
        while red:
            sati, cvor = heapq.heappop(red)
            if cvor == cilj:
                break
            if sati > najbolje[cvor]:
                continue  # u međuvremenu je nađen brži put do ovog čvora
            for susjed, trajanje, tacke in self.susjedi[cvor]:
                novo = sati + trajanje
                if novo < najbolje.get(susjed, math.inf):
                    najbolje[susjed] = novo
                    prethodni[susjed] = (cvor, tacke)
                    heapq.heappush(red, (novo, susjed))
        # Put se čita unazad, od cilja do starta.
        unazad = [self.cvorovi[cilj]]
        cvor = cilj
        while cvor != start:
            cvor, tacke = prethodni[cvor]
            unazad += tacke[::-1]
            unazad.append(self.cvorovi[cvor])
        return unazad[::-1]

    def slucajne_tacke(self, rng, broj, mjesta, granica):
        """Različite slučajne raskrsnice u BiH, svaka u krugu od oko 2 km od nekog od zadanih mjesta."""
        tacke = []
        preko_granice = []  # mreža ima i raskrsnice s druge strane Une i Save
        preostala = mjesta[:]  # mjesta oko kojih još ima slobodnih raskrsnica
        while len(tacke) < broj:
            if not preostala:
                raise ValueError(f"U ovom području ima mjesta za {len(tacke)} marketa. Izaberi manji broj ili veće područje.")
            mjesto = rng.choice(preostala)
            slobodne = []
            for cvor in self.cvorovi:
                if _udaljenost(cvor, mjesto) < 0.018 and cvor not in tacke and cvor not in preko_granice:
                    slobodne.append(cvor)
            if not slobodne:
                preostala.remove(mjesto)
                continue
            izabrana = rng.choice(slobodne)
            if u_granici(izabrana, granica):
                tacke.append(izabrana)
            else:
                preko_granice.append(izabrana)
        return tacke


if __name__ == "__main__":
    mreza = Mreza()
    sarajevo = [43.8563, 18.4131]
    mostar = [43.3438, 17.8078]
    put = mreza.put(sarajevo, mostar)
    stepeni = 0
    for i in range(len(put) - 1):
        stepeni += _udaljenost(put[i], put[i + 1])
    km = stepeni * 111.2
    assert put[0] == sarajevo and put[-1] == mostar
    assert 110 < km < 150, km
    okvir = [[43, 17], [43, 19], [44, 19], [44, 17]]  # pravougaonik oko Sarajeva umjesto prave granice
    assert u_granici(sarajevo, okvir) and not u_granici([45.8, 16.0], okvir)
    assert len(mreza.slucajne_tacke(random.Random(1), 5, [sarajevo], okvir)) == 5
    print(f"putevi: OK (Sarajevo–Mostar {km:.0f} km po nacrtanoj liniji)")
