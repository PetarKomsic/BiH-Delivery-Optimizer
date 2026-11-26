import json
def vrijeme(sekunde):
    return f"{sekunde // 3600:02d}:{(sekunde % 3600) // 60:02d}"
with open("logistika_30.json", "r", encoding="utf-8") as fajl:
    podaci = json.load(fajl)
brojMarketa = len(podaci["marketi"])
kolicinaRobe = 0
for i in range(len(podaci["marketi"])):
    kolicinaRobe += podaci["marketi"][i]["kolicina_kg"]
brojKombija = podaci["flota"]["kombi"]["broj"]
brojKamiona = podaci["flota"]["kamion"]["broj"]
for i in range(3):
    market = podaci["marketi"][i]
    print(f'ID marketa: {market["id"]}, Kolicina robe: {market["kolicina_kg"]}, Vrijeme istovara: {market["istovar_s"]//60}, Termin: {vrijeme(market["termin_od_s"])} - {vrijeme(market["termin_do_s"])}, Dozvoljena vozila: {market["dozvoljena_vozila"]}')

print(type(podaci["pocetne_rute"]))
print(podaci["pocetne_rute"])