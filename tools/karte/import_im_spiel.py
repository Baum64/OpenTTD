"""gdb-Skript fuer szenario_bauen.sh: baut Teile des Szenarios im unveraenderten Spiel.

SCHRITT=gewaesser  laedt die Hoehenkarte im Editor und setzt Fluesse und Seen mit
                   demselben Befehl wie das Flusswerkzeug des Editors (CmdBuildCanal).
                   Entfernt ausserdem Felsen im Meer nahe der Kueste.
SCHRITT=staedte    importiert die Staedte mit derselben Funktion wie der Knopf
                   "Aus Datei laden" (LoadTownData).
SCHRITT=einstellungen  aendert nur Kalendertempo, Wertverlust der Fracht, Verteilung der Fahrgaeste
                       und Zuglaenge.

Im ARBEITSORDNER liegt die geladene Datei DATEI; am Ende ist sie das neue Szenario.
"""

import json
import os
import shutil
import sys

import gdb

ORDNER = os.environ["ARBEITSORDNER"]
DATEI = os.path.join(ORDNER, os.environ["DATEI"])
SCHRITT = os.environ["SCHRITT"]
KUESTENNAH = 3  # Felder; naeher an Land werden Felsen im Meer entfernt


def ganzzahl(wert):
    """Entpackt typisierte Ganzzahlen wie TileIndex."""
    while wert.type.strip_typedefs().code == gdb.TYPE_CODE_STRUCT:
        felder = wert.type.strip_typedefs().fields()
        eigene = [f for f in felder if not f.is_base_class and hasattr(f, "bitpos")]
        wert = wert[(eigene or felder)[0]]
    return int(wert)


def pool(name):
    """Liefert alle belegten Eintraege eines Objektpools."""
    p = gdb.parse_and_eval(name)
    start = p["data"]["_M_impl"]["_M_start"]
    zeiger = [start[i] for i in range(int(p["first_unused"]))]
    return [z.dereference() for z in zeiger if int(z.cast(gdb.lookup_type("unsigned long")))]


