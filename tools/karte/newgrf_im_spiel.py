"""gdb-Skript fuer newgrf_einsetzen.py, laeuft im unveraenderten Spiel im Szenario-Editor.

SCHRITT=einsetzen  uebernimmt die NewGRF-Liste der openttd.cfg in das geladene Szenario, mit denselben
                   Funktionen wie das NewGRF-Fenster, und speichert es.
SCHRITT=pruefen    liest nur, was im Szenario steht.
SCHRITT=skript     uebernimmt das Spielskript der openttd.cfg in das Szenario und speichert es (skript_einsetzen.py).
"""

import hashlib
import json
import os
import sys

import gdb

ORDNER = os.environ["ARBEITSORDNER"]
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


def newgrfs(pruefen=True):
    """Kennungen der NewGRFs des Szenarios; mit pruefen Abbruch, wenn eine fehlt oder einen Fehler meldet."""
    grenzen = gdb.parse_and_eval("_grfconfig")["_M_impl"]
    von, bis = (int(grenzen[n].cast(gdb.lookup_type("unsigned long"))) for n in ("_M_start", "_M_finish"))
    liste = []
    for adresse in range(von, bis, 8):
        c = gdb.parse_and_eval(f"**(GRFConfig **){adresse}")
        kennung = bytes(gdb.selected_inferior().read_memory(int(c["ident"]["grfid"].address), 4)).hex().upper()
        fehler = c["errors"]["_M_impl"]
        if pruefen and (str(c["status"]) != "GRFStatus::Activated" or fehler["_M_start"] != fehler["_M_finish"]):
            raise gdb.error(f"NewGRF {kennung}: {c['status']}")
        liste.append(kennung)
    return liste


def skript(einstellungen):
    """Name des Spielskripts in _settings_game oder _settings_newgame, leer ohne Skript."""
    zeiger = gdb.parse_and_eval(f"*(GameConfig **)&{einstellungen}.script_config.game")
    return zeiger["name"]["_M_dataplus"]["_M_p"].string() if int(zeiger.cast(gdb.lookup_type("unsigned long"))) else ""


def bestand():
    """Alles, was sich nicht aendern darf. Vom Gelaende Hoehe, Feldart und Wasserart als Pruefsumme."""
    feld = gdb.lookup_type("Tile::TileBase")
    groesse = ganzzahl(gdb.parse_and_eval("Map::size"))
    start = int(gdb.parse_and_eval("(unsigned long)&Tile::base_tiles[0]"))
    daten = bytes(gdb.selected_inferior().read_memory(start, groesse * feld.sizeof))
    lage = {f.name: f.bitpos // 8 for f in feld.fields()}
    # Baeume breiten sich auch in den wenigen Ticks aus, auf Wiesen und auf Ufer. Sie gelten als das, was darunter liegt.
    wasser, baeume = (int(gdb.parse_and_eval(f"(int)TileType::{n}")) for n in ("Water", "Trees"))
    ufer = int(gdb.parse_and_eval("(int)TreeGround::Shore"))
    arten = bytes(t if t >> 4 != baeume else t & 0x0F | (wasser << 4 if m2 >> 6 == ufer else 0)
                  for t, m2 in zip(daten[lage["type"]::feld.sizeof], daten[lage["m2"]::feld.sizeof]))
    # Die Wasserart steht in m1 (Bits 5 und 6), bei anderen Feldarten bedeutet m1 etwas anderes.
    wasserart = bytes(m & 0x60 if t >> 4 == wasser else 0 for t, m in zip(arten, daten[lage["m1"]::feld.sizeof]))
    summe = hashlib.sha256(b"".join([arten, daten[lage["height"]::feld.sizeof], wasserart]))
    return {"staedte": [[ganzzahl(t["xy"]), int(t["cache"]["population"])] for t in pool("_town_pool")],
            "industrien": len(pool("_industry_pool")),
            "gelaende": summe.hexdigest()}


try:
    for vorbereitung in ("set pagination off", "set confirm off", "set debuginfod enabled off",
                         "break StateGameLoop if (int)_game_mode == 2", "run", "disable 1"):
        gdb.execute(vorbereitung)
    ergebnis = bestand()
    if SCHRITT == "einsetzen":
        vorhanden = newgrfs(pruefen=False)
        gdb.execute("call CopyGRFConfigList(_grfconfig, _grfconfig_newgame, false)")
        neu = newgrfs(pruefen=False)
        if set(vorhanden) - set(neu):
            raise gdb.error("Das Szenario enthaelt weitere NewGRFs, sie gingen verloren")
        # Neue hinten anhaengen schadet fertigen Werken nicht, solange sie weder Werke noch Frachtnummern aendern.
        if ergebnis["industrien"] and neu[:len(vorhanden)] != vorhanden:
            raise gdb.error("Das Szenario enthaelt schon Industrie, NewGRFs lassen sich nur hinten anhaengen")
        gdb.execute("call ReloadNewGRFData()")
    if SCHRITT == "skript":
        if not skript("_settings_newgame"):
            raise gdb.error("Das Spiel findet das Skript nicht")
        # Zeiger tauschen statt Funktionen aufrufen: So gehoert jede Einstellung weiter genau einem Besitzer.
        alt, neu = (f"*(GameConfig **)&_settings_{n}.script_config.game" for n in ("game", "newgame"))
        for befehl in (f"set $alt = {alt}", f"set var {alt} = {neu}", f"set var {neu} = $alt"):
            gdb.execute(befehl)
    ergebnis["newgrfs"] = newgrfs()
    ergebnis["skript"] = skript("_settings_game")
    if SCHRITT in ("einsetzen", "skript"):
        gdb.execute("set var _switch_mode = SwitchMode::SaveGame")
        gdb.execute("continue")
    else:
        gdb.execute("kill")
    with open(f"{ORDNER}/{SCHRITT}.json", "w", encoding="utf-8") as ausgabe:
        json.dump(ergebnis, ausgabe)
except (gdb.error, gdb.MemoryError) as fehler:
    print("FEHLER:", fehler)
    sys.exit(1)
