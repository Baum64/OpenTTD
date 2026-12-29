#!/usr/bin/env python3
"""Prueft das Bauverbot in Naturschutzgebieten im echten Spiel.

Aufruf: schutztest.py [niedersachsen|deutschland]; braucht ausgabe/<Region>_industrie.scn mit Schutzgebieten (wald_bauen.py).

Eine Test-KI versucht jede Bauart an vielen Stellen im Schutzgebiet und zum Vergleich ausserhalb. Im Schutzgebiet muss
jeder Versuch scheitern, mindestens einer davon mit der passenden Meldung (beim Kraftwerk greift manchmal
zuerst der Mindestabstand zum Bergwerk). Ausserhalb muss mindestens einer gelingen. Gebaut wird nichts (Testmodus).
Tunnel unter einem Schutzgebiet und Baeume pflanzen muessen erlaubt sein.
"""

import random
import sys

import erzeuge_karte as karte
import liefertest
import schiffstest

STELLEN = 25
INFO = schiffstest.INFO.replace("Schiffstest", "Schutztest").replace("SCHT", "SCHU") \
    .replace("die Schiffbarkeit der Fluesse", "das Bauverbot")
HAUPT = '''require("daten.nut");
class Schutztest extends AIController { function Start(); function Pruefe(name, bauen, drin, draussen, erlaubt); }

function Schutztest::Pruefe(name, bauen, drin, draussen, erlaubt)
{
	local innen = 0, aussen = 0, verboten = 0, falsch = {}, grund = "";
	foreach (s in drin) {
		if (bauen(s)) innen++;
		else if (AIError.GetLastError() == AIError.ERR_SITE_UNSUITABLE) verboten++;
		else falsch[AIError.GetLastErrorString()] <- 1;
	}
	foreach (s in draussen) { if (bauen(s)) aussen++; else grund = AIError.GetLastErrorString(); }
	local gut = drin.len() > 0 && aussen > 0 && (erlaubt ? innen > 0 : innen == 0 && verboten > 0);
	AILog.Info("@" + (gut ? "gut    " : "FEHLER ") + name + ": im Schutzgebiet " + innen + " von " + drin.len() + ", ausserhalb "
		+ aussen + " von " + draussen.len() + (aussen ? "" : " " + grund));
	if (!erlaubt) foreach (f, _ in falsch) AILog.Info("@       andere Meldung: " + f);
}

function Schutztest::Start()
{
	this.Sleep(5);
	AICompany.SetLoanAmount(AICompany.GetMaxLoanAmount());
	AIRoad.SetCurrentRoadType(AIRoad.ROADTYPE_ROAD);
	AIRail.SetCurrentRailType(0);
	local f = function(s, x, y) { return AIMap.GetTileIndex(s[0] + x, s[1] + y); };
	local test = AITestMode();
	local lkw = AIRoad.ROADVEHTYPE_TRUCK, neu = AIStation.STATION_NEW;
	local arten = [
		["Strasse", function(s) : (f) { return AIRoad.BuildRoad(f(s, 0, 0), f(s, 1, 0)); }],
		["Strassendepot", function(s) : (f) { return AIRoad.BuildRoadDepot(f(s, 0, 0), f(s, 1, 0)); }],
		["Haltestelle", function(s) : (f, lkw, neu) { return AIRoad.BuildDriveThroughRoadStation(f(s, 0, 0), f(s, 1, 0), lkw, neu); }],
		["Gleis", function(s) : (f) { return AIRail.BuildRailTrack(f(s, 0, 0), AIRail.RAILTRACK_NE_SW); }],
		["Bahnhof", function(s) : (f, neu) { return AIRail.BuildRailStation(f(s, 0, 0), AIRail.RAILTRACK_NE_SW, 2, 3, neu); }],
		["Lokdepot", function(s) : (f) { return AIRail.BuildRailDepot(f(s, 0, 0), f(s, 1, 0)); }],
		["Flughafen", function(s) : (f, neu) { return AIAirport.BuildAirport(f(s, 0, 0), AIAirport.AT_SMALL, neu); }],
		["Kanal", function(s) : (f) { return AIMarine.BuildCanal(f(s, 0, 0)); }],
		["Firmensitz", function(s) : (f) { return AICompany.BuildCompanyHQ(f(s, 0, 0)); }],
		["Kraftwerk", function(s) : (f) { return AIIndustryType.BuildIndustry(1, f(s, 0, 0)); }],
		["Land anheben", function(s) : (f) { return AITile.RaiseTile(f(s, 1, 1), AITile.SLOPE_N); }],
		["Land absenken", function(s) : (f) { return AITile.LowerTile(f(s, 1, 1), AITile.SLOPE_N); }],
		["Abreissen", function(s) : (f) { return AITile.DemolishTile(f(s, 0, 0)); }],
	];
	local innen = 0, aussen = 0;
	foreach (s in DRIN) innen += AITile.IsBuildable(f(s, 0, 0)) ? 1 : 0;
	foreach (s in DRAUSSEN) aussen += AITile.IsBuildable(f(s, 0, 0)) ? 1 : 0;
	AILog.Info("@" + (innen == 0 && aussen == DRAUSSEN.len() ? "gut    " : "FEHLER ") + "Auskunft an KIs: bebaubar im Schutzgebiet "
		+ innen + ", ausserhalb " + aussen);
	foreach (a in arten) this.Pruefe(a[0], a[1], DRIN, DRAUSSEN, false);
	this.Pruefe("Bruecke darueber", function(s) {
		local a = AIMap.GetTileIndex(s[0], s[1]), b = AIMap.GetTileIndex(s[2], s[3]);
		return AIBridge.BuildBridge(AIVehicle.VT_ROAD, AIBridgeList_Length(AIMap.DistanceManhattan(a, b) + 1).Begin(), a, b);
	}, BRUECKEN_DRIN, BRUECKEN_DRAUSSEN, false);
	this.Pruefe("Tunnel darunter (erlaubt)", function(s) { return AITunnel.BuildTunnel(AIVehicle.VT_ROAD, AIMap.GetTileIndex(s[0], s[1])); },
		TUNNEL_DRIN, TUNNEL_DRAUSSEN, true);
	this.Pruefe("Baum pflanzen (erlaubt)", function(s) : (f) { return AITile.PlantTree(f(s, 0, 0)); }, DRIN, DRAUSSEN, true);
	AILog.Info("@fertig");
	while (true) this.Sleep(1000);
}
'''


