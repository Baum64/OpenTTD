#!/usr/bin/env python3
"""Prueft im echten Spiel Bahnuebergaenge und ein Bahnnetz mit mehreren Linien.

Aufruf: netztest.py [niedersachsen|deutschland] [netz|getrennt|zweigleisig|uebergang|dauerbetrieb] [Pannen 0-2] [Zuege je Linie] [pendeln]

netz          Stahl aus Salzgitter und Peine faehrt auf einem gemeinsamen Gleis in denselben Bahnhof in Wolfsburg.
getrennt      Dasselbe mit eigener Strecke je Linie, zum Vergleich.
zweigleisig   Wie netz, aber mit je einem Gleis pro Richtung und Signalen unterwegs.
uebergang     Stahlzuege aus Peine queren die Lkw-Strasse von Salzgitter nach Wolfsburg.
dauerbetrieb  Haertetest: Auf der kurzen Kohlestrecke queren staendig pendelnde Zuege eine Strasse mit mindestens
              30 Lkw. Niemand wartet auf volle Ladung, der Gewinn ist deshalb ohne Aussage.

pendeln: Bei netz, getrennt und zweigleisig warten die Stahlzuege nicht auf volle Ladung. Die Zahl der Fahrten
zeigt dann, wie viel Verkehr die Strecke schafft; der Gewinn ist ohne Aussage.

Belastungstests (pendeln, dauerbetrieb) haben fast unbegrenzt Kredit, die anderen den normalen Rahmen.

Pannen: 0 keine (Voreinstellung hier), 1 reduziert (so stehen die Szenarien), 2 normal.
"""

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


def planen(k, werke, versuch, zuege, voll):
    def zug(kette, bahnsteig, zuege, **mehr):
        return zugtest.kette_planen(k, werke, *kette, bahnsteig=bahnsteig, zuege=zuege, **mehr)

    if versuch == "dauerbetrieb":
        strasse = liefertest.kette_planen(k, werke, "Kohle Lkw", *KOHLE[1:], voll=False, anfangs=30, schub=10)
        strasse_eintragen(k, "Kohle Lkw")
        return [strasse, zug(KOHLE, 3, zuege, queren=True, voll=False)]
    tabellen = [zug(ERZ, 3, 1), zug(ERZ_PEINE, 3, 1)]
    if versuch in ("netz", "getrennt"):
        return [*tabellen, zug(STAHL, 5, zuege, voll=voll),
                zug(STAHL_PEINE, 5, zuege, voll=voll, anschluss="Stahl" if versuch == "netz" else None)]
    if versuch == "zweigleisig":
        return [*tabellen, *doppelgleis.netz_planen(k, werke, STAHL, STAHL_PEINE, 5, zuege, voll)]
    tabellen.append(liefertest.kette_planen(k, werke, *STAHL))
    strasse_eintragen(k, "Stahl")
    return [*tabellen, zug(STAHL_PEINE, 5, zuege, queren=True)]


def main():
    region = sys.argv[1] if len(sys.argv) > 1 else "niedersachsen"
    versuch = sys.argv[2] if len(sys.argv) > 2 else "netz"
    pannen = sys.argv[3] if len(sys.argv) > 3 else "0"
    if versuch not in ("netz", "getrennt", "zweigleisig", "uebergang", "dauerbetrieb") or pannen not in ("0", "1", "2"):
        raise SystemExit(__doc__)
    zuege = int(sys.argv[4]) if len(sys.argv) > 4 else 2
    pendeln = sys.argv[5:] == ["pendeln"]
    karte.region_setzen(region)
    arbeit, ki = schiffstest.ordner_anlegen(f"netztest_{region}_{versuch}_{pannen}_{zuege}{'_pendeln' * pendeln}", f"{region}_industrie", "Liefertest")
    (arbeit / "lesen.cfg").write_text("[network]\nparticipate_survey = no\n")
    k = liefertest.karte_lesen(arbeit)
    werke = liefertest.werke_finden(k, KETTEN)
    print(f"{region}, {versuch}, Pannenstufe {pannen}, {zuege} Zuege je Linie{', pendeln' * pendeln}")
    tabellen = planen(k, werke, versuch, zuege, not pendeln)
    (ki / "daten.nut").write_text(f"JAHRE <- {liefertest.JAHRE};\nKETTEN <- [\n" + ",\n".join(tabellen) + "\n];\n", encoding="utf-8")
    (ki / "info.nut").write_text(liefertest.INFO)
    (ki / "main.nut").write_text(liefertest.HAUPT + zugtest.ZUG_KI + liefertest.BEOBACHTEN)
    schiffstest.spiel_starten(arbeit, 74 * 366 * (liefertest.JAHRE + 1), pannen=int(pannen),
                              viel_geld=pendeln or versuch == "dauerbetrieb")


if __name__ == "__main__":
    main()