def kartenspeicher():
    """Liest die Felder Typ, m1 und m5 aller Kartenfelder."""
    feld = gdb.lookup_type("Tile::TileBase")
    lage = {f.name: f.bitpos // 8 for f in feld.fields()}
    start = int(gdb.parse_and_eval("(unsigned long)&Tile::base_tiles[0]"))
    daten = bytes(gdb.selected_inferior().read_memory(start, ganzzahl(gdb.parse_and_eval("Map::size")) * feld.sizeof))
    return [daten[lage[name]::feld.sizeof] for name in ("type", "m1", "m5")]


def wasserfelder(breite):
    """Liest aus dem Kartenspeicher, welche Felder Fluss sind."""
    typen, m1, _ = kartenspeicher()
    wasser = int(gdb.parse_and_eval("(int)TileType::Water"))
    fluss = int(gdb.parse_and_eval("(int)WaterClass::River"))
    return {i for i, t in enumerate(typen) if t >> 4 == wasser and m1[i] >> 5 & 3 == fluss}


def kuestenfelsen(breite):
    """Felsen im Meer nahe am Land. Schiffe kommen dort nicht durch, das Spiel verteilt sie zufaellig."""
    typen, _, m5 = kartenspeicher()
    wasser = int(gdb.parse_and_eval("(int)TileType::Water"))
    frei, fels = (int(gdb.parse_and_eval(f"(int)WaterTileType::{name}")) for name in ("Clear", "ClearRocks"))

    def meer(i):
        return typen[i] >> 4 == wasser and m5[i] >> 4 in (frei, fels)

    nah = range(-KUESTENNAH, KUESTENNAH + 1)
    felsen = (i for i, t in enumerate(typen) if t >> 4 == wasser and m5[i] >> 4 == fels)
    # Am Kartenrand liegen Sonderfelder; dort fahren ohnehin keine Schiffe.
    innen_x, innen_y = (range(KUESTENNAH + 1, n - KUESTENNAH - 1) for n in (breite, len(typen) // breite))
    return [i for i in felsen if i % breite in innen_x and i // breite in innen_y
            and not all(meer(i + a + b * breite) for a in nah for b in nah)]


def gewaesser_setzen(breite):
    """Ruft fuer jeden Streifen CmdBuildCanal auf und prueft das Ergebnis im Speicher."""
    with open(ORDNER + "/gewaesser.json", encoding="utf-8") as datei:
        streifen = json.load(datei)
    gdb.execute("set var $platz = (char *)malloc(64)")
    gdb.execute("call (void *)memset($platz, 0, 64)")
    platz = int(gdb.parse_and_eval("(unsigned long)$platz"))
    ausfuehren = 1 << int(gdb.parse_and_eval("(int)DoCommandFlag::Execute"))
    speicher = gdb.selected_inferior()
    speicher.write_memory(platz, ausfuehren.to_bytes(8, "little"))
    befehl = ("CmdBuildCanal(*(DoCommandFlags *)$platz, *(TileIndex *)($platz + 16), "
              "*(TileIndex *)($platz + 32), WaterClass::{}, false)")

    def setzen(von, bis, art):
        speicher.write_memory(platz + 16, von.to_bytes(4, "little"))
        speicher.write_memory(platz + 32, bis.to_bytes(4, "little"))
        gdb.parse_and_eval(befehl.format(art))

    for z1, s1, z2, s2 in streifen:
        setzen(s1 * breite + z1, s2 * breite + z2, "River")
    felsen = kuestenfelsen(breite)
    for feld in felsen:
        setzen(feld, feld, "Sea")
    soll = {s * breite + z for z1, s1, z2, s2 in streifen for z in range(z1, z2 + 1) for s in range(s1, s2 + 1)}
    ist = wasserfelder(breite)
    return {"soll": len(soll), "gesetzt": len(soll & ist), "zusaetzlich": len(ist - soll),
            "felsen": len(felsen), "felsen_uebrig": len(kuestenfelsen(breite)),
            "fehlend": sorted((i % breite, i // breite) for i in soll - ist)[:50]}


def staedte_importieren(breite):
    """Importiert die Staedte und liest sie aus dem Spiel zurueck."""
    gdb.execute(f"set var _random.state[0] = {1000003 * int(os.environ['STARTWERT'])}")
    vorher = wasserfelder(breite)
    # Der Dateiname ist noch gesetzt; unter ihm liegen nun die Staedte.
    shutil.copy(ORDNER + "/staedte.json", DATEI)
    gdb.execute("call (void)LoadTownData()")
    staedte = []
    for t in pool("_town_pool"):
        text = t["name"]["_M_dataplus"]["_M_p"].string("utf-8", length=int(t["name"]["_M_string_length"]))
        feld = ganzzahl(t["xy"])
        staedte.append({"name": text, "x": feld % breite, "y": feld // breite,
                        "population": int(t["cache"]["population"])})
    return {"staedte": staedte, "schilder": len(pool("_sign_pool")),
            "ueberbrueckt": len(vorher - wasserfelder(breite))}


def einstellungen_setzen(breite):
    """Aendert die Einstellungen eines fertigen Szenarios und prueft, dass die Staedte bleiben."""
    def staedte():
        return [(ganzzahl(t["xy"]), int(t["cache"]["population"])) for t in pool("_town_pool")]

    vorher = staedte(), wasserfelder(breite)
    minuten = int(os.environ["MINUTEN"])
    gdb.execute(f"set var _settings_game.economy.timekeeping_units = (TimekeepingUnits){int(minuten != 12)}")
    gdb.execute(f"set var _settings_game.economy.minutes_per_calendar_year = {minuten}")
    gdb.execute(f"set var _settings_game.economy.cargo_aging_rate = {int(os.environ['WERTVERLUST'])}")
    for was in ("pax", "mail"):
        gdb.execute(f"set var _settings_game.linkgraph.distribution_{was} = (DistributionType){int(os.environ['VERTEILUNG'])}")
    gdb.execute(f"set var _settings_game.vehicle.max_train_length = {int(os.environ['ZUGLAENGE'])}")
    gdb.execute(f"set var _settings_game.order.station_length_loading_penalty = {int(os.environ['LADESTRAFE'])}")
    # Wie beim Umschalten im Editor: stellt auch das Wirtschaftsdatum um.
    gdb.execute("call (void)ChangeTimekeepingUnits()")
    if vorher != (staedte(), wasserfelder(breite)):
        raise gdb.error("Staedte oder Fluesse haben sich geaendert")
    return {"staedte": len(vorher[0])}


def einstellungen_pruefen():
    """Ungueltige Werte in der openttd.cfg ersetzt das Spiel stillschweigend durch die Voreinstellung."""
    for einstellung, soll in (("minutes_per_calendar_year", "MINUTEN"), ("cargo_aging_rate", "WERTVERLUST")):
        if int(gdb.parse_and_eval(f"_settings_game.economy.{einstellung}")) != int(os.environ[soll]):
            raise gdb.error(f"{einstellung} wurde nicht uebernommen")
    for was in ("pax", "mail"):
        if int(gdb.parse_and_eval(f"(int)_settings_game.linkgraph.distribution_{was}")) != int(os.environ["VERTEILUNG"]):
            raise gdb.error(f"distribution_{was} wurde nicht uebernommen")
    for einstellung, soll in (("vehicle.max_train_length", "ZUGLAENGE"), ("order.station_length_loading_penalty", "LADESTRAFE")):
        if int(gdb.parse_and_eval(f"_settings_game.{einstellung}")) != int(os.environ[soll]):
            raise gdb.error(f"{einstellung} wurde nicht uebernommen")


SCHRITTE = {"gewaesser": gewaesser_setzen, "staedte": staedte_importieren, "einstellungen": einstellungen_setzen}

try:
    for vorbereitung in ("set pagination off", "set confirm off", "set debuginfod enabled off",
                         "break StateGameLoop if (int)_game_mode == 2", "run", "disable 1"):
        gdb.execute(vorbereitung)
    if SCHRITT != "einstellungen":
        einstellungen_pruefen()
    seite = ganzzahl(gdb.parse_and_eval("Map::size_x"))
    ergebnis = SCHRITTE[SCHRITT](seite)
    einstellungen_pruefen()
    # Speichert im Editor als Szenario unter dem weiterhin gesetzten Dateinamen.
    gdb.execute("set var _switch_mode = SwitchMode::SaveGame")
    gdb.execute("continue")
    with open(f"{ORDNER}/{SCHRITT}_ergebnis.json", "w", encoding="utf-8") as ausgabe:
        json.dump(ergebnis, ausgabe, ensure_ascii=False)
except gdb.error as fehler:
    print("FEHLER:", fehler)
    sys.exit(1)
