#!/usr/bin/env python3
"""Prueft im echten Spiel, ob Lieferketten laufen und sich lohnen.

Aufruf: liefertest.py [niedersachsen|deutschland|braunschweig] [--preise] [--autobahn] [--nur Kette[,Kette]]
--preise nimmt das Szenario mit der Preis-Erweiterung aus tools/preise/preise_einsetzen.py.
--autobahn baut die Strecken nach dem Bau zur Autobahn um (nur Braunschweig), zum Vergleich mit einem Lauf ohne.
--nur baut nur diese Ketten, dann stoeren sich die Ketten nicht gegenseitig.

Arbeitet auf einer Kopie von ausgabe/<Region>_industrie.scn. Das Skript liest die Karte aus dem
Spiel, sucht fuer jede Kette einen Strassenweg, und eine Test-KI baut Strassen, Haltestellen und
Lkw. Nach jedem Wirtschaftsjahr meldet sie Transport, Produktion und Gewinn.
"""

import argparse
import heapq
import json
import math
import pathlib
import subprocess
import sys

import erzeuge_karte as karte
import schiffstest

JAHRE = 4
# Name, Fracht, Quelle, Ziel (Namen aus industrie.json); spaetere Ketten duerfen fruehere Strassen nutzen.
KETTEN = [
    ("Erz", "IORE", "Grube Haverlahwiese", "Salzgitter AG"),
    ("Stahl", "STEL", "Salzgitter AG", "Volkswagenwerk Wolfsburg"),
    ("Kohle", "COAL", "Bergwerk Ost", "Kraftwerk Bergkamen"),
]
# Bergkamen liegt nicht auf der Karte.
KETTEN_REGION = {"braunschweig": [*KETTEN[:2], ("Kohle", "COAL", "Tagebau Schöningen", "Gemeinschaftskraftwerk Hannover")],
                 "nordsee": [("Getreide", "GRAI", "Ostfriesland", "Muehle Wilhelmshaven"), ("Vieh", "LVST", "Oldenburger Münsterland", "Vechta")],
                 "steiermark": [("Erz", "IORE", "Eisenerz", "Leoben"), ("Kohle", "COAL", "Köflach", "Voitsberg")]}

# Industrienummern je Fracht, siehe TYPEN in industrie_bauen.py
QUELLTYP = {"GRAI": (9,), "LVST": (9,), "IORE": (18,), "COAL": (0,)}
ZIELTYP = {"GRAI": (6,), "LVST": (6,), "IORE": (8,), "COAL": (1,)}

LESEN = '''
import gdb, json
def zahl(w):
    while w.type.strip_typedefs().code == gdb.TYPE_CODE_STRUCT:
        f = w.type.strip_typedefs().fields()
        w = w[([x for x in f if not x.is_base_class and hasattr(x, "bitpos")] or f)[0]]
    return int(w)
feld = gdb.lookup_type("Tile::TileBase")
breite = zahl(gdb.parse_and_eval("Map::size_x"))
start = int(gdb.parse_and_eval("(unsigned long)&Tile::base_tiles[0]"))
daten = bytes(gdb.selected_inferior().read_memory(start, zahl(gdb.parse_and_eval("Map::size")) * feld.sizeof))
lage = {f.name: f.bitpos // 8 for f in feld.fields()}
for name in ("type", "height", "m5"):
    open(ORDNER + "/" + name + ".bin", "wb").write(daten[lage[name]::feld.sizeof])
pool = gdb.parse_and_eval("_industry_pool")
anfang = pool["data"]["_M_impl"]["_M_start"]
liste = []
for i in range(int(pool["first_unused"])):
    if int(anfang[i].cast(gdb.lookup_type("unsigned long"))):
        o, t = anfang[i].dereference()["location"], int(anfang[i].dereference()["type"])
        tile = zahl(o["tile"])
        liste.append([t, tile % breite, tile // breite, int(o["w"]), int(o["h"])])
json.dump({"breite": breite, "industrien": liste}, open(ORDNER + "/karte.json", "w"))
'''

