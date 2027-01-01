#!/usr/bin/env python3
"""Prueft im echten Spiel Bahnuebergaenge und ein Bahnnetz mit mehreren Linien.

Aufruf: netztest.py niedersachsen|deutschland <Versuch> [Optionen, siehe --help]

netz          Stahl aus Salzgitter und Peine faehrt auf einem gemeinsamen Gleis in denselben Bahnhof in Wolfsburg.
getrennt      Dasselbe mit eigener Strecke je Linie, zum Vergleich.
ausweichen    Wie netz, aber mit Ausweichgleisen, an denen sich Zuege begegnen koennen.
zweigleisig   Wie netz, aber mit je einem Gleis pro Richtung und Signalen unterwegs.
uebergang     Stahlzuege aus Peine queren die Lkw-Strasse von Salzgitter nach Wolfsburg.
dauerbetrieb  Haertetest: Auf der kurzen Kohlestrecke queren staendig pendelnde Zuege eine Strasse mit mindestens
              30 Lkw. Niemand wartet auf volle Ladung, der Gewinn ist deshalb ohne Aussage.

Mit --pendeln warten auch die Stahlzuege nicht auf volle Ladung. Die Zahl der Fahrten zeigt dann, wie viel Verkehr
die Strecke schafft; der Gewinn ist ohne Aussage. Diese Belastungstests haben fast unbegrenzt Kredit, die anderen
den normalen Rahmen.
"""

import argparse
import sys

import doppelgleis
import erzeuge_karte as karte
import liefertest
import schiffstest
import zugtest
from liefertest import BAEUME, FREI, STRASSE

ERZ = ("Erz", "IORE", "Grube Haverlahwiese", "Salzgitter AG")
ERZ_PEINE = ("Erz Peine", "IORE", "Grube Bülten-Adenstedt", "Peiner Träger")
STAHL = ("Stahl", "STEL", "Salzgitter AG", "Volkswagenwerk Wolfsburg")
STAHL_PEINE = ("Stahl Peine", "STEL", "Peiner Träger", "Volkswagenwerk Wolfsburg")
KOHLE = ("Kohle", "COAL", "Bergwerk Ost", "Kraftwerk Bergkamen")
KETTEN = (ERZ, ERZ_PEINE, STAHL, STAHL_PEINE, KOHLE)


def strasse_eintragen(k, name):
    """Traegt die geplante Lkw-Strasse in die Karte ein; Gleise duerfen nur gerade, ebene Stuecke queren."""
    alle, depots = k.strecken[name]
    k.belegt |= {(d[0], d[1]) for d in depots}
    zufahrt = {(d[2], d[3]) for d in depots}
    for i, f in enumerate(alle):
        nachbarn = [n for n in alle[max(i - 1, 0):i + 2] if abs(n[0] - f[0]) + abs(n[1] - f[1]) == 1]
        gerade = len(nachbarn) == 2 and (nachbarn[0][0] == nachbarn[1][0] or nachbarn[0][1] == nachbarn[1][1])
        if gerade and k.eben(*f) and k.art(*f) in (FREI, BAEUME) and f not in zufahrt:
            stelle = f[1] * k.breite + f[0]
            k.roh[stelle] = STRASSE << 4 | k.roh[stelle] & 0x0F
            k.m5[stelle] = 0xA if nachbarn[0][1] == nachbarn[1][1] else 0x5
        else:
            k.belegt.add(f)


def planen(k, werke, o):
    def zug(kette, bahnsteig, zuege, **mehr):
        return zugtest.kette_planen(k, werke, *kette, bahnsteig=bahnsteig, zuege=zuege, **mehr)

    voll = not o.pendeln
    if o.versuch == "dauerbetrieb":
        strasse = liefertest.kette_planen(k, werke, "Kohle Lkw", *KOHLE[1:], voll=False, anfangs=30, schub=10)
        strasse_eintragen(k, "Kohle Lkw")
        return [strasse, zug(KOHLE, 3, o.zuege, queren=True, voll=False)]
    tabellen = [zug(ERZ, 3, 1), zug(ERZ_PEINE, 3, 1)]
    if o.versuch == "getrennt":
        return [*tabellen, zug(STAHL, 5, o.zuege, voll=voll), zug(STAHL_PEINE, 5, o.zuege, voll=voll)]
    if o.versuch in ("netz", "ausweichen"):
        nachtrag = (lambda *stamm: doppelgleis.ausweichen(*stamm, 5, o.ausweichgleise)) if o.versuch == "ausweichen" else None
        return [*tabellen, zug(STAHL, 5, o.zuege, voll=voll),
                zug(STAHL_PEINE, 5, o.zuege, voll=voll, anschluss="Stahl", nachtrag=nachtrag)]
    if o.versuch == "zweigleisig":
        return [*tabellen, *doppelgleis.netz_planen(k, werke, STAHL, STAHL_PEINE, 5, o.zuege, voll, o.bahnsteige, o.durchgang, o.zweiter_zielbahnhof)]
    tabellen.append(liefertest.kette_planen(k, werke, *STAHL))
    strasse_eintragen(k, "Stahl")
    return [*tabellen, zug(STAHL_PEINE, 5, o.zuege, queren=True)]


