#!/usr/bin/env python3
"""Prueft im echten Spiel, ob eine Station hoechstens ihre Kapazitaet lagert.

Aufruf: lagertest.py [niedersachsen|deutschland|braunschweig] [Kette]

Ein einziger Lkw holt viel zu wenig ab, die Haltestelle laeuft deshalb voll. Eine Haltestelle mit einem Feld
fasst 200 + 100 = 300 Einheiten, siehe GetStationCargoCapacity in src/station_cmd.cpp.
"""

import re
import sys

import erzeuge_karte as karte
import liefertest
import schiffstest

KAPAZITAET = 300


def ersetzen(text, alt, neu):
    if text.count(alt) != 1:
        raise SystemExit(f"liefertest.py hat sich geaendert: {alt}")
    return text.replace(alt, neu)


def main():
    region = sys.argv[1] if len(sys.argv) > 1 else "braunschweig"
    name = sys.argv[2] if len(sys.argv) > 2 else "Erz"
    karte.region_setzen(region)
    arbeit, ki = schiffstest.ordner_anlegen(f"lagertest_{region}_{name}", f"{region}_industrie", "Liefertest")
    (arbeit / "lesen.cfg").write_text("[network]\nparticipate_survey = no\n")
    k = liefertest.karte_lesen(arbeit)
    kette = next(z for z in liefertest.KETTEN_REGION.get(region, liefertest.KETTEN) if z[0] == name)
    tabelle = liefertest.kette_planen(k, liefertest.werke_finden(k, [kette]), *kette, anfangs=1)
    (ki / "daten.nut").write_text(f"JAHRE <- 4;\nAUTOBAHN <- false;\nKETTEN <- [\n{tabelle}\n];\n", encoding="utf-8")
    (ki / "info.nut").write_text(liefertest.INFO)
    ki_text = ersetzen(liefertest.HAUPT + liefertest.BEOBACHTEN, "hoechstens = 60", "hoechstens = 1")
    zeile = "local wartet = AIStation.GetCargoWaiting(k.station, k.fracht);"
    ki_text = ersetzen(ki_text, zeile, zeile + '\n\t\t\tthis.Melde("lager " + wartet);')
    (ki / "main.nut").write_text(ki_text)
    schiffstest.spiel_starten(arbeit, 74 * 366 * 5)

    mengen = [int(m) for m in re.findall(r"@lager (\d+)", (arbeit / "log.txt").read_text(encoding="utf-8"))]
    if len(mengen) < 40:
        raise SystemExit("Lauf nicht vollstaendig")
    print(f"Lager je Monat: {mengen}")
    voll = max(mengen) > 0.8 * KAPAZITAET
    passt = max(mengen) <= KAPAZITAET
    print("bestanden" if voll and passt else "NICHT bestanden" + ("" if voll else ": Station wurde nie voll"))
    sys.exit(not (voll and passt))


if __name__ == "__main__":
    main()
