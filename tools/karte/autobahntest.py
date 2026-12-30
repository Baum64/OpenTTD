#!/usr/bin/env python3
"""Prueft die Autobahn im echten Spiel: Bau, Umbau, Bruecke, Tunnel, Tempo und Wegwahl der Fahrzeuge.

Aufruf: autobahntest.py; arbeitet auf einer Kopie von ausgabe/braunschweig_industrie.scn (Paket "Autobahn" aktiv).

Zwei Haltestellen verbindet eine gerade Landstrasse. Daneben liegt eine Autobahn, mal als kurzer, mal als langer Umweg.
Der Bus soll die Autobahn nur nehmen, wenn er damit schneller ist. Den Gewinn mit echten Lieferketten zeigt
liefertest.py braunschweig --autobahn. Das Spiel vergleicht dabei seine Zwischenspeicher mit neu berechneten Werten
(CheckCaches), denn Abweichungen brechen Mehrspieler-Partien ab.
"""

import re

import erzeuge_karte as karte
import schiffstest

INFO = schiffstest.INFO.replace("Schiffstest", "Autobahntest").replace("SCHT", "AUTT") \
    .replace("die Schiffbarkeit der Fluesse", "die Autobahn")
HAUPT = '''
class Autobahntest extends AIController {
	bahn = null; strasse = null;
	function Start();
	function Feld(x, y) { return AIMap.GetTileIndex(x, y); }
	function Melde(gut, text) { AILog.Info("@" + (gut ? "gut    " : "FEHLER ") + text); }
	function Flaeche(b, h, nach);
	function Weg(a, b, typ) { AIRoad.SetCurrentRoadType(typ); return AIRoad.BuildRoad(a, b); }
	function Wegwahl(umweg, erwartet, ab);
	function Tunnel();
	function Ueberbauen();
}

/* Sucht ein ebenes, bebaubares Rechteck ab Zeile nach. */
function Autobahntest::Flaeche(b, h, nach)
{
	for (local y = nach; y < AIMap.GetMapSizeY() - h - 5; y += 3) {
		for (local x = 5; x < AIMap.GetMapSizeX() - b - 5; x += 3) {
			local hoehe = AITile.GetMaxHeight(this.Feld(x, y)), gut = hoehe > 0;
			for (local i = 0; i < b && gut; i++) {
				for (local j = 0; j < h && gut; j++) {
					local t = this.Feld(x + i, y + j);
					gut = AITile.IsBuildable(t) && AITile.GetSlope(t) == AITile.SLOPE_FLAT && AITile.GetMaxHeight(t) == hoehe;
				}
			}
			if (gut) return [x, y];
		}
	}
	return null;
}

function Autobahntest::Wegwahl(umweg, erwartet, ab)
{
	local lang = 30, s = this.Flaeche(lang, umweg + 3, ab);
	if (s == null) { this.Melde(false, "keine ebene Flaeche fuer Umweg " + umweg); return; }
	local x = s[0], y = s[1], e = x + lang - 1, u = y + 1 + umweg;
	AILog.Info("@ort weg" + umweg + " " + x + " " + y);
	local ok = this.Weg(this.Feld(x, y + 1), this.Feld(e, y + 1), this.strasse)
		&& this.Weg(this.Feld(x + 3, y + 1), this.Feld(x + 3, u), this.bahn)
		&& this.Weg(this.Feld(e - 3, y + 1), this.Feld(e - 3, u), this.bahn)
		&& this.Weg(this.Feld(x + 3, u), this.Feld(x + 12, u), this.bahn)
		&& this.Weg(this.Feld(x + 16, u), this.Feld(e - 3, u), this.bahn);
	AIRoad.SetCurrentRoadType(this.bahn);
	local arten = AIBridgeList_Length(5);
	arten.Valuate(AIBridge.GetMaxSpeed);
	arten.Sort(AIList.SORT_BY_VALUE, false);
	ok = ok && AIBridge.BuildBridge(AIVehicle.VT_ROAD, arten.Begin(), this.Feld(x + 12, u), this.Feld(x + 16, u));
	this.Melde(ok && AIRoad.HasRoadType(this.Feld(x + 12, u), this.bahn), "Autobahn mit Bruecke gebaut" + (ok ? "" : ": " + AIError.GetLastErrorString()));
	// Haltestelle und Depot an der Strasse, ein zweites Depot direkt an der Autobahn
	AIRoad.SetCurrentRoadType(this.strasse);
	local bus = AIRoad.ROADVEHTYPE_BUS, neu = AIStation.STATION_NEW;
	local a = this.Feld(x + 1, y + 1), b = this.Feld(e - 1, y + 1);
	ok = AIRoad.BuildDriveThroughRoadStation(a, this.Feld(x + 2, y + 1), bus, neu)
		&& AIRoad.BuildDriveThroughRoadStation(b, this.Feld(e - 2, y + 1), bus, neu);
	AIRoad.SetCurrentRoadType(this.bahn);
	local depot = this.Feld(x + 8, u + 1);
	ok = ok && AIRoad.BuildRoadDepot(depot, this.Feld(x + 8, u)) && AIRoad.BuildRoad(depot, this.Feld(x + 8, u));
	local typen = AIEngineList(AIVehicle.VT_ROAD);
	foreach (c, _ in AICargoList()) if (AICargo.HasCargoClass(c, AICargo.CC_PASSENGERS)) { typen.Valuate(AIEngine.GetCargoType); typen.KeepValue(c); break; }
	typen.Valuate(AIEngine.GetRoadType);
	typen.KeepValue(this.strasse);
	typen.Valuate(AIEngine.IsBuildable);
	typen.KeepValue(1);
	local typ = typen.Begin(), v = AIVehicle.BuildVehicle(depot, typ);
	ok = ok && AIVehicle.IsValidVehicle(v);
	this.Melde(ok, "Haltestellen an der Strasse, Bus aus einem Depot an der Autobahn" + (ok ? "" : ": " + AIError.GetLastErrorString()));
	if (!ok) return;
	AIOrder.AppendOrder(v, a, AIOrder.OF_NON_STOP_INTERMEDIATE);
	AIOrder.AppendOrder(v, b, AIOrder.OF_NON_STOP_INTERMEDIATE);
	AIVehicle.StartStopVehicle(v);
	// Nach der ersten Ankunft zaehlen, wo der Bus faehrt
	local oben = 0, unten = 0, spitze = 0, spitze_strasse = 0, m = 0;
	for (local i = 0; i < 700; i++) {
		this.Sleep(5);
		local t = AIVehicle.GetLocation(v), tempo = AIVehicle.GetCurrentSpeed(v);
		if (i < 200) continue;
		local mitte = AIMap.GetTileX(t) > x + 6 && AIMap.GetTileX(t) < e - 6;
		if (mitte && AIMap.GetTileY(t) == u) { oben++; if (tempo > spitze) spitze = tempo; }
		if (mitte && AIMap.GetTileY(t) == y + 1) { unten++; if (tempo > spitze_strasse) spitze_strasse = tempo; }
	}
	local soll = AIEngine.GetMaxSpeed(typ);
	this.Melde(erwartet ? oben > 0 && unten == 0 : oben == 0 && unten > 0, "Umweg " + (2 * umweg) + " Felder auf " + (lang - 6) + ": Bus "
		+ (oben > 0 ? "nimmt die Autobahn" : "bleibt auf der Strasse") + " (gezaehlt " + oben + " zu " + unten + ")");
	local ist = erwartet ? spitze : spitze_strasse, grenze = erwartet ? soll * 3 / 2 : soll;
	this.Melde(ist <= grenze && ist > grenze * 9 / 10, "Hoechsttempo " + ist + " km/h, der Bus schafft laut Datenblatt " + soll);
}

function Autobahntest::Tunnel()
{
	AIRoad.SetCurrentRoadType(this.bahn);
	for (local y = 5; y < AIMap.GetMapSizeY() - 5; y++) {
		for (local x = 5; x < AIMap.GetMapSizeX() - 5; x++) {
			local t = this.Feld(x, y);
			if (!AITile.IsBuildable(t) || AITile.GetSlope(t) != AITile.SLOPE_SW && AITile.GetSlope(t) != AITile.SLOPE_SE) continue;
			local z = AITunnel.GetOtherTunnelEnd(t);
			if (!AIMap.IsValidTile(z) || AIMap.DistanceManhattan(t, z) > 8 || AIMap.DistanceManhattan(t, z) < 3) continue;
			if (!AITunnel.BuildTunnel(AIVehicle.VT_ROAD, t)) continue;
			AILog.Info("@ort tunnel " + x + " " + y);
			this.Melde(AIRoad.HasRoadType(t, this.bahn) && AIRoad.HasRoadType(z, this.bahn), "Tunnel der Autobahn, " + (AIMap.DistanceManhattan(t, z) + 1) + " Felder");
			this.Melde(AIRoad.ConvertRoadType(t, t, this.strasse) && AIRoad.HasRoadType(z, this.strasse)
				&& AIRoad.ConvertRoadType(z, z, this.bahn) && AIRoad.HasRoadType(t, this.bahn), "Tunnel zur Strasse und zurueck umgebaut");
			return;
		}
	}
	this.Melde(false, "keine Stelle fuer einen Tunnel");
}

/* Zieht die Autobahn ueber eine Strasse mit Einmuendung, Haltestellen, Bahnuebergang, Bruecke und fahrendem Bus. */
function Autobahntest::Ueberbauen()
{
	local lang = 30, s = this.Flaeche(lang, 9, 5);
	if (s == null) { this.Melde(false, "keine ebene Flaeche zum Ueberbauen"); return; }
	local x = s[0], y = s[1] + 2, e = x + lang - 1, bus = AIRoad.ROADVEHTYPE_BUS, neu = AIStation.STATION_NEW;
	AILog.Info("@ort ueberbauen " + x + " " + y);
	AIRoad.SetCurrentRoadType(this.strasse);
	local arten = AIBridgeList_Length(5);
	local ok = this.Weg(this.Feld(x, y), this.Feld(x + 18, y), this.strasse) && this.Weg(this.Feld(x + 22, y), this.Feld(e, y), this.strasse)
		&& AIBridge.BuildBridge(AIVehicle.VT_ROAD, arten.Begin(), this.Feld(x + 18, y), this.Feld(x + 22, y))
		&& this.Weg(this.Feld(x + 6, y - 1), this.Feld(x + 6, y), this.strasse)
		&& AIRoad.BuildDriveThroughRoadStation(this.Feld(x + 10, y), this.Feld(x + 11, y), bus, neu)
		&& AIRoad.BuildDriveThroughRoadStation(this.Feld(x + 26, y), this.Feld(x + 27, y), bus, neu)
		&& AIRoad.BuildRoadDepot(this.Feld(x + 8, y - 1), this.Feld(x + 8, y)) && AIRoad.BuildRoad(this.Feld(x + 8, y - 1), this.Feld(x + 8, y));
	AIRail.SetCurrentRailType(AIRailTypeList().Begin());
	ok = ok && AIRail.BuildRailTrack(this.Feld(x + 14, y), AIRail.RAILTRACK_NW_SE);
	local typen = AIEngineList(AIVehicle.VT_ROAD);
	foreach (c, _ in AICargoList()) if (AICargo.HasCargoClass(c, AICargo.CC_PASSENGERS)) { typen.Valuate(AIEngine.GetCargoType); typen.KeepValue(c); break; }
	typen.Valuate(AIEngine.GetRoadType);
	typen.KeepValue(this.strasse);
	typen.Valuate(AIEngine.IsBuildable);
	typen.KeepValue(1);
	local v = AIVehicle.BuildVehicle(this.Feld(x + 8, y - 1), typen.Begin());
	ok = ok && AIVehicle.IsValidVehicle(v) && AIOrder.AppendOrder(v, this.Feld(x + 10, y), AIOrder.OF_NONE)
		&& AIOrder.AppendOrder(v, this.Feld(x + 26, y), AIOrder.OF_NONE) && AIVehicle.StartStopVehicle(v);
	this.Melde(ok, "Strasse zum Ueberbauen fertig" + (ok ? "" : ": " + AIError.GetLastErrorString()));
	if (!ok) return;
	for (local i = 0; i < 400 && AIMap.GetTileX(AIVehicle.GetLocation(v)) != x + 16; i++) this.Sleep(1);
	this.Melde(AIMap.GetTileY(AIVehicle.GetLocation(v)) == y, "Bus ist unterwegs, Feld " + (AIMap.GetTileX(AIVehicle.GetLocation(v)) - x));
	local vorab = 0;
	{
		local probe = AITestMode(), kosten = AIAccounting();
		this.Weg(this.Feld(x, y), this.Feld(e, y), this.bahn);
		vorab = kosten.GetCosts();
	}
	local kosten = AIAccounting();
	ok = this.Weg(this.Feld(x, y), this.Feld(e, y), this.bahn);
	local preis = kosten.GetCosts(), fehlt = "";
	for (local i = 0; i < lang; i++) if ((i <= 18 || i >= 22) && !AIRoad.HasRoadType(this.Feld(x + i, y), this.bahn)) fehlt += " " + i;
	this.Melde(ok && fehlt == "", "Autobahn in einem Zug ueber die Strasse gebaut" + (ok ? "" : ": " + AIError.GetLastErrorString()) + (fehlt == "" ? "" : ", keine Autobahn auf Feld" + fehlt));
	this.Melde(preis > 0 && preis == vorab, "Preis " + preis + ", Kostenvoranschlag " + vorab);
	this.Melde(!AIRoad.HasRoadType(this.Feld(x + 6, y - 1), this.bahn), "Seitenstrasse bleibt Strasse");
	this.Melde(AIRail.IsLevelCrossingTile(this.Feld(x + 14, y)), "Bahnuebergang ist noch da");
	kosten.ResetCosts();
	this.Weg(this.Feld(x, y), this.Feld(e, y), this.bahn);
	this.Weg(this.Feld(x, y), this.Feld(x + 9, y), this.strasse);
	this.Melde(kosten.GetCosts() == 0 && AIRoad.HasRoadType(this.Feld(x + 3, y), this.bahn), "Noch einmal bauen kostet nichts, eine Strasse darueber laesst die Autobahn stehen");
	ok = this.Weg(this.Feld(x, y + 4), this.Feld(x + 8, y + 4), this.strasse) && this.Weg(this.Feld(x + 4, y + 2), this.Feld(x + 4, y + 6), this.bahn);
	this.Melde(ok && AIRoad.HasRoadType(this.Feld(x + 4, y + 4), this.bahn) && !AIRoad.HasRoadType(this.Feld(x + 5, y + 4), this.bahn), "Autobahn quer ueber eine Strasse ohne Luecke");
	local spitze = 0;
	for (local i = 0; i < 300; i++) { this.Sleep(3); local tempo = AIVehicle.GetCurrentSpeed(v); if (tempo > spitze) spitze = tempo; }
	this.Melde(spitze > AIEngine.GetMaxSpeed(typen.Begin()), "Bus faehrt nach dem Umbau weiter, Spitze " + spitze + " km/h");
}

function Autobahntest::Start()
{
	this.Sleep(5);
	AICompany.SetLoanAmount(AICompany.GetMaxLoanAmount());
	this.strasse = AIRoad.ROADTYPE_ROAD;
	foreach (t, _ in AIRoadTypeList(AIRoad.ROADTRAMTYPES_ROAD)) {
		local name = AIRoad.GetName(t);
		if (name == "Motorway" || name == "Autobahn") this.bahn = t;
	}
	if (this.bahn == null) { this.Melde(false, "keine Autobahn im Spiel"); AILog.Info("@fertig"); return; }
	local preis = AIRoad.GetBuildCost(this.bahn, AIRoad.BT_ROAD), alt = AIRoad.GetBuildCost(this.strasse, AIRoad.BT_ROAD);
	this.Melde(preis >= alt * 29 / 10 && preis <= alt * 31 / 10, "Baupreis je Stueck " + preis + ", Strasse " + alt);
	this.Tunnel();
	this.Ueberbauen();
	this.Wegwahl(3, true, 5);
	this.Wegwahl(12, false, 5);
	AILog.Info("@fertig");
	while (true) this.Sleep(1000);
}
'''


def main():
    karte.region_setzen("braunschweig")
    arbeit, ki = schiffstest.ordner_anlegen("autobahntest", "braunschweig_industrie", "Autobahntest")
    (ki / "info.nut").write_text(INFO)
    (ki / "main.nut").write_text(HAUPT)
    schiffstest.spiel_starten(arbeit, 60_000, viel_geld=True, meldungen="script=4,desync=2")
    log = (arbeit / "log.txt").read_text(encoding="utf-8")
    abweichungen = re.findall(r".*cache mismatch.*", log)
    print(f"  Zwischenspeicher: {len(abweichungen)} Abweichungen", *abweichungen[:5], sep="\n    ")
    if "FEHLER" in log or abweichungen or "@fertig" not in log:
        raise SystemExit("nicht bestanden, siehe " + str(arbeit / "log.txt"))
    print("bestanden")


if __name__ == "__main__":
    main()
