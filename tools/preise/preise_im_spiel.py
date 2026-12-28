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
FRACHT = {"Passagiere": 0, "Kohle": 1, "Post": 2, "Oel": 3, "Gueter": 5, "Holz": 7, "Eisenerz": 8, "Stahl": 9}


def zahl(wert):
    """Entpackt Money und andere Zahlen in einem Struct."""
    while wert.type.strip_typedefs().code == gdb.TYPE_CODE_STRUCT:
        felder = wert.type.strip_typedefs().fields()
        wert = wert[([f for f in felder if not f.is_base_class and hasattr(f, "bitpos")] or felder)[0]]
    return int(wert)


def lesen():
    """Liest direkt aus dem Speicher; Price und Frachtnummer sind die Stelle in der Tabelle."""
    speicher = gdb.selected_inferior()
    anfang = int(gdb.parse_and_eval("(unsigned long)&_price"))
    ergebnis = {}
    for name in PREISE:
        stelle = int(gdb.parse_and_eval(f"(int)Price::{name}"))
        ergebnis[name] = int.from_bytes(bytes(speicher.read_memory(anfang + 8 * stelle, 8)), "little", signed=True)
    fracht = gdb.parse_and_eval("(CargoSpec *)&CargoSpec::array")
    for name, nummer in FRACHT.items():
        ergebnis[name] = zahl(fracht[nummer]["current_payment"])
    return ergebnis


try:
    for vorbereitung in ("set pagination off", "set confirm off", "set debuginfod enabled off",
                         "break StateGameLoop if (int)_game_mode == 2", "run", "disable 1"):
        gdb.execute(vorbereitung)
    vorher = lesen()
    # CopyGRFConfigList ersetzt die Liste; andere NewGRFs im Szenario gingen dabei verloren.
    liste = gdb.parse_and_eval("_grfconfig")["_M_impl"]
    if int(liste["_M_start"]) != int(liste["_M_finish"]):
        raise gdb.error("Das Szenario enthaelt schon NewGRFs, das Einsetzen wuerde sie entfernen")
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
