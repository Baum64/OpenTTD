#!/usr/bin/env python3
"""Prueft im echten Spiel, was Waren auf der Karte Braunschweig einbringen (Paket "Transportkosten" ab 1.2).

Aufruf: bezahltest.py [--alt Szenario]; ruft die Bezahlfunktion des Spiels auf und vergleicht sie mit der Formel aus logistik/logistik.nml.
Bei Fahrgaesten, Post und Wertsachen muss die Formel des Spiels unveraendert gelten. Zeiten in Perioden (je fuenf Tage).
--alt prueft, dass ein Szenario mit Paket 1.1 (v0.4 und frueher) fuer alle Frachten die alte Bezahlung behaelt.
"""

import argparse
import json
import os
import pathlib
import shutil
import subprocess

HIER = pathlib.Path(__file__).resolve().parent
KARTE = HIER.parents[1] / "tools" / "karte"
BUILD = HIER.parents[1] / "build"
# Nummer: Name, Perioden ohne Verlust, Perioden mit einfachem Verlust, neues Modell
FRACHT = {0: ("Fahrgaeste", 0, 10, False), 2: ("Post", 5, 10, False), 10: ("Wertsachen", 1, 32, False),
          1: ("Kohle", 60, 255, True), 3: ("Oel", 60, 255, True), 4: ("Vieh", 2, 10, True), 5: ("Gueter", 0, 5, True),
          6: ("Getreide", 30, 255, True), 7: ("Holz", 60, 255, True), 8: ("Eisenerz", 60, 255, True), 12: ("Stahl", 7, 255, True)}
WEITEN = (0, 1, 5, 14, 15, 33, 100, 101, 171, 343, 1000, 1535)
ZEITEN = (0, 6, 20, 80)
MENGE = 200
GDB = '''
import gdb, json
for c in ("set pagination off", "set debuginfod enabled off", "break StateGameLoop if (int)_game_mode == 1", "run"):
    gdb.execute(c)
gdb.execute("set var _settings_game.economy.cargo_aging_rate = 100")  # Zeiten unten sind schon umgerechnet
def zahl(w):
    while w.type.strip_typedefs().code == gdb.TYPE_CODE_STRUCT:
        w = w[w.type.strip_typedefs().fields()[0]]
    return int(w)
groesse = gdb.lookup_type("CargoSpec").sizeof
anfang = int(gdb.parse_and_eval("CargoSpec::array").address)
aus = {}
for f in FRACHT:
    preis = zahl(gdb.parse_and_eval(f"((CargoSpec*){anfang + f * groesse})->current_payment"))
    aus[f] = [preis, [[zahl(gdb.parse_and_eval(f"GetTransportedGoodsIncome({MENGE},{w},{z},(CargoType){f})")) for z in ZEITEN] for w in WEITEN]]
json.dump(aus, open(ORDNER + "/ergebnis.json", "w"))
gdb.execute("kill")
'''


def soll(preis, weite, zeit, a, b, neu):
    faktor = max(31, 255 - max(zeit - a, 0) - max(zeit - a - b, 0))
    if not neu:
        return preis * weite * faktor * MENGE / 2 ** 21
    felder = 2 * weite if weite < 15 else weite + 15 if weite <= 100 else 115 + (weite - 100) * 0.4
    return preis * felder * faktor * MENGE / 2 ** 21


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--alt", type=pathlib.Path)
    alt = p.parse_args().alt
    arbeit = KARTE / "cache" / ("bezahltest_alt" if alt else "bezahltest")
    shutil.rmtree(arbeit, ignore_errors=True)
    arbeit.mkdir(parents=True)
    shutil.copy(alt or KARTE / "ausgabe" / "braunschweig_industrie.scn", arbeit / "karte.scn")
    (arbeit / "openttd.cfg").write_text("[network]\nparticipate_survey = no\n")
    (arbeit / "messen.py").write_text(f"ORDNER = {str(arbeit)!r}\nFRACHT, WEITEN, ZEITEN, MENGE = {list(FRACHT)}, {WEITEN}, {ZEITEN}, {MENGE}\n{GDB}")
    host = ["flatpak-spawn", "--host", f"--directory={BUILD}"] if os.path.exists("/.flatpak-info") else []
    lauf = subprocess.run([*host, "timeout", "60", "gdb", "-q", "-batch", "-x", str(arbeit / "messen.py"), "--args", "./openttd",
                           "-c", str(arbeit / "openttd.cfg"), "-v", "null:ticks=5", "-s", "null", "-m", "null", "-b", "null",
                           "-g", str(arbeit / "karte.scn")], cwd=BUILD, capture_output=True, text=True, check=False)
    if not (arbeit / "ergebnis.json").exists():
        raise SystemExit((lauf.stdout + lauf.stderr)[-1500:])
    fehler = 0
    print(f"Einnahme fuer {MENGE} Einheiten ohne Zeitverlust, Felder:", *WEITEN)
    for f, (preis, werte) in json.loads((arbeit / "ergebnis.json").read_text()).items():
        name, a, b, neu = FRACHT[int(f)]
        neu = neu and not alt
        print(f"  {name:11}", *(w[0] for w in werte))
        for weite, zeile in zip(WEITEN, werte):
            for zeit, ist in zip(ZEITEN, zeile):
                erwartet = soll(preis, weite, zeit, a, b, neu)
                if abs(ist - erwartet) > 2 + preis * MENGE / 8192:  # ein Rundungsschritt des Spiels
                    fehler += 1
                    print(f"  FEHLER {name}, {weite} Felder, {zeit} Perioden: {ist} statt {erwartet:.0f}")
    print("bestanden" if not fehler else f"{fehler} Fehler")
    raise SystemExit(fehler > 0)


if __name__ == "__main__":
    main()
