#!/usr/bin/env python3
"""Prueft im echten Spiel, ob Schiffe die Fluesse befahren koennen.

Aufruf: schiffstest.py <Region> <Fluss> [Ticks]

Eine Test-KI baut auf einer Kopie des Szenarios alle Schleusen und je Ort einen
Hafen, schickt Schiffe zwischen Nachbarorten hin und zurueck sowie eines ueber
die ganze Strecke los und meldet jede Ankunft. Das Szenario selbst bleibt unveraendert.
"""

import json
import pathlib
import re
import shutil
import subprocess
import sys
import time

import numpy as np

import erzeuge_karte as karte
import gewaesser

# Orte von der Quelle zur Muendung (Breite, Laenge).
STRECKEN = {
    ("deutschland", "rhein"): {"Basel": (47.57, 7.59), "Karlsruhe": (49.01, 8.30), "Mannheim": (49.49, 8.46),
                               "Koblenz": (50.36, 7.60), "Koeln": (50.94, 6.96), "Duisburg": (51.45, 6.73),
                               "DenHelder": (52.93, 4.72)},
    ("deutschland", "elbe"): {"Dresden": (51.06, 13.74), "Dessau": (51.87, 12.20), "Magdeburg": (52.13, 11.64),
                              "Wittenberge": (52.99, 11.75), "Hamburg": (53.54, 9.98),
                              "Cuxhaven": (53.88, 8.70)},
    ("niedersachsen", "elbe"): {"Wittenberge": (52.99, 11.75), "Lauenburg": (53.37, 10.55), "Hamburg": (53.54, 9.98),
                              "Cuxhaven": (53.88, 8.70)},
    ("niedersachsen", "weser"): {"HannMuenden": (51.42, 9.65), "Hameln": (52.10, 9.35), "Minden": (52.29, 8.92),
                                 "Bremen": (53.07, 8.80), "Bremerhaven": (53.55, 8.56)},
    ("braunschweig", "elbe"): {"Hitzacker": (53.15, 11.05), "Lauenburg": (53.37, 10.55), "Hamburg": (53.54, 9.98),
                              "Glueckstadt": (53.78, 9.41)},
    ("nordsee", "elbe"): {"Lauenburg": (53.37, 10.55), "Hamburg": (53.54, 9.98), "Brunsbuettel": (53.89, 9.14)},
    ("nordsee", "weser"): {"Bremen": (53.07, 8.80), "Bremerhaven": (53.55, 8.56), "Wilhelmshaven": (53.55, 8.16)},
    # Vom westlichen Kartenrand (Richtung Bremen) zu den Kraftwerken.
    ("braunschweig", "aller"): {"Braunschweig": (52.37, 10.46), "Hannover": (52.40, 9.62), "Westrand": (52.925, 9.231)},
    ("braunschweig", "weser"): {"Westrand": (52.154, 9.275), "HannMuenden": (51.42, 9.65), "Kassel": (51.33, 9.50)},
}

# Ecken auf der Landseite (Hangwerte des Spiels: W 1, S 2, O 4, N 8).
ANHEBEN = {(1, 0): 3, (0, 1): 6, (-1, 0): 12, (0, -1): 9}

INFO = '''class Schiffstest extends AIInfo {
	function GetAuthor()      { return "Logistikspiel"; }
	function GetName()        { return "Schiffstest"; }
	function GetShortName()   { return "SCHT"; }
	function GetDescription() { return "Prueft die Schiffbarkeit der Fluesse"; }
	function GetVersion()     { return 1; }
	function GetAPIVersion()  { return "17"; }
	function GetDate()        { return "2026-12-27"; }
	function CreateInstance() { return "Schiffstest"; }
}
RegisterAI(Schiffstest());
'''

