#!/usr/bin/env python3
"""Prueft die Liefervertraege im Spiel: Angebote, Zahlungen, Ende, Speichern und Laden.

Aufruf: liefervertragstest.py [braunschweig|nordsee|steiermark]; braucht ausgabe/<Region>_industrie.scn.
Die Test-KI aus liefertest.py baut die erste Lieferkette der Region. Eine Kopie des Skripts nimmt fuer jede Firma einen Vertrag
ueber MENGE je Jahr mit dem Zielwerk dieser Kette an. Nach der ersten Jahrespraemie speichert das Spiel, ein zweiter Lauf laedt
den Stand und muss den Vertrag zu Ende fuehren.
"""

import re
import shutil
import sys

import erzeuge_karte as karte
import liefertest
import schiffstest
import skript_einsetzen

MENGE = 150
PRAEMIE = 3000
# Haengt an der Kopie des Skripts und ersetzt einzelne Funktionen.
ZUSATZ = '''
Logistikspiel.PruefenOriginal <- Logistikspiel.AngebotePruefen;
function Logistikspiel::AngebotePruefen(firma)
{
	this.PruefenOriginal(firma);
	local daten = this.firmen[firma];
	foreach (a in daten.angebote) if (a != null) {
		GSLog.Info("@Angebot " + a.art + ": " + GSIndustry.GetName(a.ziel) + ", " + GSCargo.GetCargoLabel(a.fracht) + ", " + a.menge
				+ " aus " + GSIndustry.GetName(a.quelle) + ", " + a.weg + " Felder, Praemie " + a.praemie);
	}
	if (daten.vertraege.len() > 0 || "test" in daten || daten.angebote[1] == null) return; // Im ersten Monat gibt es noch keine Foerderung.
	daten.test <- true;
	/* Vertraege mit allen Werken fuer die Fracht der Kette, beliefert wird nur eines. */
	foreach (fracht, _ in GSCargoList()) {
		if (GSCargo.GetCargoLabel(fracht) != FRACHT) continue;
		foreach (ziel, _ in GSIndustryList_CargoAccepting(fracht)) {
			daten.angebote[0] = { art = 0, ziel = ziel, fracht = fracht, quelle = daten.angebote[1].quelle, weg = 1, menge = TEST_MENGE, praemie = TEST_PRAEMIE };
			if (daten.vertraege.len() < HOECHSTENS) this.Annehmen(firma, 0);
			else { daten.vertraege.append(clone daten.vertraege[0]); daten.vertraege.top().ziel = ziel; daten.vertraege.top().anzeige = -1; }
		}
	}
	this.Annehmen(firma, 1);
	GSLog.Info("@Vertraege " + daten.vertraege.len());
}

function Logistikspiel::Zahlen(firma, v, betrag)
{
	local seiten = 0;
	foreach (_, __ in GSStoryPageList(firma)) seiten++;
	GSLog.Info("@Seiten " + seiten + (this.seiten[firma].plaetze[0] == null ? ", Angebote fehlen" : ""));
	local vorher = GSCompany.GetBankBalance(firma);
	GSCompany.ChangeBankBalance(firma, betrag, GSCompany.EXPENSES_OTHER, GSIndustry.GetLocation(v.ziel));
	GSLog.Info("@Zahlung " + betrag + ", auf dem Konto " + (GSCompany.GetBankBalance(firma) - vorher) + ", Jahr " + v.jahr + ", erfuellt " + v.erfuellt + ", geliefert " + v.geliefert);
	if (v.jahr == 1 && v.bezahlt) GSGoal.Question(9, firma, GSText(GSText.STR_FRAGE_VOLL), GSGoal.QT_INFORMATION, GSGoal.BUTTON_OK);
}

Logistikspiel.BeendenOriginal <- Logistikspiel.Beenden;
function Logistikspiel::Beenden(firma, v)
{
	GSLog.Info("@Ende: erfuellt " + v.erfuellt + " in Jahr " + v.jahr);
	this.BeendenOriginal(firma, v);
}

function Logistikspiel::Load(version, daten)
{
	this.firmen = daten.firmen;
	this.staedte.Load(daten.staedte);
	foreach (firma, d in this.firmen) foreach (v in d.vertraege) {
		if (v.beginn != 0) GSLog.Info("@Geladen: Jahr " + v.jahr + ", erfuellt " + v.erfuellt + ", geliefert " + v.geliefert);
	}
}
'''
# Speichert einmal, wenn das Skript die Frage stellt, und laesst das Spiel weiterlaufen.
SPEICHERN = """tbreak ScriptGoal::Question if uniqueid == 9
commands
silent
set var _switch_mode = SwitchMode::SaveGame
printf "@gespeichert\\n"
continue
end
"""


