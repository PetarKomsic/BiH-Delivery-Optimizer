from ruta import simuliraj_rutu, ucitaj_instancu
from validator import provjera, provjeri_flotu

def ocijeni(inst, rjesenje):
    trosak = 0
    udaljenost = 0
    greske = []
    rute = []
    for ruta in rjesenje:
        tip = ruta["tip"]
        market_ids = ruta["marketi"]
        if not market_ids:
            continue
        rezultat = simuliraj_rutu(inst, tip, market_ids)
        trosak += rezultat["trosak_bam"]
        udaljenost+=rezultat["udaljenost_km"]
        greske.extend(rezultat["greske"])
        rute.append({
            "vozilo_id": f"{tip}_{len(rute)+1}",
            "tip": tip,
            "dostave": rezultat["dostave"]
        })
    greske.extend(provjera(inst["marketi"], rute))
    greske.extend(provjeri_flotu(rute, inst["flota"]))
    return {"trosak": trosak, "udaljenost": udaljenost, "greske": greske}
if __name__ == "__main__":
    inst = ucitaj_instancu("logistika_30.json")

    rjesenje = []
    for r in inst["pocetne_rute"]:
        market_ids = []
        for dostava in r["dostave"]:
            market_ids.append(dostava["id"])
        rjesenje.append({"tip": r["tip"], "marketi": market_ids})
    ocjena = ocijeni(inst, rjesenje)
    print(f"{ocjena['trosak']:.2f}", ocjena["greske"])