INFO = schiffstest.INFO.replace("Schiffstest", "Liefertest").replace("SCHT", "LIEF") \
    .replace("die Schiffbarkeit der Fluesse", "Lieferketten")

HAUPT = '''require("daten.nut");

class Liefertest extends AIController {
	function Start();
	function Feld(x, y) { return AIMap.GetTileIndex(x, y); }
	function Fracht(name);
	function LkwKette(k);
	function Umbauen(k);
	function ZugKette(k);  // in zugtest.py
	function Beobachten(ketten);
	function Melde(text) { AILog.Info("@" + text); }
}

function Liefertest::Start()
{
	this.Sleep(5);
	AICompany.SetLoanAmount(AICompany.GetMaxLoanAmount());
	AIRoad.SetCurrentRoadType(AIRoad.ROADTYPE_ROAD);
	AIRail.SetCurrentRailType(0);
	local ketten = [];
	foreach (k in KETTEN) {
		local kette = k.art == "Lkw" ? this.LkwKette(k) : this.ZugKette(k);
		if (kette != null) ketten.append(kette);
	}
	this.Beobachten(ketten);
}

function Liefertest::Fracht(name)
{
	foreach (c, _ in AICargoList()) if (AICargo.GetCargoLabel(c) == name) return c;
}

/* Baut die Strecke der Kette zur Autobahn um. */
function Liefertest::Umbauen(k)
{
	local typ = null;
	foreach (t, _ in AIRoadTypeList(AIRoad.ROADTRAMTYPES_ROAD)) {
		local name = AIRoad.GetName(t);
		if (name == "Motorway" || name == "Autobahn") typ = t;
	}
	if (typ == null) { this.Melde("keine Autobahn im Spiel"); return false; }
	local vorher = AICompany.GetBankBalance(AICompany.COMPANY_SELF), felder = 0, autobahn = 0;
	foreach (s in k.strecke) {
		local a = this.Feld(s[1], s[2]), b = this.Feld(s[3], s[4]);
		AIRoad.ConvertRoadType(a, b, typ);
		if (s[0] == 1) { felder += 2; if (AIRoad.HasRoadType(a, typ) && AIRoad.HasRoadType(b, typ)) autobahn += 2; continue; }
		for (local x = min(s[1], s[3]); x <= max(s[1], s[3]); x++) {
			for (local y = min(s[2], s[4]); y <= max(s[2], s[4]); y++) {
				felder++;
				if (AIRoad.HasRoadType(this.Feld(x, y), typ)) autobahn++;
			}
		}
	}
	this.Melde(k.name + " Autobahn auf " + autobahn + " von " + felder + " Feldern (Ecken doppelt), Umbau "
		+ (vorher - AICompany.GetBankBalance(AICompany.COMPANY_SELF)));
	return autobahn > felder * 9 / 10;
}

/* Baut eine Kette mit Lkw; liefert null, wenn etwas fehlschlaegt. */
function Liefertest::LkwKette(k)
{
	local fracht = this.Fracht(k.fracht);
	local konto = AICompany.GetBankBalance(AICompany.COMPANY_SELF);
	local fehler = 0;
	foreach (s in k.strecke) {
		local a = this.Feld(s[1], s[2]), b = this.Feld(s[3], s[4]), ok = false;
		for (local versuch = 0; versuch < 20 && !ok; versuch++) {
			if (s[0] == 0) {
				ok = AIRoad.BuildRoad(a, b) || AIError.GetLastError() == AIError.ERR_ALREADY_BUILT;
			} else {
				local arten = AIBridgeList_Length(AIMap.DistanceManhattan(a, b) + 1);
				arten.Valuate(AIBridge.GetMaxSpeed);
				arten.Sort(AIList.SORT_BY_VALUE, false);
				ok = AIBridge.BuildBridge(AIVehicle.VT_ROAD, arten.Begin(), a, b);
			}
			if (!ok) {
				if (AIError.GetLastError() != AIError.ERR_VEHICLE_IN_THE_WAY) break;
				this.Sleep(20);
			}
		}
		if (!ok) { fehler++; this.Melde(k.name + " Strecke " + s[1] + "/" + s[2] + "-" + s[3] + "/" + s[4] + ": " + AIError.GetLastErrorString()); }
	}
	if (AUTOBAHN && !this.Umbauen(k)) fehler++;
	local art = AIRoad.GetRoadVehicleTypeForCargo(fracht), halte = [];
	foreach (h in [k.von, k.nach]) {
		local ok = AIRoad.BuildDriveThroughRoadStation(this.Feld(h[0], h[1]), this.Feld(h[2], h[3]), art, AIStation.STATION_NEW);
		if (!ok) { fehler++; this.Melde(k.name + " Haltestelle " + h[0] + "/" + h[1] + ": " + AIError.GetLastErrorString()); }
		halte.append(this.Feld(h[0], h[1]));
	}
	local depot = null;
	foreach (d in k.depots) {
		local t = this.Feld(d[0], d[1]), f = this.Feld(d[2], d[3]);
		if (AIRoad.BuildRoadDepot(t, f) && AIRoad.BuildRoad(t, f)) { depot = t; break; }
	}
	local radius = AIStation.GetCoverageRadius(art == AIRoad.ROADVEHTYPE_TRUCK ? AIStation.STATION_TRUCK_STOP : AIStation.STATION_BUS_STOP);
	if (AITile.GetCargoProduction(halte[0], fracht, 1, 1, radius) == 0) { fehler++; this.Melde(k.name + " Quelle nicht im Einzugsgebiet"); }
	if (AITile.GetCargoAcceptance(halte[1], fracht, 1, 1, radius) < 8) { fehler++; this.Melde(k.name + " Ziel nimmt die Fracht nicht an"); }
	if (depot == null) { fehler++; this.Melde(k.name + " kein Depot: " + AIError.GetLastErrorString()); }

	local typen = AIEngineList(AIVehicle.VT_ROAD);
	typen.Valuate(AIEngine.CanRefitCargo, fracht);
	typen.KeepValue(1);
	typen.Valuate(AIEngine.IsBuildable);
	typen.KeepValue(1);
	typen.Valuate(AIEngine.GetRoadType);
	typen.KeepValue(AIRoad.ROADTYPE_ROAD);
	typen.Valuate(AIEngine.GetCapacity);
	typen.Sort(AIList.SORT_BY_VALUE, false);
	local kosten = konto - AICompany.GetBankBalance(AICompany.COMPANY_SELF);
	if (fehler > 0 || typen.IsEmpty()) { this.Melde("bau " + k.name + " FEHLGESCHLAGEN"); return null; }
	local typ = typen.Begin();
	this.Melde("bau " + k.name + " ok, " + k.felder + " Felder Weg, Baukosten " + kosten + ", " + AIEngine.GetName(typ)
		+ " (" + AIEngine.GetCapacity(typ) + " t, " + AIEngine.GetMaxSpeed(typ) + " km/h, Preis " + AIEngine.GetPrice(typ) + ")");
	local erster = AIVehicle.BuildVehicle(depot, typ);
	if (!AIVehicle.IsValidVehicle(erster)) { this.Melde("bau " + k.name + " kein Lkw: " + AIError.GetLastErrorString()); return null; }
	AIVehicle.RefitVehicle(erster, fracht);
	AIOrder.AppendOrder(erster, halte[0], (k.voll ? AIOrder.OF_FULL_LOAD : 0) | AIOrder.OF_NON_STOP_INTERMEDIATE);
	AIOrder.AppendOrder(erster, halte[1], AIOrder.OF_UNLOAD | AIOrder.OF_NO_LOAD | AIOrder.OF_NON_STOP_INTERMEDIATE);
	AIVehicle.StartStopVehicle(erster);
	return { name = k.name, fracht = fracht, fahrzeuge = [erster], depot = depot, station = AIStation.GetStationID(halte[0]),
		quelle = AIIndustry.GetIndustryID(this.Feld(k.quelle[0], k.quelle[1])), ziel = AIIndustry.GetIndustryID(this.Feld(k.ziel[0], k.ziel[1])),
		art = "Lkw", anfangs = k.anfangs, hoechstens = 60, schub = k.schub, schwelle = 2 * AIEngine.GetCapacity(typ) };
}
'''

