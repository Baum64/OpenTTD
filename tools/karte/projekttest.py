#!/usr/bin/env python3
"""Prueft die Grossprojekte im Spiel: Etappen, Zahlungen, Ansehen, Speichern und Laden.

Aufruf: projekttest.py autobahn|strasse|schiff
autobahn  Lkw der Test-KI aus liefertest.py fahren Stahl ueber eine Autobahn (Braunschweig). Die Etappe muss erreicht werden.
strasse   Dasselbe auf normaler Strasse. Die Etappe darf nicht erreicht werden.
schiff    Kohleschiffe aus schiffsgewinntest.py (Nordsee): erst die Strecke, dann MENGE t ausladen. Nach der ersten Etappe speichert
          das Spiel, ein zweiter Lauf laedt den Stand und muss die zweite schaffen.
Eine Kopie des Skripts bekommt dafuer ein Testprojekt zwischen den Staedten, die den Stationen am naechsten liegen.
"""

import argparse
import re
import shutil
import sys

import erzeuge_karte as karte
import liefertest
import schiffsgewinntest
import schiffstest
import skript_einsetzen
from liefervertragstest import SPEICHERN, auswerten

MENGE = 300
PRAEMIEN = (30000, 50000)
ZUSATZ = '''
PROJEKT_UMKREIS = 40; // Die Stationen der Test-KI liegen an den Werken, nicht in den Staedten.
PROJEKTE = [{ name = "STR_PROJEKT_KANAL", text = "STR_PROJEKT_KANAL_TEXT", orte = ["Hamburg", "Hamburg"], etappen = [ETAPPEN] }];

Projekte.BeobachtenOriginal <- Projekte.Beobachten;
Projekte.bereit <- false;
function Projekte::Beobachten()
{
	if (!this.bereit && this.stand[0].fertig == 0) {
		foreach (v, _ in GSVehicleList()) {
			if (GSOrder.GetOrderCount(v) < 2) continue;
			local orte = [];
			for (local i = 0; i < 2; i++) orte.append(GSTile.GetClosestTown(GSOrder.GetOrderDestination(v, i)));
			if (orte[0] == orte[1]) continue;
			this.stand[0].orte = orte;
			this.bereit = true;
			this.Klick(GSVehicle.GetOwner(v), 0);
			GSLog.Info("@Projekt zwischen " + GSTown.GetName(orte[0]) + " und " + GSTown.GetName(orte[1]) + ", Seite " + (this.seite != -1) + ", Ziel " + (this.ziel != -1));
			break;
		}
	}
	this.BeobachtenOriginal();
}

Projekte.ErreichtOriginal <- Projekte.Erreicht;
function Projekte::Erreicht()
{
	local firma = this.firmen[0], ort = this.stand[0].orte[0], konto = GSCompany.GetBankBalance(firma), ansehen = GSTown.GetDetailedRating(ort, firma);
	foreach (v, f in this.fahrten) if (f.felder > 0) GSLog.Info("@Fahrt " + f.autobahn + " von " + f.felder + " auf der Autobahn");
	local menge = this.stand[0].menge;
	this.ErreichtOriginal();
	GSLog.Info("@Etappe " + this.stand[0].fertig + ": gezahlt " + (GSCompany.GetBankBalance(firma) - konto) + ", Ansehen " + ansehen + " auf "
			+ GSTown.GetDetailedRating(ort, firma) + ", Menge " + menge + ", laeuft noch " + (this.aktiv != -1) + ", Wachstum +" + this.DauerhaftMehr(ort));
	if (this.aktiv != -1) GSGoal.Question(9, firma, GSText(GSText.STR_FRAGE_VOLL), GSGoal.QT_INFORMATION, GSGoal.BUTTON_OK);
}

Projekte.LoadOriginal <- Projekte.Load;
function Projekte::Load(g)
{
	this.LoadOriginal(g);
	GSLog.Info("@Geladen: Projekt " + this.aktiv + ", Etappen " + this.stand[0].fertig);
}
'''


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("versuch", choices=["autobahn", "strasse", "schiff"])
    versuch = p.parse_args().versuch
    region = "nordsee" if versuch == "schiff" else "braunschweig"
    karte.region_setzen(region)
    if versuch == "schiff":
        etappen = [f"{{ art = Etappe.SCHIFF, orte = [0, 1], menge = 0, praemie = {PRAEMIEN[0]} }}",
                   f"{{ art = Etappe.FRACHT, orte = [0, 1], menge = {MENGE}, praemie = {PRAEMIEN[1]} }}"]
    else:
        etappen = [f"{{ art = Etappe.AUTOBAHN, orte = [0, 1], menge = 0, praemie = {PRAEMIEN[0]} }}"]
    skript, szenario = skript_einsetzen.testkopie(karte.AUSGABE / f"{region}_industrie.scn", karte.CACHE / f"projekt_{versuch}",
                                                  ZUSATZ.replace("ETAPPEN", ", ".join(etappen)))
    ordner = []

    def vor_start(arbeit):
        ordner.append(arbeit)
        shutil.copy(szenario, arbeit / "karte.scn")
        shutil.copytree(skript, arbeit / "game" / "test")

    if versuch == "schiff":
        arbeit, ki = schiffstest.ordner_anlegen("projekttest_schiff", f"{region}_industrie", "Gewinntest")
        vor_start(arbeit)
        (ki / "info.nut").write_text(schiffsgewinntest.INFO)
        (ki / "main.nut").write_text(schiffsgewinntest.HAUPT.replace("JAHRE", "2").replace("ABSTAND", "80"))
        (arbeit / "speichern.gdb").write_text(SPEICHERN)
        schiffstest.spiel_starten(arbeit, 74 * 366 * 4, viel_geld=True, skript=arbeit / "speichern.gdb")
    else:
        liefertest.JAHRE = 2
        sys.argv = [sys.argv[0], region, "--nur", "Stahl,Erz", *(["--autobahn"] if versuch == "autobahn" else [])]
        liefertest.main(f"projekttest_{versuch}", vor_start)
    arbeit = ordner[0]
    log = (arbeit / "log.txt").read_text(encoding="utf-8", errors="replace")
    probleme = auswerten(log)
    if "Seite true, Ziel true" not in log:
        probleme.append("Projekt hat nicht begonnen oder fehlt in Chronik und Zielliste")
    etappen = re.findall(r"@Etappe (\d): gezahlt (\d+), Ansehen (-?\d+) auf (-?\d+), Menge (\d+), laeuft noch (\w+), Wachstum \+(\d)", log)
    if versuch == "schiff":
        (arbeit / "scripts" / "game_start.scr").write_text("")
        (arbeit / "ai" / "test" / "main.nut").write_text('class Gewinntest extends AIController { function Start() { this.Sleep(74 * 700); AILog.Info("@fertig"); while (true) this.Sleep(1000); } }')
        print("Aus dem gespeicherten Stand weiter:")
        shutil.copy(arbeit / "log.txt", arbeit / "log1.txt")
        schiffstest.spiel_starten(arbeit, 74 * 366 * 3, viel_geld=True)
        zweiter = (arbeit / "log.txt").read_text(encoding="utf-8", errors="replace")
        probleme += auswerten(zweiter)
        if "@Geladen: Projekt 0, Etappen 1" not in zweiter:
            probleme.append("Projekt nicht geladen")
        danach = re.findall(r"@Etappe (\d): gezahlt (\d+).*Menge (\d+), laeuft noch (\w+), Wachstum \+(\d)", zweiter)
        if len(danach) != 1 or danach[0][0] != "2" or abs(int(danach[0][1]) - PRAEMIEN[1]) * 100 > PRAEMIEN[1] or int(danach[0][2]) < MENGE or danach[0][3:] != ("false", "3"):
            probleme.append(f"Nach dem Laden falsche Etappen: {danach}")
    soll = {"strasse": [], "autobahn": [("1", str(PRAEMIEN[0]))], "schiff": [(str(i + 1), str(b)) for i, b in enumerate(PRAEMIEN)]}[versuch]
    # Waehrend der Zahlung laufen Betriebskosten weiter, deshalb 1 % Spielraum.
    if [e[0] for e in etappen] != [e[0] for e in soll] or any(abs(int(e[1]) - int(w[1])) * 100 > int(w[1]) for e, w in zip(etappen, soll)):
        probleme.append(f"Etappen {[e[:2] for e in etappen]} statt {soll}")
    if any(int(e[3]) <= int(e[2]) and int(e[2]) < 1000 for e in etappen):
        probleme.append("Ansehen nicht gestiegen")
    if soll and etappen and etappen[-1][5:] != ("false", "3"):
        probleme.append(f"Projekt nicht richtig beendet: {etappen[-1]}")
    print("\n".join(probleme) if probleme else "bestanden")
    raise SystemExit(bool(probleme))


if __name__ == "__main__":
    main()