# Setzt bei jedem Fahrzeug, das eine KI startet, das Kennzeichen VehicleFlag::KeepDistance.
ABSTAND = '''
import gdb
class Start(gdb.Breakpoint):
    def stop(self):
        try:
            w = gdb.selected_frame().read_var("veh_id")
            while w.type.strip_typedefs().code == gdb.TYPE_CODE_STRUCT:
                f = w.type.strip_typedefs().fields()
                w = w[([x for x in f if not x.is_base_class and hasattr(x, "bitpos")] or f)[0]]
            feld = gdb.parse_and_eval(f"&((BaseConsist *)_vehicle_pool.data[{int(w)}])->vehicle_flags")
            ort = gdb.selected_inferior()
            alt = int.from_bytes(bytes(ort.read_memory(int(feld), 2)), "little")
            ort.write_memory(int(feld), (alt | 1 << 11).to_bytes(2, "little"))
            print("@abstand fuer Fahrzeug", int(w), flush=True)
        except Exception as fehler:
            print("@FEHLER Abstand:", fehler, flush=True)
        return False
Start("CmdStartStopVehicle")
'''


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("region", choices=["niedersachsen", "deutschland"])
    p.add_argument("versuch", choices=["netz", "getrennt", "ausweichen", "zweigleisig", "uebergang", "dauerbetrieb"])
    p.add_argument("--pannen", type=int, choices=[0, 1, 2], default=0, help="0 keine, 1 reduziert (so stehen die Szenarien), 2 normal")
    p.add_argument("--zuege", type=int, default=2, help="Zuege je Linie")
    p.add_argument("--pendeln", action="store_true", help="Stahlzuege warten nicht auf volle Ladung")
    p.add_argument("--abstand", action="store_true", help="Zuege halten den automatischen Abstand, nur mit --pendeln sinnvoll")
    p.add_argument("--ausweichgleise", type=int, default=3, help="Zahl der Ausweichgleise bei ausweichen")
    p.add_argument("--bahnsteige", type=int, choices=[2, 4], nargs=2, default=[2, 2], metavar=("QUELLE", "ZIEL"),
                   help="Bahnsteige je Bahnhof bei zweigleisig, 2 oder 4")
    p.add_argument("--durchgang", action="store_true", help="Zielbahnhof zum Durchfahren mit Wendeschleife, bei zweigleisig")
    p.add_argument("--zweiter-zielbahnhof", action="store_true", help="eigener Zielbahnhof fuer die Linie aus Peine, bei zweigleisig")
    o = p.parse_args()
    karte.region_setzen(o.region)
    name = "_".join(["netztest", *(a.strip("-") for a in sys.argv[1:])])
    arbeit, ki = schiffstest.ordner_anlegen(name, f"{o.region}_industrie", "Liefertest")
    (arbeit / "lesen.cfg").write_text("[network]\nparticipate_survey = no\n")
    k = liefertest.karte_lesen(arbeit)
    werke = liefertest.werke_finden(k, KETTEN)
    print(" ".join(sys.argv[1:]))
    tabellen = planen(k, werke, o)
    (ki / "daten.nut").write_text(f"JAHRE <- {liefertest.JAHRE};\nZUGLAENGE <- 0;\nAUTOBAHN <- false;\nKETTEN <- [\n" + ",\n".join(tabellen) + "\n];\n", encoding="utf-8")
    (ki / "info.nut").write_text(liefertest.INFO)
    (ki / "main.nut").write_text(liefertest.HAUPT + zugtest.ZUG_KI + liefertest.BEOBACHTEN)
    (arbeit / "abstand.py").write_text(ABSTAND)
    schiffstest.spiel_starten(arbeit, 74 * 366 * (liefertest.JAHRE + 1), pannen=o.pannen,
                              viel_geld=o.pendeln or o.versuch == "dauerbetrieb", skript=arbeit / "abstand.py" if o.abstand else None)


if __name__ == "__main__":
    main()