# Kauft Fahrzeuge nach und meldet die Jahreswerte; auch fuer zugtest.py und netztest.py.
BEOBACHTEN = '''
function Liefertest::Beobachten(ketten)
{
	foreach (k in ketten) { k.erzeugt <- 0; k.bewegt <- 0; k.ergebnis <- 0; k.fahrten <- 0; k.unfaelle <- 0; k.auftrag <- {}; k.tempo <- 0; k.tempi <- 0; k.spitze <- 0; }
	local monat = AIDate.GetMonth(AIDate.GetCurrentDate()), jahr = 0;
	while (jahr < JAHRE && ketten.len() > 0) {
		this.Sleep(74);
		while (AIEventController.IsEventWaiting()) {
			local e = AIEventController.GetNextEvent();
			if (e.GetEventType() != AIEvent.ET_VEHICLE_CRASHED) continue;
			local unfall = AIEventVehicleCrashed.Convert(e), v = unfall.GetVehicleID();
			if (unfall.GetCrashReason() != AIEventVehicleCrashed.CRASH_RV_LEVEL_CROSSING) this.Melde("Unfall abseits eines Bahnuebergangs");
			foreach (k in ketten) foreach (i, w in k.fahrzeuge) if (v == w) { k.unfaelle++; k.fahrzeuge.remove(i); break; }
		}
		foreach (k in ketten) {
			foreach (v in k.fahrzeuge) {  // jeder zweite Auftragswechsel ist eine Lieferung
				local o = AIOrder.ResolveOrderPosition(v, AIOrder.ORDER_CURRENT);
				if (v in k.auftrag && k.auftrag[v] == 1 && o == 0) k.fahrten++;
				k.auftrag[v] <- o;
				if (AIVehicle.GetState(v) != AIVehicle.VS_RUNNING) continue;
				local tempo = AIVehicle.GetCurrentSpeed(v);
				k.tempo += tempo; k.tempi++;
				if (tempo > k.spitze) k.spitze = tempo;
			}
		}
		local neu = AIDate.GetMonth(AIDate.GetCurrentDate());
		if (neu == monat) continue;
		monat = neu;
		foreach (k in ketten) {
			k.erzeugt += AIIndustry.GetLastMonthProduction(k.quelle, k.fracht);
			k.bewegt += AIIndustry.GetLastMonthTransported(k.quelle, k.fracht);
			foreach (c, _ in AICargoList_IndustryProducing(k.ziel)) k.ergebnis += AIIndustry.GetLastMonthProduction(k.ziel, c);
			// Nachkaufen, solange Fracht liegen bleibt; am Anfang fehlen Fahrzeuge fuer den Umlauf.
			local wartet = AIStation.GetCargoWaiting(k.station, k.fracht);
			if (k.fahrzeuge.len() < k.hoechstens && (k.fahrzeuge.len() < k.anfangs || wartet > k.schwelle)) {
				for (local i = 0; i < k.schub; i++) {
					local v = AIVehicle.CloneVehicle(k.depot, k.fahrzeuge[0], true);
					if (AIVehicle.IsValidVehicle(v)) { AIVehicle.StartStopVehicle(v); k.fahrzeuge.append(v); }
				}
			}
		}
		if (monat != 1) continue;
		jahr++;
		this.Melde("jahr " + jahr + " Konto " + AICompany.GetBankBalance(AICompany.COMPANY_SELF) + ", Kredit " + AICompany.GetLoanAmount());
		foreach (k in ketten) {
			local gewinn = 0;
			foreach (v in k.fahrzeuge) gewinn += AIVehicle.GetProfitLastYear(v);
			this.Melde("jahr " + jahr + " " + k.name + ": " + k.fahrzeuge.len() + " " + k.art + ", abgeholt " + k.bewegt + " von " + k.erzeugt
				+ " t, Gewinn der Fahrzeuge " + gewinn + ", Zielwerk erzeugt " + k.ergebnis + ", Fahrten " + k.fahrten + ", Unfaelle " + k.unfaelle
				+ ", unterwegs im Mittel " + (k.tempi > 0 ? k.tempo / k.tempi : 0) + " km/h, hoechstens " + k.spitze);
			k.erzeugt = 0; k.bewegt = 0; k.ergebnis = 0; k.fahrten = 0; k.unfaelle = 0; k.tempo = 0; k.tempi = 0; k.spitze = 0;
		}
	}
	this.Melde("fertig");
	while (true) this.Sleep(1000);
}
'''

