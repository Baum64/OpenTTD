#!/usr/bin/env python3
"""Misst, was eine Fluglinie Braunschweig-Hannover kostet und einbringt.

Aufruf: flugtest.py [niedersachsen|braunschweig]; braucht ausgabe/<Region>_industrie.scn.
Eine Test-KI baut an beiden Staedten einen kleinen Flughafen und laesst zwei Flugzeuge pendeln (ohne Pannen).
"""

import sys

import erzeuge_karte as karte
import schiffstest

JAHRE = 4
INFO = schiffstest.INFO.replace("Schiffstest", "Flugtest").replace("SCHT", "FLUG") \
    .replace("die Schiffbarkeit der Fluesse", "eine Fluglinie")
HAUPT = '''class Flugtest extends AIController { function Start(); function Bauen(name); }

function Flugtest::Bauen(name)
{
	local stadt = null;
	foreach (t, _ in AITownList()) if (AITown.GetName(t) == name) stadt = AITown.GetLocation(t);
	local x = AIMap.GetTileX(stadt), y = AIMap.GetTileY(stadt), konto = AIAccounting();
	/* Von innen nach aussen: der erste Platz, der gebaut werden kann, liegt am naechsten an der Stadtmitte. */
	for (local r = 3; r < 40; r++) for (local a = -r; a <= r; a++) foreach (p in [[a, -r], [a, r], [-r, a], [r, a]]) {
		local feld = AIMap.GetTileIndex(x + p[0], y + p[1]);
		if (AITile.GetCargoAcceptance(feld, 0, 4, 3, 4) >= 8 && AIAirport.BuildAirport(feld, AIAirport.AT_SMALL, AIStation.STATION_NEW)) {
			AILog.Info("@Flughafen " + name + ": " + konto.GetCosts());
			return feld;
		}
	}
	AILog.Info("@FEHLER kein Platz fuer den Flughafen " + name);
	return null;
}

function Flugtest::Start()
{
	this.Sleep(5);
	AICompany.SetLoanAmount(AICompany.GetMaxLoanAmount());
	local a = this.Bauen("Braunschweig"), b = this.Bauen("Hannover");
	if (a == null || b == null) { AILog.Info("@fertig"); return; }
	local typen = AIEngineList(AIVehicle.VT_AIR);
	typen.Valuate(AIEngine.GetMaxSpeed);
	typen.Sort(AIList.SORT_BY_VALUE, false);
	local typ = typen.Begin();
	AILog.Info("@" + AIEngine.GetName(typ) + ": Preis " + AIEngine.GetPrice(typ) + ", Betrieb im Jahr " + AIEngine.GetRunningCost(typ));
	local flotte = [];
	foreach (start in [a, b]) {
		local v = AIVehicle.BuildVehicle(AIAirport.GetHangarOfAirport(start), typ);
		AIOrder.AppendOrder(v, a, AIOrder.OF_NONE);
		AIOrder.AppendOrder(v, b, AIOrder.OF_NONE);
		AIVehicle.StartStopVehicle(v);
		flotte.append(v);
	}
	local tag = AIDate.GetCurrentDate(), jahr = AIDate.GetYear(tag);
	for (local n = 0; n <= JAHRE; ) {
		this.Sleep(50);
		if (AIDate.GetYear(AIDate.GetCurrentDate()) == jahr) continue;
		jahr = AIDate.GetYear(AIDate.GetCurrentDate());
		n++;
		local gewinn = 0;
		foreach (v in flotte) if (AIVehicle.IsValidVehicle(v)) gewinn += AIVehicle.GetProfitLastYear(v);
		AILog.Info("@Jahr " + n + ": Gewinn je Flugzeug " + gewinn / flotte.len());
	}
	AILog.Info("@fertig");
	while (true) this.Sleep(1000);
}
'''


def main():
    region = sys.argv[1] if len(sys.argv) > 1 else "braunschweig"
    karte.region_setzen(region)
    arbeit, ki = schiffstest.ordner_anlegen(f"flugtest_{region}", f"{region}_industrie", "Flugtest")
    (ki / "info.nut").write_text(INFO)
    (ki / "main.nut").write_text(f"JAHRE <- {JAHRE};\n{HAUPT}")
    print(region)
    schiffstest.spiel_starten(arbeit, 74 * 366 * (JAHRE + 2))
    if "FEHLER" in (arbeit / "log.txt").read_text(encoding="utf-8", errors="replace"):
        raise SystemExit("NICHT bestanden")


if __name__ == "__main__":
    main()
