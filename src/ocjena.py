"""Ocjena cijelog rješenja: ukupni trošak i lista svih prekršenih ograničenja."""
from ruta import simuliraj_rutu


def ocijeni(inst, rjesenje):
    """Vraća trošak, udaljenost i greške. Prazna lista grešaka znači da je rješenje dopustivo.

    Ograničenja jedne rute (prozori, pristup, kapacitet, povratak) provjerava simuliraj_rutu.
    Ovdje se provjerava ono što se vidi tek iz svih ruta zajedno: posjete marketa i broj vozila.
    """
    trosak = 0
    udaljenost = 0
    greske = []
    posjete = {}  # ID marketa -> broj posjeta
    vozila = {}  # tip -> broj korištenih vozila
    for ruta in rjesenje:
        tip = ruta["tip"]
        market_ids = ruta["marketi"]
        if not market_ids:
            continue  # prazna ruta = vozilo se ne koristi
        rezultat = simuliraj_rutu(inst, tip, market_ids)
        trosak += rezultat["trosak_bam"]
        udaljenost += rezultat["udaljenost_km"]
        greske.extend(rezultat["greske"])
        vozila[tip] = vozila.get(tip, 0) + 1
        for market_id in market_ids:
            posjete[market_id] = posjete.get(market_id, 0) + 1

    for market in inst["marketi"]:
        broj = posjete.get(market["id"], 0)
        if broj == 0:
            greske.append(f"Market {market['id']} nije posjećen.")
        elif broj > 1:
            greske.append(f"Market {market['id']} posjećen je {broj} puta.")
    for tip, broj in vozila.items():
        raspolozivo = inst["flota"][tip]["broj"]
        if broj > raspolozivo:
            greske.append(f"Za tip {tip} planirano je {broj} ruta, a raspoloživo je {raspolozivo} vozila.")
    return {"trosak": trosak, "udaljenost": udaljenost, "greske": greske}