RICHTUNGEN = ((1, 0), (0, 1), (-1, 0), (0, -1))
FREI, STRASSE, BAEUME, WASSER = 0, 2, 4, 6  # Feldarten (TileType)


class Karte:
    """Feldarten und Hoehen, wie sie im Spiel stehen."""

    def __init__(self, ordner):
        kopf = json.loads((ordner / "karte.json").read_text())
        self.breite, self.industrien = kopf["breite"], kopf["industrien"]
        self.roh, self.hoehen, self.m5 = (bytearray((ordner / f"{n}.bin").read_bytes()) for n in ("type", "height", "m5"))
        self.hoehe = len(self.roh) // self.breite
        self.strecken = {}     # je Kette der geplante Weg, fuer netztest.py
        self.belegt = set()    # Haltestellen und Depots
        self.strassen = set()  # von frueheren Ketten geplant

    def art(self, x, y):
        return self.roh[y * self.breite + x] >> 4

    def ecken(self, x, y):
        """Hoehen der Ecken Nord, West (x+1), Ost (y+1), Sued."""
        i = y * self.breite + x
        return self.hoehen[i], self.hoehen[i + 1], self.hoehen[i + self.breite], self.hoehen[i + self.breite + 1]

    def eben(self, x, y):
        return len(set(self.ecken(x, y))) == 1

    def innen(self, x, y, rand=4):
        """Liegt das Feld mindestens rand Felder vom Kartenrand?"""
        return rand <= x < self.breite - rand and rand <= y < self.hoehe - rand

    def befahrbar(self, x, y):
        """Darf hier eine Strasse liegen? Unter Bruecken nicht, vorhandene Strassen gehoeren dazu."""
        if (x, y) in self.belegt or not self.innen(x, y) \
                or self.roh[y * self.breite + x] & 0x0C:
            return False
        art = self.art(x, y)
        if art in (FREI, BAEUME):
            return self.roh[y * self.breite + x] & 3 != 3  # Naturschutzgebiet, siehe IsNatureReserve()
        return (art == STRASSE and self.m5[y * self.breite + x] >> 6 == 0)

    def passt(self, x, y, hinein, hinaus):
        """Ebene Felder erlauben alles, geneigte nur die Fahrt gerade bergauf oder bergab."""
        n, w, o, s = self.ecken(x, y)
        if n == w == o == s:
            return True
        if hinein != hinaus:
            return False
        return (n == o and w == s) if hinein[0] else (n == w and o == s)

    def bauplatz(self, x, y):
        return (x, y) not in self.strassen and self.befahrbar(x, y) and self.eben(x, y) and self.art(x, y) in (FREI, BAEUME)

    def bruecke(self, x, y, r):
        """Laenge einer Bruecke in Richtung r ueber Wasser, sonst 0."""
        if not self.eben(x, y) or (x, y) in self.strassen or self.art(x, y) not in (FREI, BAEUME):
            return 0
        hoehe = self.ecken(x, y)[0]
        for n in range(1, 14):
            a, b = x + n * r[0], y + n * r[1]
            if not self.innen(a, b):
                return 0
            if self.art(a, b) == WASSER and max(self.ecken(a, b)) <= hoehe and not self.roh[b * self.breite + a] & 0x0C:
                continue
            return n if n > 1 and self.bauplatz(a, b) and self.ecken(a, b)[0] == hoehe else 0
        return 0

    def halteplaetze(self, werk):
        """Plaetze (Feld, Richtung) hoechstens zwei Felder neben dem Werk, davor und dahinter frei."""
        _, x0, y0, w, h = werk
        for x in range(x0 - 2, x0 + w + 2):
            for y in range(y0 - 2, y0 + h + 2):
                for r in RICHTUNGEN:
                    if all(self.bauplatz(x + i * r[0], y + i * r[1]) for i in (-1, 0, 1)):
                        yield (x, y), r


