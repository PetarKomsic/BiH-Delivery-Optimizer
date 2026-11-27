import json
from validator import (
    provjera,
    provjeri_flotu,
    provjeri_kapacitet,
    provjeri_pristup,
    provjeri_vrijeme,
)

with open("logistika_30.json", "r", encoding="utf-8") as fajl:
    podaci = json.load(fajl)
marketi = podaci["marketi"]
rute = podaci["pocetne_rute"]
flota = podaci["flota"]
greske_posjeta = provjera(marketi, rute)
greske_flote = provjeri_flotu(rute, flota)

greske = greske_posjeta + greske_flote

if not greske_posjeta:
    greske.extend(provjeri_pristup(marketi, rute))
    greske.extend(provjeri_vrijeme(marketi, rute, podaci["centar"]))

    if not greske_flote:
        greske.extend(provjeri_kapacitet(marketi, rute, flota))

print(greske)