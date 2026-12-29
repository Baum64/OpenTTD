#!/usr/bin/env python3
"""Prueft die automatische Wartung ohne Depotauftrag im echten Spiel.

Aufruf: wartungstest.py [braunschweig|niedersachsen|deutschland]; braucht ausgabe/<Region>_industrie.scn.

Eine Test-KI baut eine gerade Strasse und daneben ein Gleis. Bus und Zug pendeln zwischen zwei Stationen, das einzige Depot
liegt 60 Felder davor, also ausserhalb der 20 Felder, in denen das Spiel jederzeit sucht. In der openttd.cfg steht
das Wartungsintervall in Tagen (150). Geprueft wird: Die Firma bekommt Minuten, beide Fahrzeuge werden rechtzeitig gewartet.
Zweiter Lauf mit einem Intervall von einer Minute, also kuerzer als eine Fahrt: Sie muessen trotzdem ankommen.
"""

import concurrent.futures
import os
import re
import subprocess
import sys

import erzeuge_karte as karte
import liefertest
import schiffstest

BUILD = karte.ORDNER.parents[1] / "build"
INFO = schiffstest.INFO.replace("Schiffstest", "Wartungstest").replace("SCHT", "WART") \
    .replace("die Schiffbarkeit der Fluesse", "die Wartung")