def weg_suchen(k, quelle, ziel):
    """Guenstigster Strassenweg; liefert Halteplaetze und Abschnitte (Feld, Feld, Bruecke)."""
    starts, ziele = {}, {}
    for p, r in k.halteplaetze(quelle):
        starts[(p[0] + r[0], p[1] + r[1]), r] = p
    for p, r in k.halteplaetze(ziel):
        ziele.setdefault((p[0] - r[0], p[1] - r[1]), (p, r))
    if not starts or not ziele:
        raise SystemExit("Kein Platz fuer eine Haltestelle")
    mx, my = (sum(z[i] for z in ziele) / len(ziele) for i in (0, 1))

    def rest(f):
        return 0.6 * max(abs(f[0] - mx) + abs(f[1] - my) - 12, 0)

    kosten, vor = dict.fromkeys(starts, 0), {}
    reihe = [(rest(z[0]), 0, z) for z in starts]
    heapq.heapify(reihe)
    while reihe:
        _, c, (f, r) = heapq.heappop(reihe)
        if c > kosten[f, r]:
            continue
        # Auf der Rampe einer Bruecke kann eine Strasse weder abbiegen noch kreuzen.
        rampe = (f, r) in vor and abs(f[0] - vor[f, r][0][0]) + abs(f[1] - vor[f, r][0][1]) > 1
        if f in ziele and not rampe:
            weg = [(f, r)]
            while weg[-1] in vor:
                weg.append(vor[weg[-1]])
            weg.reverse()
            p, a = starts[weg[0]], ziele[f]
            felder = [w[0] for w in weg]
            sperre = {p, (p[0] - weg[0][1][0], p[1] - weg[0][1][1]), a[0], (a[0][0] + a[1][0], a[0][1] + a[1][1])}
            if len(sperre) == 4 and not sperre & set(felder):
                return (p, weg[0][1]), a, felder
            ziele.pop(f)
            continue
        for n in RICHTUNGEN:
            if n == (-r[0], -r[1]) or (rampe and n != r) or not k.passt(*f, r, n):
                continue
            z = (f[0] + n[0], f[1] + n[1])
            schritte = []
            if k.befahrbar(*z) and (k.eben(*z) or k.passt(*z, n, n)):
                alt = z in k.strassen or k.art(*z) == STRASSE
                schritte.append((z, 0.6 if alt else 1.5 if k.art(*z) == BAEUME else 1))
            if n == r and not rampe and (laenge := k.bruecke(*f, n)):
                schritte.append(((f[0] + laenge * n[0], f[1] + laenge * n[1]), 8 + 2 * laenge))
            for z, preis in schritte:
                neu = c + preis + (0.3 if n != r else 0) + (0 if k.eben(*z) else 0.5)
                if neu < kosten.get((z, n), math.inf):
                    kosten[z, n], vor[z, n] = neu, (f, r)
                    heapq.heappush(reihe, (neu + rest(z), neu, (z, n)))
    raise SystemExit("Kein Strassenweg gefunden")


