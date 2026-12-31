#!/usr/bin/env python3
"""Prueft im echten Spiel den Seehandel der Karte nordsee: Tanker fahren von jeder Bohrinsel zur naechsten Raffinerie.

Eine Test-KI baut an jeder erreichbaren Raffinerie Hafen und Werft und kauft je Bohrinsel ein Schiff. Bestanden, wenn jede
Bohrinsel in vier Wirtschaftsjahren so viel abliefert, dass ihr Schiff insgesamt Gewinn macht (ohne Kaufpreis).
"""

import re
import sys

import erzeuge_karte as karte
import schiffstest

INFO = schiffstest.INFO.replace("Schiffstest", "Bohrinseltest").replace("SCHT", "BOHR")
HAUPT = '''class Bohrinseltest extends AIController { oel = null; function Start(); function Hafen(werk, ziel); function Melde(t) { AILog.Info("@" + t); } }

function Bohrinseltest::Hafen(werk, ziel)
{
	local m = AIIndustry.GetLocation(werk), x = AIMap.GetTileX(m), y = AIMap.GetTileY(m), felder = AITileList();
	felder.AddRectangle(AIMap.GetTileIndex(max(x - 8, 2), max(y - 8, 2)), AIMap.GetTileIndex(x + 11, y + 11));
	felder.Valuate(AITile.IsCoastTile);
	felder.KeepValue(1);
	felder.Valuate(AITile.GetCargoAcceptance, this.oel, 1, 1, AIStation.GetCoverageRadius(AIStation.STATION_DOCK));
	felder.KeepAboveValue(7);
	foreach (f, _ in felder) if (AIMarine.BuildDock(f, AIStation.STATION_NEW)) return f;
	return null;
}

function Bohrinseltest::Start()
{
	this.Sleep(4000);  // der Anleger entsteht erst, wenn die Bohrinsel fertig gebaut ist
	AICompany.SetLoanAmount(AICompany.GetMaxLoanAmount());
	foreach (c, _ in AICargoList()) if (AICargo.GetCargoLabel(c) == "OIL_") this.oel = c;
	local inseln = AIIndustryList(), ziele = AIIndustryList_CargoAccepting(this.oel), haefen = {}, schiffe = {};
	inseln.Valuate(AIIndustry.HasDock);
	inseln.KeepValue(1);
	foreach (z, _ in ziele) {
		local h = this.Hafen(z, null);
		if (h != null) haefen[z] <- h;
		this.Melde("hafen " + AIIndustry.GetName(z) + (h != null ? " ok" : " FEHLT"));
	}
	local typen = AIEngineList(AIVehicle.VT_WATER);
	typen.Valuate(AIEngine.CanRefitCargo, this.oel);
	typen.KeepValue(1);
	typen.Valuate(AIEngine.IsBuildable);
	typen.KeepValue(1);
	typen.Valuate(AIEngine.GetCapacity);
	typen.Sort(AIList.SORT_BY_VALUE, false);
	foreach (i, _ in inseln) {
		local dock = AIIndustry.GetDockLocation(i), best = null, x = AIMap.GetTileX(dock), y = AIMap.GetTileY(dock);
		local ostsee = y > 800;  // Nord- und Ostsee sind nicht verbunden
		foreach (z, h in haefen) if ((AIMap.GetTileY(h) > 780) == ostsee && (best == null || AIMap.DistanceManhattan(h, dock) < AIMap.DistanceManhattan(best, dock))) best = h;
		if (best == null) { this.Melde("insel " + i + " ohne Ziel"); continue; }
		local depot = null, felder = AITileList();
		felder.AddRectangle(AIMap.GetTileIndex(x - 12, y - 12), AIMap.GetTileIndex(x + 12, y + 12));
		felder.Valuate(AIMap.DistanceManhattan, dock);
		felder.KeepAboveValue(5);
		felder.Sort(AIList.SORT_BY_VALUE, true);
		foreach (f, _ in felder) if (AIMarine.BuildWaterDepot(f, f + AIMap.GetTileIndex(1, 0))) { depot = f; break; }
		if (depot == null) { this.Melde("insel " + i + " Anleger " + x + "/" + y + " ohne Werft: " + AIError.GetLastErrorString()); continue; }
		local v = AIVehicle.BuildVehicleWithRefit(depot, typen.Begin(), this.oel);
		if (!AIVehicle.IsValidVehicle(v)) { this.Melde("insel " + i + " ohne Schiff: " + AIError.GetLastErrorString()); continue; }
		AIOrder.AppendOrder(v, dock, AIOrder.OF_FULL_LOAD);
		AIOrder.AppendOrder(v, best, AIOrder.OF_UNLOAD | AIOrder.OF_NO_LOAD);
		AIVehicle.StartStopVehicle(v);
		schiffe[i] <- v;
		this.Melde("insel " + i + " bei " + x + "/" + y + " -> " + AIMap.GetTileX(best) + "/" + AIMap.GetTileY(best) + ", " + AIMap.DistanceManhattan(best, dock)
			+ " Felder, " + AIEngine.GetName(typen.Begin()) + " " + AIVehicle.GetCapacity(v, this.oel) + " Einheiten");
	}
	local jahr = AIDate.GetYear(AIDate.GetCurrentDate()), n = 0;
	while (n < 4) {
		this.Sleep(74);
		if (AIDate.GetYear(AIDate.GetCurrentDate()) == jahr) continue;
		jahr = AIDate.GetYear(AIDate.GetCurrentDate()); n++;
		foreach (i, v in schiffe) this.Melde("jahr " + n + " insel " + i + " Gewinn " + AIVehicle.GetProfitLastYear(v));
	}
	this.Melde("fertig");
	while (true) this.Sleep(1000);
}
'''


def main():
    karte.region_setzen("nordsee")
    arbeit, ki = schiffstest.ordner_anlegen("bohrinseltest", "nordsee_industrie", "Bohrinseltest")
    (ki / "info.nut").write_text(INFO)
    (ki / "main.nut").write_text(HAUPT)
    schiffstest.spiel_starten(arbeit, 74 * 366 * 6, viel_geld=True)
    log = (arbeit / "log.txt").read_text(encoding="utf-8", errors="replace")
    gewinne = {}
    for insel, gewinn in re.findall(r"@jahr \d insel (\d+) Gewinn (-?\d+)", log):
        gewinne.setdefault(insel, []).append(int(gewinn))
    for insel, g in gewinne.items():
        print(f"  Insel {insel}: Gewinn im Mittel {sum(g) // len(g)} im Jahr")
    if len(gewinne) != 5 or any(sum(g) <= 0 for g in gewinne.values()):
        raise SystemExit("NICHT bestanden")
    print("bestanden")


if __name__ == "__main__":
    sys.exit(main())
