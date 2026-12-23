def provjera(marketi, rute):
    ocekivani_id = set()
    for market in marketi:
        ocekivani_id.add(market["id"])
    posjete = {}
    for ruta in rute:
        for dostava in ruta["dostave"]:
            marketid = dostava["id"]
            posjete[marketid] = posjete.get(marketid, 0) + 1
    greske = []
    for market_id in sorted(ocekivani_id):
        broj_posjeta = posjete.get(market_id, 0)
        if broj_posjeta == 0:
            greske.append(f"Market {market_id} nije posjećen.")
        elif broj_posjeta > 1:
            greske.append(f"Market {market_id} posjećen je {broj_posjeta} puta.")

    for market_id in posjete:
        if market_id not in ocekivani_id:
            greske.append(f"Ruta sadrži nepoznat market {market_id}.")

    return greske

def provjeri_kapacitet(marketi, rute, flota):
    kolicine = {}
    for market in marketi:
        kolicine[market["id"]] = market["kolicina_kg"]

    greske = []
    for ruta in rute:
        teret = 0
        for dostava in ruta["dostave"]:
            teret += kolicine.get(dostava["id"], 0)  # nepoznat market već prijavljuje provjera

        tip = ruta["tip"]
        if tip not in flota:
            continue  # nepoznat tip već prijavljuje provjeri_flotu
        kapacitet = flota[tip]["kapacitet_kg"]
        if teret > kapacitet:
            greske.append(
                f"Vozilo {ruta['vozilo_id']} nosi {teret} kg, "
                f"a kapacitet mu je {kapacitet} kg."
            )

    return greske

def provjeri_pristup(marketi, rute):
    dozvoljeni_tipovi = {}
    for market in marketi:
        dozvoljeni_tipovi[market["id"]] = market["dozvoljena_vozila"]

    greske = []
    for ruta in rute:
        tip = ruta["tip"]

        for dostava in ruta["dostave"]:
            market_id = dostava["id"]
            if market_id not in dozvoljeni_tipovi:
                continue

            if tip not in dozvoljeni_tipovi[market_id]:
                greske.append(
                    f"Vozilo {ruta['vozilo_id']} tipa {tip} "
                    f"ne smije dostaviti robu u market {market_id}."
                )

    return greske

def provjeri_flotu(rute, flota):
    greske = []
    koristena_vozila = set()
    broj_po_tipu = {}

    for ruta in rute:
        vozilo_id = ruta["vozilo_id"]
        tip = ruta["tip"]

        if vozilo_id in koristena_vozila:
            greske.append(f"Vozilo {vozilo_id} ima više od jedne rute.")
        koristena_vozila.add(vozilo_id)

        if not ruta["dostave"]:
            greske.append(f"Vozilo {vozilo_id} ima praznu rutu.")

        if tip not in flota:
            greske.append(f"Vozilo {vozilo_id} ima nepoznat tip {tip}.")
            continue

        broj_po_tipu[tip] = broj_po_tipu.get(tip, 0) + 1

    for tip, broj_ruta in broj_po_tipu.items():
        raspolozivo = flota[tip]["broj"]
        if broj_ruta > raspolozivo:
            greske.append(
                f"Za tip {tip} planirano je {broj_ruta} ruta, "
                f"a raspoloživo je {raspolozivo} vozila."
            )

    return greske

def provjeri_vrijeme(marketi, rute, centar):
    greske = []
    market_po_id = {}
    for market in marketi:
        market_po_id[market["id"]] = market

    for ruta in rute:
        vozilo_id = ruta["vozilo_id"]
        polazak = ruta["polazak_s"]
        povratak = ruta["povratak_s"]

        if not centar["otvara_s"] <= polazak <= povratak <= centar["zatvara_s"]:
            greske.append(
                f"Vozilo {vozilo_id} ima neispravan polazak ili povratak "
                f"({polazak}–{povratak} s od ponoći)."
            )

        for dostava in ruta["dostave"]:
            market_id = dostava["id"]
            if market_id not in market_po_id:
                continue
            market = market_po_id[market_id]
            pocetak = dostava["pocetak_istovara_s"]

            if pocetak < dostava["dolazak_s"]:
                greske.append(
                    f"Vozilo {vozilo_id} počinje istovar u marketu "
                    f"{market_id} prije dolaska."
                )

            if not market["termin_od_s"] <= pocetak <= market["termin_do_s"]:
                greske.append(
                    f"Vozilo {vozilo_id} počinje istovar u marketu "
                    f"{market_id} izvan dopuštenog termina."
                )

    return greske