def kette_planen(k, werke, name, fracht, von, nach, *, voll=True, anfangs=3, schub=2):
    """Sucht den Weg und schreibt ihn als Squirrel-Tabelle.

    voll: Lkw warten auf volle Ladung. anfangs: so viele Lkw werden auf jeden Fall gekauft, je Monat schub Stueck.
    """
    (p, r), (q, s), felder = weg_suchen(k, werke[von], werke[nach])
    alle = [(p[0] - r[0], p[1] - r[1]), p, *felder, q, (q[0] + s[0], q[1] + s[1])]
    strecke, i = [], 0
    while i < len(alle) - 1:
        a, b = alle[i], alle[i + 1]
        lang = abs(a[0] - b[0]) + abs(a[1] - b[1])
        j = i + 1
        if lang == 1:  # gerade Stuecke ohne Bruecke zusammenfassen
            while j + 1 < len(alle) and (alle[j + 1][0] - alle[j][0], alle[j + 1][1] - alle[j][1]) == (b[0] - a[0], b[1] - a[1]):
                j += 1
        strecke.append([int(lang > 1), *a, *alle[j]])
        i = j
    k.belegt |= {p, q}
    depots = []
    for f in felder[2:40]:
        for n in RICHTUNGEN:
            d = (f[0] + n[0], f[1] + n[1])
            if k.eben(*f) and f not in k.belegt and k.bauplatz(*d) and d not in alle:
                depots.append([*d, *f])
    k.strassen |= set(alle)
    for a, b in zip(alle, alle[1:]):  # Brueckenkoepfe kann keine spaetere Strasse kreuzen
        if abs(a[0] - b[0]) + abs(a[1] - b[1]) > 1:
            k.belegt |= {a, b}
    laenge = sum(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in zip(alle, alle[1:]))
    print(f"  {name}: {von} -> {nach}, {laenge} Felder ({laenge * karte.FELD_M / 1000:.0f} km), "
          f"{sum(t[0] for t in strecke)} Bruecken")

    def werk(w):
        return f"[{werke[w][1]}, {werke[w][2]}]"

    k.strecken[name] = alle, depots[:30]
    return (f'{{ art = "Lkw", voll = {str(voll).lower()}, anfangs = {anfangs}, schub = {schub}, name = "{name}", fracht = "{fracht}", felder = {laenge}, strecke = {strecke}, '
            f"von = {[*p, p[0] + r[0], p[1] + r[1]]}, nach = {[*q, q[0] - s[0], q[1] - s[1]]}, "
            f"depots = {depots[:30]}, quelle = {werk(von)}, ziel = {werk(nach)} }}")