HAUPT = '''require("daten.nut");

class Schiffstest extends AIController {
	function Start();
	function Feld(f) { return AIMap.GetTileIndex(f[0], f[1]); }
	function Melde(text) { AILog.Info("@" + text); }
}

function Schiffstest::Start()
{
	this.Sleep(5);
	AICompany.SetLoanAmount(AICompany.GetMaxLoanAmount());

	foreach (f in SCHLEUSEN) {
		local t = this.Feld(f);
		local ok = AIMarine.BuildLock(t);
		this.Melde("schleuse " + f[0] + " " + f[1] + " " + (ok ? "ok" : AIError.GetLastErrorString()));
	}

	local haefen = [];
	foreach (ort in ORTE) {
		local gebaut = null, fehler = "kein Uferplatz";
		foreach (f in ort.haefen) {
			// Schmaler Fluss: erst ein Kanalbecken daneben, damit der Hafen ihn nicht sperrt.
			if (f.len() > 3 && !AIMarine.IsCanalTile(this.Feld([f[3], f[4]])) && !AIMarine.BuildCanal(this.Feld([f[3], f[4]]))) {
				fehler = AIError.GetLastErrorString(); continue;
			}
			// Ebenes Ufer: wie ein Spieler zuerst die Landseite anheben.
			if (f[2] != 0 && !AITile.RaiseTile(this.Feld(f), f[2])) { fehler = AIError.GetLastErrorString(); continue; }
			if (AIMarine.BuildDock(this.Feld(f), AIStation.STATION_NEW)) { gebaut = f; break; }
			fehler = AIError.GetLastErrorString();
		}
		haefen.append(gebaut == null ? null : this.Feld(gebaut));
		this.Melde("hafen " + ort.name + " " + (gebaut == null ? fehler : "ok " + gebaut[0] + " " + gebaut[1] + (gebaut[2] ? " Ufer angehoben" : "")));
	}

	local motoren = AIEngineList(AIVehicle.VT_WATER);
	motoren.Valuate(AIEngine.IsBuildable);
	motoren.KeepValue(1);
	motoren.Valuate(AIEngine.GetMaxSpeed);
	motoren.Sort(AIList.SORT_BY_VALUE, false);
	local motor = motoren.Begin();
	this.Melde("schiffstyp " + AIEngine.GetMaxSpeed(motor) + " km/h " + AIEngine.GetName(motor));

	local fahrten = [];
	for (local i = 0; i + 1 < ORTE.len(); i++) fahrten.append([i, i + 1]);
	fahrten.append([0, ORTE.len() - 1]);
	local schiffe = [], depots = {};
	foreach (n, fahrt in fahrten) {
		local a = fahrt[0], b = fahrt[1];
		local name = ORTE[a].name + "-" + ORTE[b].name;
		if (haefen[a] == null || haefen[b] == null) { this.Melde("fahrt " + name + " ohne Hafen"); continue; }
		if (!(a in depots)) {
			foreach (d in ORTE[a].depots) {
				if (d.len() > 4) {      // Depot in einem eigenen Stichkanal
					foreach (k in [[d[0], d[1]], [d[2], d[3]]])
						if (!AIMarine.IsCanalTile(this.Feld(k))) AIMarine.BuildCanal(this.Feld(k));
				}
				if (AIMarine.BuildWaterDepot(this.Feld(d), this.Feld([d[2], d[3]]))) {
					depots[a] <- this.Feld(d);
					this.Melde("depot " + ORTE[a].name + " " + d[0] + " " + d[1] + " " + d[2] + " " + d[3]);
					break;
				}
			}
		}
		if (!(a in depots)) { this.Melde("fahrt " + name + " kein Depot: " + AIError.GetLastErrorString()); continue; }
		local v = AIVehicle.BuildVehicle(depots[a], motor);
		if (!AIVehicle.IsValidVehicle(v)) { this.Melde("fahrt " + name + " kein Schiff: " + AIError.GetLastErrorString()); continue; }
		AIOrder.AppendOrder(v, haefen[a], AIOrder.OF_NONE);
		AIOrder.AppendOrder(v, haefen[b], AIOrder.OF_NONE);
		AIVehicle.StartStopVehicle(v);
		schiffe.append({ v = v, name = name, phase = 0, seit = 0, tage = 0,
				weite = AIMap.DistanceManhattan(haefen[a], haefen[b]), ganz = b - a > 1 });
	}

	// Das Spiel selbst fragen, ob Schiffe ueberall auf dem Weg weiterkommen.
	// Eigene Haefen und Depots duerfen auf dem Weg liegen, solange daneben Platz ist.
	local frei = function(t) { return !AIMarine.IsWaterDepotTile(t) && !AIMarine.IsDockTile(t) && !AIMarine.IsLockTile(t); }
	for (local i = 1; i < WEG.len(); i++) {
		local a = this.Feld(WEG[i - 1]), b = this.Feld(WEG[i]);
		if (a != b && frei(a) && frei(b) && !AIMarine.AreWaterTilesConnected(a, b)) {
			this.Melde("weg unterbrochen " + WEG[i][0] + " " + WEG[i][1] + " Hang " + AITile.GetSlope(b) + (AITile.IsWaterTile(b) ? "" : " kein Wasser"));
		}
	}

	local offen = schiffe.len();
	while (offen > 0) {
		while (AIEventController.IsEventWaiting()) {
			local e = AIEventController.GetNextEvent();
			if (e.GetEventType() == AIEvent.ET_VEHICLE_LOST) {
				local v = AIEventVehicleLost.Convert(e).GetVehicleID();
				foreach (s in schiffe) if (s.v == v) {
					local o = AIVehicle.GetLocation(v);
					this.Melde("verirrt " + s.name + " bei " + AIMap.GetTileX(o) + " " + AIMap.GetTileY(o));
				}
			}
		}
		foreach (s in schiffe) {
			// Der naechste Auftrag wird erst nach dem Halt im Hafen aktiv.
			if (s.phase == 3 || AIOrder.ResolveOrderPosition(s.v, AIOrder.ORDER_CURRENT) == s.phase % 2) continue;
			local tag = AIDate.GetCurrentDate();
			// Die Gesamtstrecke nur in eine Richtung, zurueck fahren die Teilstrecken.
			if (s.phase == 1 && s.ganz) { s.phase++; offen--; }
			if (s.phase == 1 || s.ganz && s.phase == 2) s.tage = tag - s.seit;
			if (s.phase == 1 || s.ganz && s.phase == 2) this.Melde("ankunft " + s.name + " " + (tag - s.seit));
			if (s.phase == 2 && !s.ganz) { this.Melde("zurueck " + s.name + " " + (tag - s.seit)); offen--; }
			s.phase++;
			s.seit = tag;
		}
		if (this.GetTick() % 3000 < 20) {
			foreach (s in schiffe) if (s.phase < 3) {
				local o = AIVehicle.GetLocation(s.v);
				this.Melde("ort " + s.name + " " + s.phase + " " + AIMap.GetTileX(o) + " " + AIMap.GetTileY(o));
			}
			this.Sleep(20);
		}
		this.Sleep(10);
	}
	// Lohnt sich die Fahrt? Volles Schiff in eine Richtung, abzueglich Betriebskosten.
	foreach (s in schiffe) {
		foreach (fracht, _ in AICargoList()) {
			local label = AICargo.GetCargoLabel(fracht);
			if (label != "PASS" && label != "COAL" && label != "GOOD") continue;
			local bestes = AIEngineList(AIVehicle.VT_WATER);
			bestes.Valuate(AIEngine.CanRefitCargo, fracht);
			bestes.KeepValue(1);
			bestes.Valuate(AIEngine.IsBuildable);
			bestes.KeepValue(1);
			if (bestes.IsEmpty()) continue;
			bestes.Valuate(AIEngine.GetMaxSpeed);
			local typ = bestes.Begin();
			local tage = s.tage * AIEngine.GetMaxSpeed(motor) / AIEngine.GetMaxSpeed(typ);
			local menge = max(AIEngine.GetCapacity(typ), 1);
			local einnahme = menge * AICargo.GetCargoIncome(fracht, s.weite, tage);
			local kosten = AIEngine.GetRunningCost(typ) * tage / 365;
			this.Melde("ertrag " + s.name + " " + label + " " + menge + " Einheiten, " + s.weite + " Felder, " + tage
				+ " Tage: Einnahme " + einnahme + ", Kosten " + kosten);
		}
	}
	this.Melde("fertig");
	while (true) this.Sleep(1000);
}
'''


