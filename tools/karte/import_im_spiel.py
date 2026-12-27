"""gdb-Skript: importiert die Staedte im Szenario-Editor und speichert das Szenario.

Ruft im unveraenderten Spiel dieselbe Funktion auf wie der Knopf "Aus Datei
laden" (LoadTownData). Wird von szenario_bauen.sh gestartet. Im Arbeitsordner
liegen karte.png und staedte.json; danach ist karte.png das Szenario und
ergebnis.json enthaelt die tatsaechlichen Staedte.
"""

import json
import os
import shutil

import gdb

ORDNER = os.environ["ARBEITSORDNER"]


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


for befehl in ("set pagination off", "set confirm off", "set debuginfod enabled off",
               "break StateGameLoop if (int)_game_mode == 2", "run", "disable 1"):
    gdb.execute(befehl)

# Der Dateiname der Hoehenkarte ist noch gesetzt; unter ihm liegen nun die Staedte.
shutil.copy(ORDNER + "/staedte.json", ORDNER + "/karte.png")
gdb.execute("call (void)LoadTownData()")

breite = ganzzahl(gdb.parse_and_eval("Map::size_x"))
staedte = []
for t in pool("_town_pool"):
    text = t["name"]["_M_dataplus"]["_M_p"].string("utf-8", length=int(t["name"]["_M_string_length"]))
    feld = ganzzahl(t["xy"])
    staedte.append({"name": text, "x": feld % breite, "y": feld // breite,
                    "population": int(t["cache"]["population"])})
with open(ORDNER + "/ergebnis.json", "w", encoding="utf-8") as datei:
    json.dump({"staedte": staedte, "schilder": len(pool("_sign_pool"))}, datei, ensure_ascii=False)

# Speichert im Editor als Szenario unter dem weiterhin gesetzten Dateinamen.
gdb.execute("set var _switch_mode = SwitchMode::SaveGame")
gdb.execute("continue")