def karte_lesen(arbeit):
    """Laesst sich Felder und Industrien vom Spiel geben."""
    (arbeit / "lesen.py").write_text(f"ORDNER = {str(arbeit)!r}\n{LESEN}", encoding="utf-8")
    host = ["flatpak-spawn", "--host"] if pathlib.Path("/.flatpak-info").exists() else []
    build = karte.ORDNER.parents[1] / "build"
    ausgabe = subprocess.run(
        [*host, "timeout", "60", "gdb", "-q", "-batch", "-ex", "set debuginfod enabled off",
         "-ex", "break StateGameLoop if (int)_game_mode == 1", "-ex", "run", "-ex", f"source {arbeit / 'lesen.py'}", "-ex", "kill",
         "--args", str(build / "openttd"), "-c", str(arbeit / "lesen.cfg"), "-v", "null:ticks=5", "-s", "null", "-m", "null",
         "-b", "null", "-g", str(arbeit / "karte.scn")], cwd=build, capture_output=True, text=True, check=False)
    if not (arbeit / "karte.json").exists():
        raise SystemExit("Karte nicht lesbar:\n" + (ausgabe.stdout + ausgabe.stderr)[-800:])
    return Karte(arbeit)


def werke_finden(k, ketten=None):
    """Ordnet die echten Werke der Ketten den Industrien im Spiel zu."""
    from industrie_bauen import ROHSTOFFE, STANDORTE, TYPEN
    werke = {}
    # Regionen mit eigener Liste: die Standorte so nehmen, wie industrie_bauen.py sie gesetzt hat.
    gebaut = karte.CACHE / f"industrie_{karte.NAME}" / "industrie_ergebnis.json"
    if karte.NAME in ("nordsee", "steiermark"):
        lage = {(w[1], w[2]): w for w in k.industrien}
        for name, fracht, von, nach in ketten:
            for ort, quelle in ((von, True), (nach, False)):
                x, y = next(e["gebaut"] for e in json.loads(gebaut.read_text(encoding="utf-8"))
                            if e["name"] == ort and e["gebaut"] and (e["art"] in ROHSTOFFE) == quelle and e["typ"] in (QUELLTYP[fracht] if quelle else ZIELTYP[fracht]))
                werke[ort] = min(lage.values(), key=lambda w, x=x, y=y: math.dist((x, y), (w[1] + 2, w[2] + 2)))
        return werke
    for s in json.loads(STANDORTE.read_text(encoding="utf-8")):
        if any(s["name"] in kette[2:] for kette in ketten or KETTEN):
            rechts, hoch = karte.NACH_KARTE.transform(s["laenge"], s["breite"])
            x, y = (karte.OBEN - hoch) / karte.FELD_M, (rechts - karte.LINKS) / karte.FELD_M
            werke[s["name"]] = min((w for w in k.industrien if w[0] == TYPEN[s["art"]]),
                                   key=lambda w, x=x, y=y: math.dist((x, y), (w[1] + 2, w[2] + 2)))
    return werke