def gelaende_lesen():
    """Liest Ecken-Stufen und Wasserfelder aus den erzeugten Kartendateien zurueck."""
    grau = np.array(karte.Image.open(karte.AUSGABE / f"{karte.NAME}.png")).astype(int)
    stufen = np.where(grau > 0, 1 + (grau - 1) * karte.STUFEN // 255, 0)
    eck = np.stack([stufen[:-1, :-1], stufen[:-1, 1:], stufen[1:, :-1], stufen[1:, 1:]])
    wasser = np.zeros(stufen.shape, dtype=bool)
    wasser[:-1, :-1] = eck.max(axis=0) == 0
    for z1, s1, z2, s2 in json.loads((karte.AUSGABE / f"{karte.NAME}_gewaesser.json").read_text()):
        wasser[z1:z2 + 1, s1:s2 + 1] = True
    return stufen, wasser


def bergauf(stufen, feld):
    """(0, 0) fuer ebene Felder, die Richtung bergauf fuer geneigte, sonst None."""
    a, b, c, d = (int(stufen[e]) for e in gewaesser.ecken(feld))
    if a == b == c == d:
        return 0, 0
    if a == b and c == d and abs(a - c) == 1:
        return (1 if c > a else -1), 0
    if a == c and b == d and abs(a - b) == 1:
        return 0, (1 if b > a else -1)
    return None


def weg_suchen(stufen, wasser, start, ziel, gesperrt=(), umkreis=None):
    """Kuerzester Wasserweg; Gefaelle nur in gerader Linie, wie durch eine Schleuse.

    gesperrt: Felder, die ein Bauwerk belegt. umkreis: nur so weit um den Start suchen.
    """
    from collections import deque
    vor, reihe = {start: None}, deque([start])
    while reihe:
        f = reihe.popleft()
        if f == ziel:
            weg = []
            while f:
                weg.append(f)
                f = vor[f]
            return weg[::-1]
        hier = bergauf(stufen, f)
        for a, b in gewaesser.RICHTUNGEN:
            n = (f[0] + a, f[1] + b)
            if n in vor or not wasser[n] or n in gesperrt \
                    or (umkreis and max(abs(n[0] - start[0]), abs(n[1] - start[1])) > umkreis):
                continue
            dort = bergauf(stufen, n)
            if dort is None or (hier != (0, 0) and (a, b) not in (hier, (-hier[0], -hier[1]))) \
                    or (dort != (0, 0) and (a, b) not in (dort, (-dort[0], -dort[1]))):
                continue
            vor[n] = f
            reihe.append(n)
    return None


def feld_von(ort):
    """Rechnet Breite und Laenge in ein Kartenfeld um."""
    x, y = karte.NACH_KARTE.transform(ort[1], ort[0])
    return int((karte.OBEN - y) / karte.FELD_M), int((x - karte.LINKS) / karte.FELD_M)


def daten_schreiben(ziel, orte):
    """Bestimmt Schleusen, Hafen- und Depotplaetze entlang der Strecke."""
    stufen, wasser = gelaende_lesen()
    eben = [tuple(map(int, f)) for f in np.argwhere(wasser) if bergauf(stufen, f) == (0, 0)]
    punkte = [min(eben, key=lambda f, o=feld_von(o): (f[0] - o[0]) ** 2 + (f[1] - o[1]) ** 2) for o in orte.values()]
    weg, laengen = [], []
    for a, b in zip(punkte, punkte[1:]):
        teil = weg_suchen(stufen, wasser, a, b)
        if teil is None:
            raise SystemExit(f"Kein Wasserweg zwischen {a} und {b}")
        laengen.append(len(teil))
        weg += teil
    schleusen = list(dict.fromkeys(f for f in weg if bergauf(stufen, f) != (0, 0)))
    tabu = {(f[0] + i, f[1] + j) for f in schleusen for i in range(-3, 4) for j in range(-3, 4)}
    stelle = {f: i for i, f in enumerate(weg)}

    andere_schleusen = {f for f in map(tuple, np.argwhere(wasser).tolist())
                        if bergauf(stufen, f) != (0, 0)} - set(schleusen)

    def durchfahrt_frei(i, *belegt):
        """Kommt ein Schiff an der Wegstelle i noch an den belegten Feldern vorbei?

        Umwege ueber Seitenarme zaehlen nicht, wenn dort Schleusen noetig waeren.
        """
        davor = next((f for f in reversed(weg[:max(i - 8, 1)]) if f not in belegt), None)
        danach = next((f for f in weg[i + 8:] or weg[-1:] if f not in belegt), None)
        return davor and danach and weg_suchen(stufen, wasser, davor, danach, {*belegt, *andere_schleusen}, 30) is not None

    zeilen = ["SCHLEUSEN <- [" + ", ".join(f"[{z}, {s}]" for z, s in schleusen) + "];",
              "WEG <- [" + ", ".join(f"[{z}, {s}]" for z, s in weg) + "];", "ORTE <- ["]
    for name, p in zip(orte, punkte):
        nah = sorted((f for f in set(weg) if abs(f[0] - p[0]) + abs(f[1] - p[1]) < 90 and f not in tabu),
                     key=lambda f: abs(f[0] - p[0]) + abs(f[1] - p[1]))
        haefen, depots, sperrend = {}, [], set()
        for f in nah:
            for a in range(-2, 3):
                for b in range(-2, 3):
                    w = (f[0] + a, f[1] + b)
                    if w in tabu or not wasser[w] or bergauf(stufen, w) != (0, 0):
                        continue
                    for dz, ds in gewaesser.RICHTUNGEN:
                        land, dahinter = (w[0] + dz, w[1] + ds), (w[0] - dz, w[1] - ds)
                        hang = bergauf(stufen, land)
                        if not wasser[land] and hang in ((0, 0), (dz, ds)) and wasser[dahinter] \
                                and bergauf(stufen, dahinter) == (0, 0):
                            if hang == (0, 0) and any(
                                    wasser[z, s] for ecke in ((land[0] + (dz > 0), land[1] + (ds > 0)),
                                                              (land[0] + (dz >= 0), land[1] + (ds >= 0)))
                                    for z in (ecke[0] - 1, ecke[0]) for s in (ecke[1] - 1, ecke[1])):
                                continue        # Anheben wuerde ein Flussfeld zerstoeren.
                            if not durchfahrt_frei(stelle[f], w):
                                sperrend.add(land)
                                continue
                            haefen[land] = 0 if hang != (0, 0) else ANHEBEN[dz, ds]
            for dz, ds in ((0, 1), (1, 0)):
                n = (f[0] + dz, f[1] + ds)
                if wasser[n] and bergauf(stufen, n) == (0, 0) and abs(f[0] - p[0]) + abs(f[1] - p[1]) > 4 \
                        and len(depots) < 60 and durchfahrt_frei(stelle[f], f, n):
                    depots.append((*f, *n))
        if not haefen:      # Nur ein Feld breit: Becken neben dem Fluss graben, Hafen dahinter.
            for w in nah:
                for dz, ds in gewaesser.RICHTUNGEN:
                    becken, land = (w[0] + dz, w[1] + ds), (w[0] + 2 * dz, w[1] + 2 * ds)
                    if bergauf(stufen, w) != (0, 0) or wasser[becken] or bergauf(stufen, becken) != (0, 0) or wasser[land]:
                        continue
                    hang = bergauf(stufen, land)
                    if hang in ((0, 0), (dz, ds)):
                        haefen[land] = (0 if hang != (0, 0) else ANHEBEN[dz, ds], *becken)
        else:
            haefen = {h: (hebung,) for h, hebung in haefen.items()}
        if not depots:      # Ebenso das Depot: Stichkanal quer zum Fluss.
            for w in nah:
                for dz, ds in gewaesser.RICHTUNGEN:
                    k1, k2 = (w[0] + dz, w[1] + ds), (w[0] + 2 * dz, w[1] + 2 * ds)
                    if bergauf(stufen, w) == (0, 0) and all(not wasser[k] and bergauf(stufen, k) == (0, 0) for k in (k1, k2)) \
                            and abs(w[0] - p[0]) + abs(w[1] - p[1]) > 4:
                        depots.append((*k1, *k2, 1))
            depots = depots[:200]
        # Natuerliche Haenge bevorzugen, solange sie nicht mehr als 15 Felder weiter weg liegen.
        plaetze = sorted(([*h, *rest] for h, rest in haefen.items()),
                         key=lambda h: abs(h[0] - p[0]) + abs(h[1] - p[1]) + 15 * (h[2] != 0))
        natur = sum(h[2] == 0 for h in plaetze)
        print(f"  {name}: Feld {p}, {natur} moegliche Hafenplaetze ohne Erdarbeiten, "
              f"{len(plaetze) - natur} mit angehobenem Ufer, {len(sperrend)} wuerden den Fluss sperren")
        zeilen.append(f'\t{{ name = "{name}", haefen = {plaetze[:300]}, '
                      f'depots = {[list(d) for d in depots]} }},')
    zeilen.append("];")
    (ziel / "daten.nut").write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    print(f"  Strecke {sum(laengen)} Felder {laengen}, {len(schleusen)} Schleusen")


def ordner_anlegen(name, szenario, ki_name, preise=None):
    """Legt einen Testordner mit einer Kopie des Szenarios und einer Test-KI an.

    preise: Region, deren Szenario mit der Preis-Erweiterung genommen wird (siehe tools/preise/preise_einsetzen.py).
    """
    arbeit = karte.CACHE / (name + "_preise" if preise else name)
    shutil.rmtree(arbeit, ignore_errors=True)
    ki = arbeit / "ai" / "test"
    ki.mkdir(parents=True)
    (arbeit / "scripts").mkdir()
    (arbeit / "scripts" / "game_start.scr").write_text(f"start_ai {ki_name}\n")
    (arbeit / "openttd.cfg").write_text("[network]\nparticipate_survey = no\n[gui]\nautosave_interval = 0\n")
    if preise:
        quelle = karte.CACHE / f"preise_{preise}"
        if not (quelle / "preise.json").exists():
            raise SystemExit(f"Zuerst preise_einsetzen.py {preise} aufrufen")
        shutil.copytree(quelle / "newgrf", arbeit / "newgrf")
        shutil.copy(quelle / "karte.scn", arbeit / "karte.scn")
    else:
        shutil.copy(karte.AUSGABE / f"{szenario}.scn", arbeit / "karte.scn")
    return arbeit, ki


def spiel_starten(arbeit, ticks, pannen=0, viel_geld=False, meldungen="script=4", werte=(), skript=None):
    """Startet das Spiel ohne Fenster und zeigt die Meldungen der Test-KI, bis sie fertig ist.

    werte: weitere Zuweisungen im Spiel, zum Beispiel "_cheats.station_rating.value = true".
    skript: gdb-Skript, das vor dem Weiterlaufen geladen wird.
    """
    # Beide Werte setzen: Die Einstellung allein wirkt erst bei der naechsten Preisberechnung.
    kredit = ["-ex", "set var _settings_game.difficulty.max_loan = 500000000",
              "-ex", "set var _economy.max_loan.m_value = 500000000"] if viel_geld else []
    befehl = ["gdb", "-q", "-batch", "-ex", "set debuginfod enabled off", "-ex", "break StateGameLoop if (int)_game_mode == 1",
              "-ex", "run", *kredit, *(t for w in werte for t in ("-ex", f"set var {w}")),
              "-ex", f"set var _settings_game.difficulty.vehicle_breakdowns = {pannen}", "-ex", "disable 1",
              *(["-ex", f"source {skript}"] if skript else []), "-ex", "continue",
              "--args", "./openttd", "-c", str(arbeit / "openttd.cfg"), "-v", f"null:ticks={ticks}", "-s", "null", "-m", "null",
              "-b", "null", "-d", meldungen, "-g", str(arbeit / "karte.scn")]
    if pathlib.Path("/.flatpak-info").exists():
        befehl = ["flatpak-spawn", "--host", "--watch-bus", f"--directory={karte.ORDNER.parents[1] / 'build'}"] + befehl
    start = time.time()
    with open(arbeit / "log.txt", "w", encoding="utf-8") as log:
        prozess = subprocess.Popen(befehl, cwd=karte.ORDNER.parents[1] / "build", stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True, errors="replace")
        for zeile in prozess.stdout:
            log.write(zeile)
            treffer = re.search(r"@(.*)", zeile)
            if treffer and not treffer[1].startswith("ort "):
                print(f"  {time.time() - start:5.0f} s  {treffer[1]}", flush=True)
            if treffer and treffer[1].startswith("fertig"):
                prozess.terminate()
                break
        prozess.wait()



def main():
    region, fluss = sys.argv[1:3]
    ticks = int(sys.argv[3]) if len(sys.argv) > 3 else 400_000
    karte.region_setzen(region)
    arbeit, ki = ordner_anlegen(f"schiffstest_{region}_{fluss}", region, "Schiffstest")
    (ki / "info.nut").write_text(INFO)
    (ki / "main.nut").write_text(HAUPT)
    print(f"{region}, {fluss}")
    daten_schreiben(ki, STRECKEN[region, fluss])

    # Die Schiffe verdienen kaum etwas; ohne Zusatzgeld ist die Testfirma vor der Ankunft pleite.
    spiel_starten(arbeit, ticks, viel_geld=True)

if __name__ == "__main__":
    main()