HAUPT = '''require("daten.nut");
class Wartungstest extends AIController { function Start(); }

function Wartungstest::Start()
{
	this.Sleep(5);
	AICompany.SetLoanAmount(AICompany.GetMaxLoanAmount());
	AIRoad.SetCurrentRoadType(AIRoad.ROADTYPE_ROAD);
	AIRail.SetCurrentRailType(0);
	/* Flacher Baustreifen, 0 bis 125: Depot bei 0, Stationen bei 62 und 122. */
	local f = function(i, j) { return AIMap.GetTileIndex(ORT[0] + i, ORT[1] + j); };
	local neu = AIStation.STATION_NEW, ok = true;
	/* Kopfhaltestellen neben der Strasse, sonst wendet der Bus am Strassenende im Depot und wird nebenbei gewartet. */
	ok = AIRoad.BuildRoadDepot(f(0, 0), f(1, 0)) && ok;
	ok = AIRoad.BuildRoad(f(0, 0), f(125, 0)) && ok;
	foreach (s in [62, 122]) ok = AIRoad.BuildRoad(f(s, 0), f(s, 1)) && AIRoad.BuildRoadStation(f(s, 1), f(s, 0), AIRoad.ROADVEHTYPE_BUS, neu) && ok;
	ok = AIRail.BuildRailDepot(f(0, 3), f(1, 3)) && ok;
	foreach (s in [62, 122]) ok = AIRail.BuildRailStation(f(s, 3), AIRail.RAILTRACK_NE_SW, 1, 3, neu) && ok;
	ok = AIRail.BuildRail(f(0, 3), f(1, 3), f(62, 3)) && ok;
	ok = AIRail.BuildRail(f(64, 3), f(65, 3), f(122, 3)) && ok;
	if (!ok) AILog.Info("@FEHLER Bau: " + AIError.GetLastErrorString());
	local typen = AIEngineList(AIVehicle.VT_ROAD);
	typen.Valuate(AIEngine.GetCargoType);
	typen.KeepValue(0);
	typen.Valuate(AIEngine.CanRunOnRoad, AIRoad.ROADTYPE_ROAD);
	typen.KeepValue(1);
	local bus = AIVehicle.BuildVehicle(f(0, 0), typen.Begin());
	typen = AIEngineList(AIVehicle.VT_RAIL);
	typen.Valuate(AIEngine.IsWagon);
	typen.KeepValue(0);
	typen.Valuate(AIEngine.IsBuildable);
	typen.KeepValue(1);
	typen.Valuate(AIEngine.HasPowerOnRail, 0);
	typen.KeepValue(1);
	typen.Valuate(AIEngine.GetPrice);
	typen.Sort(AIList.SORT_BY_VALUE, true);
	local lok = AIVehicle.BuildVehicle(f(0, 3), typen.Begin());
	foreach (v in [bus, lok]) if (!AIVehicle.IsValidVehicle(v)) AILog.Info("@FEHLER Kauf " + v + ": " + AIError.GetLastErrorString() + ", Geld " + AICompany.GetBankBalance(AICompany.COMPANY_SELF));
	local flotte = [["Bus", bus, 1], ["Zug", lok, 3]];
	foreach (v in flotte) {
		foreach (s in [62, 122]) if (!AIOrder.AppendOrder(v[1], f(s, v[2]), AIOrder.OF_NONE)) AILog.Info("@FEHLER Auftrag " + v[0]);
		if (!AIVehicle.StartStopVehicle(v[1])) AILog.Info("@FEHLER Start " + v[0] + ": " + AIError.GetLastErrorString());
	}
	while (true) this.Sleep(1000);
}
'''
MESSEN = '''
import gdb, os
def zahl(w):
    while w.type.strip_typedefs().code == gdb.TYPE_CODE_STRUCT:
        f = w.type.strip_typedefs().fields()
        w = w[([x for x in f if not x.is_base_class and hasattr(x, "bitpos")] or f)[0]]
    return int(w)
def pool(name):
    p = gdb.parse_and_eval(name)
    s = p["data"]["_M_impl"]["_M_start"]
    return [s[i].dereference() for i in range(int(p["first_unused"])) if int(s[i].cast(gdb.lookup_type("unsigned long")))]
def fahrzeuge():
    return [v for v in pool("_vehicle_pool") if zahl(v["type"]) in (0, 1) and int(v["orders"].cast(gdb.lookup_type("unsigned long")))]
def laufen(tage):
    b = gdb.Breakpoint("StateGameLoop", internal=True)
    b.ignore_count = 74 * tage
    gdb.execute("continue")
    b.delete()
for befehl in ("set pagination off", "set confirm off", "set debuginfod enabled off",
               "break StateGameLoop if (int)_game_mode == 1", "run", "disable 1",
               "set var _settings_game.difficulty.vehicle_breakdowns = 1"):
    gdb.execute(befehl)
laufen(20)
for c in pool("_company_pool"):
    v = c["settings"]["vehicle"]
    print("@firma", *(int(v["servint_" + n]) for n in ("trains", "roadveh", "aircraft", "ships")), flush=True)
kurz = int(os.environ["INTERVALL"])
if kurz:
    for v in fahrzeuge():
        gdb.execute(f"set var ((BaseConsist *)(Vehicle *){int(v.address)})->service_interval = {kurz}")
hoechstens, stand = {}, {}  # stand: letzter Halt, faehrt zum Depot, Zahl der Halte, Zahl der Depotfahrten
for _ in range(120):  # alle 10 Tage nachsehen, reicht fuer gut drei Jahre
    laufen(10)
    heute = zahl(gdb.parse_and_eval("TimerGameEconomy::date"))
    for v in fahrzeuge():
        art = "Bus" if zahl(v["type"]) == 1 else "Zug"
        halt, depot = zahl(v["last_station_visited"]), zahl(v["current_order"]["type"]) & 15 == 2
        alt = stand.setdefault(art, [halt, depot, 0, 0])
        alt[2] += halt != alt[0]
        alt[3] += depot and not alt[1]
        alt[:2] = halt, depot
        hoechstens[art] = max(hoechstens.get(art, 0), heute - zahl(v["date_of_last_service"]))
for v in fahrzeuge():
    art = "Bus" if zahl(v["type"]) == 1 else "Zug"
    print("@wartung", art, zahl(v["service_interval"]), hoechstens[art], int(v["reliability"]) * 100 >> 16, *stand[art][2:], flush=True)
gdb.execute("kill")
'''


