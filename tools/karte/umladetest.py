#!/usr/bin/env python3
"""Prueft im echten Spiel Kapazitaet und Schwund beim Umladen, mit Erz und mit Fahrgaesten.

Aufruf: umladetest.py [Erz|Fahrgaeste] [--echt]

Fahrzeuge laden an der Quelle und laden an einer zweiten Haltestelle mit einem Feld um (Kapazitaet 300), die niemand
bedient und die selbst keine Fracht bekommt. Nach STOPP Tagen halten alle Fahrzeuge an, danach zeigt sich der Schwund ohne Zufluss.
Ab Werk verliert eine schlecht bewertete Station zusaetzlich Fracht. Deshalb steht die Bewertung fest auf 100 %,
mit --echt gilt die normale Bewertung; dann wird nur die Kapazitaet geprueft.
"""

import argparse
import re
import sys

import erzeuge_karte as karte
import liefertest
import schiffstest

KAPAZITAET = 300
STOPP, ENDE = 330, 560  # nach 637 Tagen ohne Abholung raeumt das Spiel die Station ganz
SCHWUND = {"Erz": 0.01, "Fahrgaeste": 0.5}  # je Monat
HAEUSER = 3  # Feldart

BEOBACHTEN = '''
function Liefertest::Beobachten(ketten)
{
	if (ketten.len() == 0) { this.Melde("fertig"); return; }
	local k = ketten[0], ziel = AIStation.GetStationID(AIOrder.GetOrderDestination(k.fahrzeuge[0], 1));
	local start = AIDate.GetCurrentDate(), alt = 0, halt = false;
	while (alt < ENDE) {
		this.Sleep(10);
		local tag = AIDate.GetCurrentDate() - start;
		if (tag == alt) continue;
		alt = tag;
		this.Melde("ort " + tag + " " + AIStation.GetCargoWaiting(k.station, k.fracht) + " " + AIStation.GetCargoWaiting(ziel, k.fracht));
		if (tag % 10 == 0 && k.fahrzeuge.len() < 8) {
			local v = AIVehicle.CloneVehicle(k.depot, k.fahrzeuge[0], true);
			if (AIVehicle.IsValidVehicle(v)) { AIVehicle.StartStopVehicle(v); k.fahrzeuge.append(v); }
		}
		if (tag >= STOPP && !halt) { halt = true; foreach (v in k.fahrzeuge) AIVehicle.StartStopVehicle(v); }
	}
	this.Melde("fertig");
	while (true) this.Sleep(1000);
}
'''


def stadt_und_land(k):
    """Bauplatz zwischen vielen Haeusern und einer ohne Haeuser, 15 bis 30 Felder entfernt."""
    def haeuser(x, y, r):
        return sum(k.art(a, b) == HAEUSER for a in range(x - r, x + r + 1) for b in range(y - r, y + r + 1))

    plaetze = sorted(((haeuser(x, y, 3), x, y) for x in range(40, k.breite - 40, 3) for y in range(40, k.hoehe - 40, 3)), reverse=True)
    for _, x, y in plaetze[:300]:
        stadt = (0, x, y, 1, 1)
        if not any(k.halteplaetze(stadt)):
            continue
        for dx, dy in ((20, 0), (0, 20), (-20, 0), (0, -20), (25, 10), (-25, -10)):
            land = (0, x + dx, y + dy, 1, 1)
            if not k.innen(x + dx, y + dy, 12) or haeuser(x + dx, y + dy, 7) or not any(k.halteplaetze(land)):
                continue
            try:
                liefertest.weg_suchen(k, stadt, land)
            except SystemExit:
                continue
            return stadt, land
    raise SystemExit("Kein Platz am Stadtrand")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("art", nargs="?", default="Erz", choices=SCHWUND)
    p.add_argument("--echt", action="store_true")
    a = p.parse_args()
    karte.region_setzen("braunschweig")
    arbeit, ki = schiffstest.ordner_anlegen(f"umladetest_{a.art}" + ("_echt" if a.echt else ""), "braunschweig_industrie", "Liefertest")
    (arbeit / "lesen.cfg").write_text("[network]\nparticipate_survey = no\n")
    k = liefertest.karte_lesen(arbeit)
    if a.art == "Erz":
        kette = liefertest.KETTEN[0]
        werke = liefertest.werke_finden(k, [kette])
    else:
        kette = ("Fahrgaeste", "PASS", "Stadt", "Land")
        werke = dict(zip(kette[2:], stadt_und_land(k)))
    tabelle = liefertest.kette_planen(k, werke, *kette)
    (ki / "daten.nut").write_text(f"STOPP <- {STOPP};\nENDE <- {ENDE};\nAUTOBAHN <- false;\nKETTEN <- [\n{tabelle}\n];\n", encoding="utf-8")
    (ki / "info.nut").write_text(liefertest.INFO)
    text = liefertest.HAUPT + BEOBACHTEN
    for alt, neu in (("AIOrder.OF_UNLOAD | AIOrder.OF_NO_LOAD", "AIOrder.OF_TRANSFER | AIOrder.OF_NO_LOAD"),
                     ("AITile.GetCargoAcceptance(halte[1], fracht, 1, 1, radius) < 8", "AITile.GetCargoProduction(halte[1], fracht, 1, 1, radius) > 0")):
        if text.count(alt) != 1:
            raise SystemExit(f"liefertest.py hat sich geaendert: {alt}")
        text = text.replace(alt, neu)
    (ki / "main.nut").write_text(text)
    schiffstest.spiel_starten(arbeit, 74 * (ENDE + 60), werte=() if a.echt else ("_cheats.station_rating.value = true",))

    log = (arbeit / "log.txt").read_text(encoding="utf-8")
    tage = {int(t): (int(q), int(z)) for t, q, z in re.findall(r"@ort (\d+) (\d+) (\d+)", log)}
    if ENDE - 1 not in tage:
        raise SystemExit("Lauf nicht vollstaendig")
    print("Tag: Quelle/Umladestation  " + ", ".join(f"{t}: {tage[t][0]}/{tage[t][1]}" for t in sorted(tage) if t % 20 == 0))
    quelle, ziel = (max(w[i] for w in tage.values()) for i in (0, 1))
    print(f"Hoechststand Quelle {quelle}, Umladestation {ziel}, dort {sum(w[1] > KAPAZITAET for w in tage.values())} Tage ueber {KAPAZITAET}")
    fehler = []
    if quelle > KAPAZITAET:
        fehler.append("Quelle ueber der Kapazitaet")
    if ziel == 0:
        fehler.append("nichts umgeladen")
    anfang = STOPP + 30  # bis dahin ist ein Ueberschuss weg
    if max(w[1] for t, w in tage.items() if t >= anfang) > KAPAZITAET:
        fehler.append("Ueberschuss bleibt liegen")
    if not a.echt:
        spanne = 180 if a.art == "Erz" else 60
        ist = tage[anfang + spanne][1] / max(tage[anfang][1], 1)
        soll = (1 - SCHWUND[a.art]) ** (spanne / 30)
        print(f"Schwund ohne Zufluss: nach {spanne} Tagen noch {ist:.1%}, erwartet {soll:.1%}")
        if abs(ist - soll) > 0.05:
            fehler.append("Schwund passt nicht")
    print("NICHT bestanden: " + "; ".join(fehler) if fehler else "bestanden")
    sys.exit(bool(fehler))


if __name__ == "__main__":
    main()