def auswerten(log):
    """Gibt Fehler aus einem Log zurueck."""
    return [z.strip() for z in log.splitlines() if re.search(r"\[script:0\]|\[squirrel\]|SIG(SEGV|ABRT)", z)]


def main():
    region = sys.argv[1] if len(sys.argv) > 1 else "braunschweig"
    karte.region_setzen(region)
    kette = liefertest.KETTEN_REGION[region][0]
    vorbereitung, szenario = skript_einsetzen.testkopie(
        karte.AUSGABE / f"{region}_industrie.scn", karte.CACHE / f"liefervertrag_{region}",
        f'FRACHT <- "{kette[1]}";\nTEST_MENGE <- {MENGE};\nTEST_PRAEMIE <- {PRAEMIE};\n{ZUSATZ}')
    ordner = []

    def vor_start(arbeit):
        ordner.append(arbeit)
        shutil.copy(szenario, arbeit / "karte.scn")
        shutil.copytree(vorbereitung, arbeit / "game" / "test")
        (arbeit / "speichern.gdb").write_text(SPEICHERN)
        skripte.append(arbeit / "speichern.gdb")

    skripte = []
    liefertest.JAHRE = 4
    sys.argv = [sys.argv[0], region, "--nur", kette[0]]
    # Der Pfad steht erst in vor_start fest, deshalb liest gdb ihn aus dem Ordner des Tests.
    liefertest.main("liefervertrag_spiel", vor_start, skript=karte.CACHE / f"liefervertrag_spiel_{region}_{kette[0]}" / "speichern.gdb")
    arbeit = ordner[0]
    erster = (arbeit / "log.txt").read_text(encoding="utf-8", errors="replace")
    shutil.copy(arbeit / "log.txt", arbeit / "log1.txt")
    # Die Lkw fahren von selbst weiter, die Test-KI soll nichts mehr bauen und keine zweite starten.
    (arbeit / "scripts" / "game_start.scr").write_text("")
    (arbeit / "ai" / "test" / "main.nut").write_text('class Liefertest extends AIController { function Start() { this.Sleep(74 * 1000); AILog.Info("@fertig"); while (true) this.Sleep(1000); } }')
    print("Aus dem gespeicherten Stand weiter:")
    schiffstest.spiel_starten(arbeit, 74 * 366 * 3)
    zweiter = (arbeit / "log.txt").read_text(encoding="utf-8", errors="replace")

    probleme = auswerten(erster) + auswerten(zweiter)
    soll = [PRAEMIE // 2, PRAEMIE, PRAEMIE, PRAEMIE, 3 * PRAEMIE]
    zahlungen = [int(z) for z in re.findall(r"@Zahlung (\d+)", erster)]
    if zahlungen != soll:
        probleme.append(f"Zahlungen {zahlungen} statt {soll}")
    nach_laden = [int(z) for z in re.findall(r"@Zahlung (\d+)", zweiter)]
    if nach_laden != soll[2:]:
        probleme.append(f"Zahlungen nach dem Laden {nach_laden} statt {soll[2:]}")
    if "Angebote fehlen" in erster + zweiter:
        probleme.append("Angebote stehen nicht in der Chronik")
    if set(re.findall(r"@Seiten (\d+)", erster + zweiter)) != {"4" if region == "braunschweig" else "3"}:  # Grossprojekte gibt es nur dort.
        probleme.append("Falsche Zahl von Seiten in der Chronik")
    if "@Geladen: Jahr 1, erfuellt 1" not in zweiter:
        probleme.append("Vertrag nicht geladen")
    print("\n".join(probleme) if probleme else "bestanden")
    raise SystemExit(bool(probleme))


if __name__ == "__main__":
    main()
