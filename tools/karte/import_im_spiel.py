"""gdb-Skript fuer szenario_bauen.sh: baut Teile des Szenarios im unveraenderten Spiel.

SCHRITT=gewaesser  laedt die Hoehenkarte im Editor und setzt Fluesse und Seen mit
                   demselben Befehl wie das Flusswerkzeug des Editors (CmdBuildCanal).
SCHRITT=staedte    importiert die Staedte mit derselben Funktion wie der Knopf
                   "Aus Datei laden" (LoadTownData).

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


def wasserfelder(breite):
    """Liest aus dem Kartenspeicher, welche Felder Fluss sind."""
    feld = gdb.lookup_type("Tile::TileBase")
    lage = {f.name: f.bitpos // 8 for f in feld.fields()}
    start = int(gdb.parse_and_eval("(unsigned long)&Tile::base_tiles[0]"))
    daten = bytes(gdb.selected_inferior().read_memory(start, breite * breite * feld.sizeof))
    typen, m1 = daten[lage["type"]::feld.sizeof], daten[lage["m1"]::feld.sizeof]
    wasser = int(gdb.parse_and_eval("(int)TileType::Water"))
    fluss = int(gdb.parse_and_eval("(int)WaterClass::River"))
    return {i for i, t in enumerate(typen) if t >> 4 == wasser and m1[i] >> 5 & 3 == fluss}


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
              "*(TileIndex *)($platz + 32), WaterClass::River, false)")
    for z1, s1, z2, s2 in streifen:
        speicher.write_memory(platz + 16, (s1 * breite + z1).to_bytes(4, "little"))
        speicher.write_memory(platz + 32, (s2 * breite + z2).to_bytes(4, "little"))
        gdb.parse_and_eval(befehl)
    soll = {s * breite + z for z1, s1, z2, s2 in streifen for z in range(z1, z2 + 1) for s in range(s1, s2 + 1)}
    ist = wasserfelder(breite)
    return {"soll": len(soll), "gesetzt": len(soll & ist), "zusaetzlich": len(ist - soll),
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


try:
    for vorbereitung in ("set pagination off", "set confirm off", "set debuginfod enabled off",
                         "break StateGameLoop if (int)_game_mode == 2", "run", "disable 1"):
        gdb.execute(vorbereitung)
    seite = ganzzahl(gdb.parse_and_eval("Map::size_x"))
    ergebnis = gewaesser_setzen(seite) if SCHRITT == "gewaesser" else staedte_importieren(seite)
    # Speichert im Editor als Szenario unter dem weiterhin gesetzten Dateinamen.
    gdb.execute("set var _switch_mode = SwitchMode::SaveGame")
    gdb.execute("continue")
    with open(f"{ORDNER}/{SCHRITT}_ergebnis.json", "w", encoding="utf-8") as ausgabe:
        json.dump(ergebnis, ausgabe, ensure_ascii=False)
except gdb.error as fehler:
    print("FEHLER:", fehler)
    sys.exit(1)
