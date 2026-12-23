import json
from pathlib import Path

from validator import (
    provjera,
    provjeri_flotu,
    provjeri_kapacitet,
    provjeri_pristup,
    provjeri_vrijeme,
)

# Putanja je relativna u odnosu na ovaj fajl, pa program radi iz bilo kojeg foldera.
PODACI = Path(__file__).resolve().parent.parent / "data"

with open(PODACI / "logistika_30.json", "r", encoding="utf-8") as fajl:
    podaci = json.load(fajl)
marketi = podaci["marketi"]
rute = podaci["pocetne_rute"]
flota = podaci["flota"]

greske = provjera(marketi, rute)
greske.extend(provjeri_flotu(rute, flota))
greske.extend(provjeri_pristup(marketi, rute))
greske.extend(provjeri_vrijeme(marketi, rute, podaci["centar"]))
greske.extend(provjeri_kapacitet(marketi, rute, flota))

if greske:
    print(f"Rješenje NIJE dopustivo, broj kršenja: {len(greske)}")
    for greska in greske:
        print(" -", greska)
else:
    print("Rješenje je dopustivo: nijedno ograničenje nije prekršeno.")
