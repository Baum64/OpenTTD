#!/usr/bin/env python3
"""Prueft im echten Spiel, ob alle Industrien ueber mehrere Wirtschaftsjahre bestehen und alle Quellen foerdern.

Aufruf: industrietest.py [niedersachsen|deutschland|braunschweig] [Jahre]; Voreinstellung drei Jahre.

Arbeitet auf einer Kopie von ausgabe/<Region>_industrie.scn. Eine Test-KI baut nichts, sondern schreibt am Anfang
und am Ende auf, welche Industrien und Staedte es gibt, und zaehlt die Foerderung im letzten Jahr. Verglichen wird mit
der Liste, die industrie_bauen.py beim Bauen angelegt hat (cache/industrie_<Region>/industrie_ergebnis.json).
"""

import collections
import json
import re
import sys

import erzeuge_karte as karte
import schiffstest

INFO = schiffstest.INFO.replace("Schiffstest", "Industrietest").replace("SCHT", "INDU") \
    .replace("die Schiffbarkeit der Fluesse", "den Bestand der Industrie")
HAUPT = '''require("daten.nut");
class Industrietest extends AIController { function Start(); function Zeige(wann, summe); }

function Industrietest::Zeige(wann, summe)
{
	foreach (i, _ in AIIndustryList()) {
		local o = AIIndustry.GetLocation(i);
		AILog.Info("@ort " + wann + " werk " + i + " " + AIIndustry.GetIndustryType(i) + " " + AIMap.GetTileX(o) + " " + AIMap.GetTileY(o)
			+ " " + (i in summe ? summe[i] : 0));
	}
	foreach (t, _ in AITownList()) AILog.Info("@ort " + wann + " stadt " + t + " " + AITown.GetPopulation(t) + " 0 0 0");
	AILog.Info("@" + wann + ": " + AIIndustryList().Count() + " Industrien, " + AITownList().Count() + " Staedte");
}

function Industrietest::Start()
{
	this.Sleep(1);
	this.Zeige("anfang", {});
	local summe = {}, monat = AIDate.GetMonth(AIDate.GetCurrentDate()), gezaehlt = 0;
	while (gezaehlt < 12 * JAHRE) {
		this.Sleep(50);
		local jetzt = AIDate.GetMonth(AIDate.GetCurrentDate());
		if (jetzt == monat) continue;
		monat = jetzt;
		if (++gezaehlt <= 12 * (JAHRE - 1)) continue;
		foreach (i, _ in AIIndustryList()) foreach (f, _ in AICargoList()) {
			local menge = AIIndustry.GetLastMonthProduction(i, f);
			if (menge > 0) summe[i] <- (i in summe ? summe[i] : 0) + menge;
		}
	}
	this.Zeige("ende", summe);
	AILog.Info("@fertig");
	while (true) this.Sleep(1000);
}
'''


def main():
    region = sys.argv[1] if len(sys.argv) > 1 else "niedersachsen"
    jahre = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    karte.region_setzen(region)
    arbeit, ki = schiffstest.ordner_anlegen(f"industrietest_{region}", f"{region}_industrie", "Industrietest")
    (ki / "info.nut").write_text(INFO)
    (ki / "main.nut").write_text(HAUPT)
    (ki / "daten.nut").write_text(f"JAHRE <- {jahre};\n")
    schiffstest.spiel_starten(arbeit, 40_000 * (jahre + 1))

    stand = collections.defaultdict(dict)
    for wann, was, nummer, *werte in re.findall(r"@ort (\w+) (\w+) (\d+) (\d+) (\d+) (\d+) (\d+)",
                                                (arbeit / "log.txt").read_text(encoding="utf-8", errors="replace")):
        stand[wann, was][int(nummer)] = tuple(map(int, werte))
    if not stand["ende", "werk"]:
        raise SystemExit(f"Kein Ergebnis, siehe {arbeit / 'log.txt'}")
    from industrie_bauen import ROHSTOFFE
    geplant = [e for e in json.loads((karte.CACHE / f"industrie_{region}" / "industrie_ergebnis.json").read_text(encoding="utf-8"))
               if e["gebaut"]]
    ende = stand["ende", "werk"]
    fehler = []
    if len(stand["anfang", "werk"]) != len(geplant):
        fehler.append(f"{len(geplant)} Standorte gebaut, aber {len(stand['anfang', 'werk'])} im Szenario")
    if set(stand["anfang", "stadt"]) != set(stand["ende", "stadt"]):
        fehler.append("Staedte haben sich geaendert")
    menge = collections.defaultdict(list)
    for e in geplant:
        jetzt = ende.get(e["nummer"])
        # Das Spiel meldet die Nordecke, ihr Feld kann leer sein; deshalb zwei Felder Spielraum.
        if not jetzt or jetzt[0] != e["typ"] or max(abs(jetzt[1] + 2 - e["gebaut"][0]), abs(jetzt[2] + 2 - e["gebaut"][1])) > 2:
            fehler.append(f"fehlt: {e['name']} ({e['art']})")
        elif e["art"] in ROHSTOFFE:
            menge[e["art"], "klein" if e.get("klein") else "gross"].append(jetzt[3])
            if not jetzt[3]:
                fehler.append(f"foerdert nichts: {e['name']} ({e['art']})")
    neu = set(ende) - {e["nummer"] for e in geplant}
    print(f"Nach {jahre} Wirtschaftsjahren: {len(ende)} Industrien, davon {len(neu)} vom Spiel selbst gegruendet; "
          f"Einwohner {sum(w[0] for w in stand['anfang', 'stadt'].values())} -> {sum(w[0] for w in stand['ende', 'stadt'].values())}")
    for (art, groesse), werte in sorted(menge.items()):
        werte.sort()
        print(f"  {art} {groesse}: {len(werte)} Quellen, Foerderung im letzten Jahr {werte[0]} bis {werte[-1]}, Mittel {sum(werte) // len(werte)}")
    for f in fehler:
        print("  FEHLER", f)
    if fehler:
        raise SystemExit("NICHT bestanden")
    print("bestanden")


if __name__ == "__main__":
    main()
