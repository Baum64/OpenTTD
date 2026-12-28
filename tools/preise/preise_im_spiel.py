"""gdb-Skript fuer preise_einsetzen.py: setzt die NewGRF-Datei im unveraenderten Spiel in das Szenario ein.

Uebernimmt die NewGRF-Liste aus der openttd.cfg des ARBEITSORDNERs in das geladene Szenario, laedt sie neu
und speichert. Vorher und nachher werden die wirksamen Preise ausgelesen.
"""

import json
import os
import sys

import gdb

ORDNER = os.environ["ARBEITSORDNER"]
PREISE = ("BuildRail", "BuildRoad", "BuildBridge", "BuildTunnel", "BuildSignals", "BuildStationRail", "BuildVehicleTrain",
          "BuildVehicleWagon", "BuildVehicleRoad", "BuildVehicleShip", "BuildVehicleAircraft", "RunningTrainSteam",
          "RunningTrainDiesel", "RunningTrainElectric", "RunningRoadveh", "RunningShip", "RunningAircraft")
# Ueber das Kuerzel, denn OpenGFX+ Industries verschiebt die Frachtnummern.
FRACHT = {"Passagiere": "PASS", "Kohle": "COAL", "Post": "MAIL", "Oel": "OIL_", "Gueter": "GOOD", "Holz": "WOOD",
          "Eisenerz": "IORE", "Stahl": "STEL"}


def zahl(wert):
    """Entpackt Money und andere Zahlen in einem Struct."""
    while wert.type.strip_typedefs().code == gdb.TYPE_CODE_STRUCT:
        felder = wert.type.strip_typedefs().fields()
        wert = wert[([f for f in felder if not f.is_base_class and hasattr(f, "bitpos")] or felder)[0]]
    return int(wert)


def lesen():
    """Liest direkt aus dem Speicher; Price ist die Stelle in der Tabelle."""
    speicher = gdb.selected_inferior()
    anfang = int(gdb.parse_and_eval("(unsigned long)&_price"))
    ergebnis = {}
    for name in PREISE:
        stelle = int(gdb.parse_and_eval(f"(int)Price::{name}"))
        ergebnis[name] = int.from_bytes(bytes(speicher.read_memory(anfang + 8 * stelle, 8)), "little", signed=True)
    fracht = gdb.parse_and_eval("(CargoSpec *)&CargoSpec::array")
    kuerzel = [bytes(speicher.read_memory(int(fracht[i]["label"].address), 4)) for i in range(64)]
    for name, label in FRACHT.items():
        nummer = next(i for i, k in enumerate(kuerzel) if label.encode() in (k, k[::-1]))
        ergebnis[name] = zahl(fracht[nummer]["current_payment"])
    return ergebnis


def kennungen(name):
    """Kennungen aller NewGRFs einer Liste."""
    liste = gdb.parse_and_eval(name)["_M_impl"]
    von, bis = (int(liste[n].cast(gdb.lookup_type("unsigned long"))) for n in ("_M_start", "_M_finish"))
    return {bytes(gdb.selected_inferior().read_memory(
        int(gdb.parse_and_eval(f"(unsigned long)&(*(GRFConfig **){a})->ident.grfid")), 4)).hex() for a in range(von, bis, 8)}


try:
    for vorbereitung in ("set pagination off", "set confirm off", "set debuginfod enabled off",
                         "break StateGameLoop if (int)_game_mode == 2", "run", "disable 1"):
        gdb.execute(vorbereitung)
    vorher = lesen()
    # CopyGRFConfigList ersetzt die Liste; NewGRFs, die nur im Szenario stehen, gingen dabei verloren.
    if kennungen("_grfconfig") - kennungen("_grfconfig_newgame"):
        raise gdb.error("Das Szenario enthaelt weitere NewGRFs, das Einsetzen wuerde sie entfernen")
    gdb.execute("call CopyGRFConfigList(_grfconfig, _grfconfig_newgame, false)")
    gdb.execute("call ReloadNewGRFData()")
    nachher = lesen()
    gdb.execute("set var _switch_mode = SwitchMode::SaveGame")
    gdb.execute("continue")
    with open(ORDNER + "/preise.json", "w", encoding="utf-8") as datei:
        json.dump({"vorher": vorher, "nachher": nachher}, datei)
except (gdb.error, gdb.MemoryError) as fehler:
    print("FEHLER:", fehler)
    sys.exit(1)