def main(ordner="liefertest", vor_start=None, **start):
    """vor_start(arbeit) laeuft direkt vor dem Spiel, start geht an spiel_starten (liefervertragstest.py)."""
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("region", nargs="?", default="niedersachsen")
    p.add_argument("--preise", action="store_true")
    p.add_argument("--autobahn", action="store_true")
    p.add_argument("--nur")
    a = p.parse_args()
    region = a.region
    karte.region_setzen(region)
    arbeit, ki = schiffstest.ordner_anlegen(f"{ordner}_{region}" + (f"_{a.nur}" if a.nur else "") + ("_autobahn" if a.autobahn else ""), f"{region}_industrie", "Liefertest",
                                            region if a.preise else None)
    (arbeit / "lesen.cfg").write_text("[network]\nparticipate_survey = no\n")
    k = karte_lesen(arbeit)

    ketten = [kette for kette in KETTEN_REGION.get(region, KETTEN) if a.nur is None or kette[0] in a.nur.split(",")]
    if not ketten:
        raise SystemExit(f"Kette {a.nur} gibt es nicht")
    werke = werke_finden(k, ketten)
    print(region)
    tabellen = [kette_planen(k, werke, *kette) for kette in ketten]
    (ki / "daten.nut").write_text(f"JAHRE <- {JAHRE};\nAUTOBAHN <- {str(a.autobahn).lower()};\nKETTEN <- [\n" + ",\n".join(tabellen) + "\n];\n", encoding="utf-8")
    (ki / "info.nut").write_text(INFO)
    (ki / "main.nut").write_text(HAUPT + BEOBACHTEN)
    if vor_start:
        vor_start(arbeit)
    schiffstest.spiel_starten(arbeit, 74 * 366 * (JAHRE + 1), **start)


if __name__ == "__main__":
    main()
