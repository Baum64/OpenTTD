#!/usr/bin/env python3
"""Setzt das Spielskript mit den Liefervertraegen in fertige Szenarien ein, alles andere bleibt.

Aufruf: skript_einsetzen.py <Szenario> ...    zum Beispiel: skript_einsetzen.py braunschweig_industrie
Das Szenario speichert nur den Namen des Skripts. Beim Start sucht das Spiel es in game/ neben dem Programm.
Braucht gdb und einen Build mit Debug-Infos (RelWithDebInfo) in build/. Nach jedem Neubau eines Szenarios wiederholen.
"""

import shutil
import sys

from newgrf_einsetzen import HIER, KOPF, spiel

SKRIPT = "Liefervertraege"


def einsetzen(quelle, arbeit, name=SKRIPT, ordner=None):
    """Setzt das Skript in eine Kopie von quelle ein und liefert deren Pfad. Prueft danach, dass sonst alles gleich ist.

    ordner: eigenes Skript statt des mitgelieferten, fuer Tests.
    """
    shutil.rmtree(arbeit, ignore_errors=True)
    arbeit.mkdir(parents=True)
    shutil.copy(quelle, arbeit / "karte.scn")
    if ordner:
        shutil.copytree(ordner, arbeit / "game" / "test")
    davor = spiel(arbeit, "skript", KOPF + f"[game_scripts]\n{name} =\n")
    danach = spiel(arbeit, "pruefen", KOPF)
    if danach["skript"] != name:
        raise RuntimeError(f"{quelle}: Skript steht nicht im Szenario, sondern: {danach['skript']!r}")
    for was in ("staedte", "gelaende", "industrien", "newgrfs"):
        if davor[was] != danach[was]:
            raise RuntimeError(f"{quelle}: {was} hat sich geaendert")
    return arbeit / "karte.scn"


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    for name in sys.argv[1:]:
        ziel = HIER / "ausgabe" / f"{name}.scn"
        shutil.copy(einsetzen(ziel, HIER / "cache" / "skript" / name), ziel)
        print(f"{name}: Skript {SKRIPT} eingesetzt, alles andere unveraendert")


if __name__ == "__main__":
    main()