def stellen_suchen(k):
    """Sucht Baustellen: je eine Liste im Schutzgebiet und ausserhalb."""
    n = k.breite
    frei = {i for i, t in enumerate(k.roh) if t >> 4 in (liefertest.FREI, liefertest.BAEUME)}
    schutz = {i for i in frei if k.roh[i] & 3 == 3}
    offen = frei - schutz
    zufall = random.Random(1)

    def eben(i, menge, breite, hoehe):
        h = k.hoehen[i]
        return all(i + a + b * n in menge and k.hoehen[i + a + b * n] == h for a in range(breite) for b in range(hoehe))

    def flaechen(menge):
        auswahl = [i for i in sorted(menge) if 20 < i % n < n - 20 and 20 < i // n < n - 20]
        zufall.shuffle(auswahl)
        treffer = []
        for i in auswahl:
            if eben(i, menge, 7, 7):
                treffer.append((i % n, i // n))
                if len(treffer) == STELLEN:
                    break
        return treffer

    def bruecken(mitte):
        """Enden auf offenem Land, dazwischen ein bis sechs Felder aus mitte, alles eben."""
        treffer = []
        auswahl = [i for i in sorted(mitte) if 20 < i % n < n - 20 and 20 < i // n < n - 20]
        zufall.shuffle(auswahl)
        for i in auswahl:
            if len(treffer) >= STELLEN:
                break
            for s in (1, n):
                laenge = next((l for l in range(1, 7) if i + l * s in offen), None) if mitte is schutz else 3
                if laenge and i - s in offen and i + laenge * s in offen and all(i + j * s in mitte for j in range(laenge)) \
                        and len({k.hoehen[i + j * s + d] for j in range(-1, laenge + 1) for d in (0, 1, n, n + 1)}) == 1:
                    treffer.append(((i - s) % n, (i - s) // n, (i + laenge * s) % n, (i + laenge * s) // n))
        return treffer[:STELLEN]

    def tunnel():
        """Gerade Haenge, deren Tunnel auf offenem Land endet; getrennt danach, ob ein Schutzgebiet darueber liegt."""
        drin, draussen = [], []
        for i in sorted(offen):
            x, y = i % n, i // n
            if not (20 < x < n - 20 and 20 < y < n - 20):
                continue
            nord, west, ost, sued = k.ecken(x, y)
            if nord == ost and west == sued and west == nord + 1:
                s = 1
            elif nord == west and ost == sued and ost == nord + 1:
                s = n
            else:
                continue
            for laenge in range(2, 20):
                j = i + laenge * s
                if k.hoehen[j + s] == nord or k.hoehen[j] <= nord:
                    break
            a, b, c, d = k.ecken(j % n, j // n)
            gegenhang = (a == c == nord + 1 and b == d == nord) if s == 1 else (a == b == nord + 1 and c == d == nord)
            if j in offen and gegenhang:
                (drin if any(i + m * s in schutz for m in range(1, laenge)) else draussen).append((x, y))
        zufall.shuffle(draussen)
        return drin[:STELLEN], draussen[:STELLEN]

    tunnel_drin, tunnel_draussen = tunnel()
    return {"DRIN": flaechen(schutz), "DRAUSSEN": flaechen(offen), "BRUECKEN_DRIN": bruecken(schutz),
            "BRUECKEN_DRAUSSEN": bruecken(offen), "TUNNEL_DRIN": tunnel_drin, "TUNNEL_DRAUSSEN": tunnel_draussen}


def main():
    region = sys.argv[1] if len(sys.argv) > 1 else "niedersachsen"
    karte.region_setzen(region)
    arbeit, ki = schiffstest.ordner_anlegen(f"schutztest_{region}", f"{region}_industrie", "Schutztest")
    (arbeit / "lesen.cfg").write_text("[network]\nparticipate_survey = no\n")
    k = liefertest.karte_lesen(arbeit)
    (ki / "info.nut").write_text(INFO)
    (ki / "main.nut").write_text(HAUPT)
    (ki / "daten.nut").write_text("".join(f"{name} <- {[list(s) for s in liste]};\n" for name, liste in stellen_suchen(k).items()))
    schiffstest.spiel_starten(arbeit, 20_000, viel_geld=True)
    log = (arbeit / "log.txt").read_text(encoding="utf-8", errors="replace")
    if "@fertig" not in log or "@FEHLER" in log:
        raise SystemExit("NICHT bestanden")
    print("bestanden")


if __name__ == "__main__":
    main()
