#!/usr/bin/env python3
"""Misst im echten Spiel, was Schiffe kosten und einbringen (Karte nordsee, Kohle von den zwei Importhaefen zu Kraftwerken am Wasser).

Aufruf: schiffsgewinntest.py [--szenario Datei.scn] [--startwert N] [--abstand Felder]
Je Importhafen fahren ein kleines (110 t) und ein mittleres Schiff (360 t), jedes wartet auf volle Ladung. Gewinn im Mittel der Jahre
2 bis 5. "verdient nach": Kaufpreis und die Haelfte von zwei Haefen und einer Werft, geteilt durch den Gewinn.
Bestanden, wenn alle vier Schiffe fahren und Gewinn machen. --startwert aendert den Zufall, sonst laeuft jeder Lauf gleich ab.
--abstand: Mindestentfernung zum Kraftwerk (Voreinstellung 80), genommen wird das naechste.
"""

import argparse
import pathlib
import re
import shutil

import erzeuge_karte as karte
import schiffstest

JAHRE = 5
INFO = schiffstest.INFO.replace("Schiffstest", "Gewinntest").replace("SCHT", "SGEW")
HAUPT = '''class Gewinntest extends AIController { kohle = null; function Start(); function Hafen(werk, quelle); function Schiff(kap); function Melde(t) { AILog.Info("@" + t); } }

function Gewinntest::Hafen(werk, quelle)
{
	local m = AIIndustry.GetLocation(werk), x = AIMap.GetTileX(m), y = AIMap.GetTileY(m), felder = AITileList();
	local radius = AIStation.GetCoverageRadius(AIStation.STATION_DOCK);
	felder.AddRectangle(AIMap.GetTileIndex(max(x - 8, 2), max(y - 8, 2)), AIMap.GetTileIndex(x + 11, y + 11));
	felder.Valuate(AITile.IsCoastTile);
	felder.KeepValue(1);
	if (quelle) {
		felder.Valuate(AITile.GetCargoProduction, this.kohle, 1, 1, radius);
		felder.KeepAboveValue(0);
	} else {
		felder.Valuate(AITile.GetCargoAcceptance, this.kohle, 1, 1, radius);
		felder.KeepAboveValue(7);
	}
	foreach (f, _ in felder) if (AIMarine.BuildDock(f, AIStation.STATION_NEW)) return f;
	return null;
}

function Gewinntest::Schiff(kap)
{
	foreach (e, _ in AIEngineList(AIVehicle.VT_WATER)) if (AIEngine.IsBuildable(e) && AIEngine.CanRefitCargo(e, this.kohle) && AIEngine.GetCapacity(e) == kap) return e;
}

function Gewinntest::Start()
{
	this.Sleep(5);
	AICompany.SetLoanAmount(AICompany.GetMaxLoanAmount());
	foreach (c, _ in AICargoList()) if (AICargo.GetCargoLabel(c) == "COAL") this.kohle = c;
	this.Melde("preis Hafen " + AIMarine.GetBuildCost(AIMarine.BT_DOCK));
	this.Melde("preis Werft " + AIMarine.GetBuildCost(AIMarine.BT_DEPOT));
	this.Melde("preis Boje " + AIMarine.GetBuildCost(AIMarine.BT_BUOY));
	local ziele = {}, schiffe = [];
	foreach (z, _ in AIIndustryList_CargoAccepting(this.kohle)) {
		local h = this.Hafen(z, false);
		if (h != null) ziele[z] <- h;
	}
	foreach (q, _ in AIIndustryList_CargoProducing(this.kohle)) {
		local von = this.Hafen(q, true), nach = null, x, y;
		if (von == null) { this.Melde("kein Hafen bei " + AIIndustry.GetName(q)); continue; }
		x = AIMap.GetTileX(von); y = AIMap.GetTileY(von);
		// Nicht gleich nebenan; Nord- und Ostsee sind nicht verbunden.
		foreach (z, h in ziele) if (AIMap.GetTileY(h) < 780 && AIMap.DistanceManhattan(h, von) >= ABSTAND
			&& (nach == null || AIMap.DistanceManhattan(h, von) < AIMap.DistanceManhattan(nach, von))) nach = h;
		if (nach == null) { this.Melde("kein Ziel fuer " + AIIndustry.GetName(q)); continue; }
		local depot = null, felder = AITileList();
		felder.AddRectangle(AIMap.GetTileIndex(max(x - 14, 2), max(y - 14, 2)), AIMap.GetTileIndex(x + 14, y + 14));
		felder.Valuate(AIMap.DistanceManhattan, von);
		felder.KeepAboveValue(5);
		felder.Sort(AIList.SORT_BY_VALUE, true);
		foreach (f, _ in felder) if (AIMarine.BuildWaterDepot(f, f + AIMap.GetTileIndex(1, 0))) { depot = f; break; }
		if (depot == null) { this.Melde("keine Werft bei " + AIIndustry.GetName(q)); continue; }
		foreach (kap in [110, 360]) {
			local typ = this.Schiff(kap);
			local v = AIVehicle.BuildVehicleWithRefit(depot, typ, this.kohle);
			if (!AIVehicle.IsValidVehicle(v)) { this.Melde("kein Schiff: " + AIError.GetLastErrorString()); continue; }
			AIOrder.AppendOrder(v, von, AIOrder.OF_FULL_LOAD);
			AIOrder.AppendOrder(v, nach, AIOrder.OF_UNLOAD | AIOrder.OF_NO_LOAD);
			AIVehicle.StartStopVehicle(v);
			schiffe.append(v);
			this.Melde("schiff " + v + " kap " + AIVehicle.GetCapacity(v, this.kohle) + " preis " + AIEngine.GetPrice(typ) + " betrieb " + AIEngine.GetRunningCost(typ)
				+ " felder " + AIMap.DistanceManhattan(von, nach) + " von " + AIIndustry.GetName(q));
		}
	}
	local jahr = AIDate.GetYear(AIDate.GetCurrentDate()), n = 0;
	while (n < JAHRE) {
		this.Sleep(74);
		if (AIDate.GetYear(AIDate.GetCurrentDate()) == jahr) continue;
		jahr = AIDate.GetYear(AIDate.GetCurrentDate()); n++;
		foreach (v in schiffe) this.Melde("jahr " + n + " schiff " + v + " gewinn " + AIVehicle.GetProfitLastYear(v));
	}
	this.Melde("fertig");
	while (true) this.Sleep(1000);
}
'''


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--szenario", type=pathlib.Path)
    p.add_argument("--startwert", type=int)
    p.add_argument("--abstand", type=int, default=80)
    a = p.parse_args()
    karte.region_setzen("nordsee")
    name = "_".join(["schiffsgewinntest", *([a.szenario.parent.name] if a.szenario else []), *([str(a.startwert)] if a.startwert else []), str(a.abstand)])
    arbeit, ki = schiffstest.ordner_anlegen(name, "nordsee_industrie", "Gewinntest")
    if a.szenario:
        shutil.copy(a.szenario, arbeit / "karte.scn")
    (ki / "info.nut").write_text(INFO)
    (ki / "main.nut").write_text(HAUPT.replace("JAHRE", str(JAHRE)).replace("ABSTAND", str(a.abstand)))
    werte = [f"_random.state[0] = {a.startwert}"] if a.startwert else []
    schiffstest.spiel_starten(arbeit, 74 * 366 * (JAHRE + 2), viel_geld=True, werte=werte)
    log = (arbeit / "log.txt").read_text(encoding="utf-8", errors="replace")
    preis = {n: int(w) for n, w in re.findall(r"@preis (\w+) (-?\d+)", log)}
    bauten = (2 * preis["Hafen"] + preis["Werft"]) / 2
    schlecht = 0
    schiffe = re.findall(r"@schiff (\d+) kap (\d+) preis (\d+) betrieb (\d+) felder (\d+) von (.*)", log)
    for nr, kap, kauf, betrieb, felder, von in schiffe:
        g = [int(x) for x in re.findall(rf"@jahr [2-9] schiff {nr} gewinn (-?\d+)", log)]
        mittel = sum(g) / len(g)
        schlecht += mittel <= 0
        dauer = f"verdient nach {(int(kauf) + bauten) / mittel:.1f} Jahren" if mittel > 0 else "kein Gewinn"
        print(f"  {kap} t, {felder} Felder ab {von.strip()}: Kauf {kauf}, Betrieb {betrieb}, Gewinn {mittel:.0f} im Jahr, {dauer}")
    if schlecht or len(schiffe) != 4:
        raise SystemExit("NICHT bestanden")
    print("bestanden")


if __name__ == "__main__":
    main()