def bauplatz(region):
    """Sucht einen ebenen, freien Streifen von 128 mal 6 Feldern."""
    arbeit, _ = schiffstest.ordner_anlegen(f"wartungstest_{region}", f"{region}_industrie", "Wartungstest")
    (arbeit / "lesen.cfg").write_text("[network]\nparticipate_survey = no\n")
    k = liefertest.karte_lesen(arbeit)
    for y in range(20, k.hoehe - 20):
        laenge = 0
        for x in range(20, k.breite - 20):
            hoehe = k.ecken(x, y)[0]
            gut = all(k.bauplatz(x, y + j) and k.ecken(x, y + j)[0] == hoehe for j in range(6))
            laenge = laenge + 1 if gut else 0
            if laenge == 128:
                return x - 126, y + 1
    raise SystemExit("Kein ebener Bauplatz gefunden")


def lauf(region, ort, intervall):
    arbeit, ki = schiffstest.ordner_anlegen(f"wartungstest_{region}_{intervall}", f"{region}_industrie", "Wartungstest")
    (ki / "info.nut").write_text(INFO)
    (ki / "main.nut").write_text(HAUPT)
    (ki / "daten.nut").write_text(f"ORT <- {list(ort)};\n")
    with open(arbeit / "openttd.cfg", "a", encoding="utf-8") as cfg:
        cfg.write("[company]\nservint_trains = 150\nservint_roadveh = 150\nservint_aircraft = 100\nservint_ships = 360\n")
    (arbeit / "messen.py").write_text(MESSEN)
    host = ["flatpak-spawn", "--host", f"--directory={BUILD}"] if os.path.exists("/.flatpak-info") else []
    aus = subprocess.run([*host, "env", f"INTERVALL={intervall}", "timeout", "110", "gdb", "-q", "-batch", "-x", str(arbeit / "messen.py"),
                          "--args", "./openttd", "-c", str(arbeit / "openttd.cfg"), "-v", "null:ticks=10000000", "-s", "null",
                          "-m", "null", "-b", "null", "-d", "script=4", "-g", str(arbeit / "karte.scn")],
                         cwd=BUILD, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", check=False).stdout
    (arbeit / "log.txt").write_text(aus, encoding="utf-8")
    fehler = re.findall(r"@FEHLER.*", aus)
    firmen = re.findall(r"@firma (.*)", aus)
    print(f"Intervall {intervall or 'ab Werk'}: Firmen (Zug, Strasse, Flugzeug, Schiff): {firmen}")
    if not firmen or any(f != "5 5 3 12" for f in firmen):
        fehler.append("falsches Intervall")
    werte = re.findall(r"@wartung (\w+) (\d+) (\d+) (\d+) (\d+) (\d+)", aus)
    if len(werte) != 2:
        fehler.append(f"Fahrzeuge fehlen, siehe {arbeit / 'log.txt'}")
    for art, soll, tage, zuverlaessig, halte, depot in werte:
        print(f"  {art}: Intervall {soll} Minuten, hoechstens {tage} Tage ohne Wartung, Zuverlaessigkeit {zuverlaessig} %, "
              f"{halte} Halte, {depot} Fahrten zum Depot")
        # Eine Fahrt bis zum naechsten Halt und der Weg zum Depot kommen zum Intervall dazu.
        if int(tage) > int(soll) * 30 + 150:
            fehler.append(f"{art} nicht rechtzeitig gewartet")
        if int(halte) < 10:
            fehler.append(f"{art} kommt nicht an")
        if int(depot) < 3:
            fehler.append(f"{art} faehrt nicht zum entfernten Depot")
    return fehler


def main():
    region = sys.argv[1] if len(sys.argv) > 1 else "braunschweig"
    karte.region_setzen(region)
    ort = bauplatz(region)
    with concurrent.futures.ThreadPoolExecutor(2) as gleichzeitig:
        fehler = sum(gleichzeitig.map(lambda i: lauf(region, ort, i), (0, 1)), [])
    print("NICHT bestanden: " + "; ".join(fehler) if fehler else "bestanden")
    sys.exit(bool(fehler))


if __name__ == "__main__":
    main()
