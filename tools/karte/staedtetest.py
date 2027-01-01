#!/usr/bin/env python3
"""Prueft „Staedte versorgen“ im Spiel: Auf- und Abstieg, zusaetzliches Wachstum, Texte, Speichern und Laden.

Aufruf: staedtetest.py [Region] [--ohne]; braucht ausgabe/<Region>_industrie.scn.
Eine Kopie des Skripts taeuscht Lieferungen vor: Jede fuenfte Stadt bekommt nichts, die uebrigen je genug fuer Stufe 2, 3, 4 oder 5.
Nach JAHRE Jahren endet die Lieferung, danach muss jede Stadt Stufe um Stufe zurueckfallen. --ohne laesst die zusaetzlichen Haeuser
weg, zum Vergleich mit dem Wachstum ab Werk. Die echten Lieferungen prueft flugtest.py.
"""

import re
import shutil
import sys

import erzeuge_karte as karte
import schiffstest
import skript_einsetzen

JAHRE = 8
ZUSATZ = '''
TEST_MONAT <- -1;
TEST_START <- {};
function Staedte::Empfangen(stadt)
{
	local gruppe = stadt % 5;
	if (gruppe == 0 || TEST_MONAT >= 12 * JAHRE) return [0, 0, 0];
	local bedarf = this.Bedarf(stadt, gruppe + 1, 110), menge = [0, 0, 0];
	foreach (art, m in bedarf) menge[art] = m / 12 + 1;
	return menge;
}

function Melden(staedte, jahr)
{
	local stufen = [], haeuser = [0, 0, 0, 0, 0], einwohner = [0, 0, 0, 0, 0], h0 = [0, 0, 0, 0, 0], e0 = [0, 0, 0, 0, 0], langsamer = 0, ohne_laeden = 0;
	for (local i = 0; i < 5; i++) stufen.append([0, 0, 0, 0, 0]);
	foreach (stadt, _ in GSTownList()) {
		local g = stadt % 5;
		if (!(stadt in TEST_START)) TEST_START[stadt] <- [GSTown.GetHouseCount(stadt), GSTown.GetPopulation(stadt)];
		stufen[g][(stadt in staedte.daten ? staedte.daten[stadt].stufe : 1) - 1]++;
		h0[g] += TEST_START[stadt][0]; e0[g] += TEST_START[stadt][1];
		haeuser[g] += GSTown.GetHouseCount(stadt); einwohner[g] += GSTown.GetPopulation(stadt);
		if (GSTile.GetCargoAcceptance(GSTown.GetLocation(stadt), staedte.gueter, 1, 1, 5) < 8) ohne_laeden++;
	}
	for (local g = 0; g < 5; g++) {
		local text = "";
		foreach (n in stufen[g]) text += n + " ";
		GSLog.Info("@Jahr " + jahr + " Gruppe " + (g + 1) + ": Stufen " + text + "Haeuser " + h0[g] + " -> " + haeuser[g] + " (" + (haeuser[g] * 100 / h0[g] - 100) + " %), Einwohner " + e0[g] + " -> " + einwohner[g] + " (" + (einwohner[g] * 100 / e0[g] - 100) + " %)");
	}
	GSLog.Info("@Orte ohne Gueter in der Mitte: " + ohne_laeden);
}

Staedte.PruefenOriginal <- Staedte.Pruefen;
function Staedte::Pruefen()
{
	if (GSDate.GetMonth(GSDate.GetCurrentDate()) == this.monat) return;
	TEST_MONAT++;
	local ticks = GSController.GetTick();
	this.PruefenOriginal();
	if (TEST_MONAT < 3) GSLog.Info("@Monat " + TEST_MONAT + ": " + (GSController.GetTick() - ticks) + " Ticks");
	if (TEST_MONAT % 12 == 0) Melden(this, TEST_MONAT / 12);
	if (TEST_MONAT == 12 * (JAHRE + 5)) GSLog.Info("@fertig");
}
'''


def main():
    ohne = "--ohne" in sys.argv
    namen = [a for a in sys.argv[1:] if not a.startswith("--")]
    region = namen[0] if namen else "braunschweig"
    karte.region_setzen(region)
    name = f"staedte_{region}" + ("_ohne" if ohne else "")
    zusatz = f"JAHRE <- {JAHRE};\n" + ("HAEUSER_JE_JAHR = [0, 0, 0, 0, 0];\n" if ohne else "") + ZUSATZ
    skript, szenario = skript_einsetzen.testkopie(karte.AUSGABE / f"{region}_industrie.scn", karte.CACHE / name, zusatz)
    arbeit, ki = schiffstest.ordner_anlegen(name + "_spiel", f"{region}_industrie", "Schiffstest")
    shutil.copy(szenario, arbeit / "karte.scn")
    shutil.copytree(skript, arbeit / "game" / "test")
    (arbeit / "scripts" / "game_start.scr").write_text("")
    print(region)
    schiffstest.spiel_starten(arbeit, 74 * 366 * (JAHRE + 7))

    log = (arbeit / "log.txt").read_text(encoding="utf-8", errors="replace")
    probleme = [z.strip() for z in log.splitlines() if re.search(r"\[script:0\]|\[squirrel\]|SIG(SEGV|ABRT)", z)]
    if "@fertig" not in log:
        probleme.append("Nicht bis zum Ende gelaufen")
    stufen = {(int(j), int(g)): [int(n) for n in s.split()] for j, g, s in re.findall(r"@Jahr (\d+) Gruppe (\d): Stufen ([\d ]+?) Haeuser", log)}
    for gruppe in range(1, 6):
        for jahr, soll in ((2, gruppe), (JAHRE, gruppe), (JAHRE + 5, 1)):
            ist = stufen.get((jahr, gruppe), [])
            if not ist or ist[soll - 1] != sum(ist):
                probleme.append(f"Jahr {jahr}, Gruppe {gruppe}: Stufen {ist}, erwartet alle auf {soll}")
    print("\n".join(probleme) if probleme else "bestanden")
    raise SystemExit(bool(probleme))


if __name__ == "__main__":
    main()
