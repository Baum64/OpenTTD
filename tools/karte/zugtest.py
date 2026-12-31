#!/usr/bin/env python3
"""Prueft im echten Spiel, ob die Lieferketten mit Zuegen laufen und sich lohnen.

Aufruf: zugtest.py [niedersachsen|deutschland|braunschweig|nordsee|steiermark] [--preise] [--nur Kette[,Kette]] [--zuglaenge Felder]
--zuglaenge laesst die Bahnsteige, wie sie sind, die Zuege duerfen laenger sein.
--preise nimmt das Szenario mit der Preis-Erweiterung aus tools/preise/preise_einsetzen.py.

Gegenstueck zu liefertest.py (Lkw). Jede Kette bekommt eine eingleisige Strecke. An beiden Enden liegen
zwei Bahnsteige mit Pfadsignalen an der Ausfahrt, dadurch koennen bis zu drei Zuege pendeln.
"""

import heapq
import math
import sys

import erzeuge_karte as karte
import liefertest
import schiffstest
from liefertest import BAEUME, FREI, RICHTUNGEN, STRASSE

# Bahnsteiglaenge in Feldern; je Feld passen zwei Wagen.
BAHNSTEIG = {"Erz": 3, "Stahl": 5, "Kohle": 3}
# Ein dritter Stahlzug brachte in Niedersachsen keinen hoeheren Gewinn.
# Regionen, deren Lkw-Ketten sich nicht fuer Zuege eignen: Fracht ohne Zugkette oder kein ebener Platz fuer einen Bahnhof.
KETTEN_ZUG = {"nordsee": [("Erz", "IORE", "Nordenham", "ArcelorMittal Bremen"), ("Kohle", "COAL", "Importhafen Wilhelmshaven", "Emden")],
              "steiermark": [("Erz", "IORE", "Trofaiach", "Leoben"), ("Kohle", "COAL", "Eibiswald", "Wildon")]}
ZUEGE = {"Erz": 1, "Stahl": 2, "Kohle": 1}
# Seite, auf der BuildSignal das "Feld davor" erwartet: das Bahnsteigfeld. Andersherum blockieren sich drei Zuege.
SIGNAL = -1

ZUG_KI = '''
/* Baut einen Schritt; auf einer Strasse kann kurz ein Lkw im Weg sein. */
function Liefertest::Bauen(k, s)
{
	for (local versuch = 0; versuch < 20; versuch++) {
		if (this.Schritt(s)) return true;
		if (AIError.GetLastError() != AIError.ERR_VEHICLE_IN_THE_WAY) break;
		this.Sleep(20);
	}
	this.Melde(k.name + " Bauschritt " + s[0] + " bei " + s[1] + "/" + s[2] + ": " + AIError.GetLastErrorString());
	return false;
}

function Liefertest::Schritt(s)
{
	local ok;
	if (s[0] == 0) {
		ok = AIRail.BuildRail(this.Feld(s[1], s[2]), this.Feld(s[3], s[4]), this.Feld(s[5], s[6]));
	} else if (s[0] == 1) {
		local a = this.Feld(s[1], s[2]), b = this.Feld(s[3], s[4]);
		local arten = AIBridgeList_Length(AIMap.DistanceManhattan(a, b) + 1);
		arten.Valuate(AIBridge.GetMaxSpeed);
		arten.Sort(AIList.SORT_BY_VALUE, false);
		ok = AIBridge.BuildBridge(AIVehicle.VT_RAIL, arten.Begin(), a, b);
	} else if (s[0] == 2) {
		ok = AIRail.BuildRailStation(this.Feld(s[1], s[2]), s[3] ? AIRail.RAILTRACK_NE_SW : AIRail.RAILTRACK_NW_SE, s[5], s[4], AIStation.STATION_NEW);
	} else if (s[0] == 5) {
		ok = AIRail.BuildSignal(this.Feld(s[1], s[2]), this.Feld(s[3], s[4]), AIRail.SIGNALTYPE_PBS_ONEWAY);
	} else if (s[0] == 3) {
		ok = AIRail.BuildSignal(this.Feld(s[1], s[2]), this.Feld(s[3], s[4]), AIRail.SIGNALTYPE_PBS);
	} else {
		ok = AIRail.BuildRailDepot(this.Feld(s[1], s[2]), this.Feld(s[3], s[4]));
	}
	return ok;
}

/* Baut die staerkste Lok und so viele Wagen, wie an den Bahnsteig passen, oder bis ZUGLAENGE. */
function Liefertest::Zug(k, fracht, depot)
{
	local loks = AIEngineList(AIVehicle.VT_RAIL), wagen = AIEngineList(AIVehicle.VT_RAIL);
	foreach (liste in [loks, wagen]) {
		liste.Valuate(AIEngine.IsBuildable);
		liste.KeepValue(1);
		liste.Valuate(AIEngine.CanRunOnRail, AIRail.GetCurrentRailType());
		liste.KeepValue(1);
		liste.Valuate(AIEngine.IsWagon);
	}
	loks.KeepValue(0);
	loks.Valuate(AIEngine.CanPullCargo, fracht);
	loks.KeepValue(1);
	loks.Valuate(AIEngine.GetPower);
	loks.Sort(AIList.SORT_BY_VALUE, false);
	wagen.KeepValue(1);
	wagen.Valuate(AIEngine.CanRefitCargo, fracht);  // OpenGFX+ Trains: wenige Wagen, umruestbar
	wagen.KeepValue(1);
	wagen.Valuate(AIEngine.GetCapacity);
	wagen.Sort(AIList.SORT_BY_VALUE, false);
	if (loks.IsEmpty() || wagen.IsEmpty()) return null;
	local zug = AIVehicle.BuildVehicle(depot, loks.Begin());
	if (!AIVehicle.IsValidVehicle(zug)) return null;
	while (true) {
		local w = AIVehicle.BuildVehicleWithRefit(depot, wagen.Begin(), fracht);
		if (!AIVehicle.IsValidVehicle(w)) return null;
		if (AIVehicle.GetLength(zug) + AIVehicle.GetLength(w) > 16 * (ZUGLAENGE ? ZUGLAENGE : k.bahnsteig)) { AIVehicle.SellVehicle(w); break; }
		if (!AIVehicle.MoveWagon(w, 0, zug, AIVehicle.GetNumWagons(zug) - 1)) return null;
	}
	this.Melde("zug " + k.name + ": " + AIEngine.GetName(loks.Begin()) + ", " + AIEngine.GetMaxSpeed(loks.Begin()) + " km/h, "
		+ (AIVehicle.GetNumWagons(zug) - 1) + " Wagen, " + AIVehicle.GetCapacity(zug, fracht) + " t");
	return zug;
}

/* Baut eine Kette mit Zuegen; liefert null, wenn etwas fehlschlaegt. */
function Liefertest::ZugKette(k)
{
	local fracht = this.Fracht(k.fracht);
	local konto = AICompany.GetBankBalance(AICompany.COMPANY_SELF), fehler = 0;
	foreach (s in k.schritte) if (!this.Bauen(k, s)) fehler++;
	local baukosten = konto - AICompany.GetBankBalance(AICompany.COMPANY_SELF);
	local radius = AIStation.GetCoverageRadius(AIStation.STATION_TRAIN);
	local von = this.Feld(k.von[0], k.von[1]), nach = this.Feld(k.nach[0], k.nach[1]), depot = this.Feld(k.depot[0], k.depot[1]);
	if (AITile.GetCargoProduction(von, fracht, k.von[2], k.von[3], radius) == 0) { fehler++; this.Melde(k.name + " Quelle nicht im Einzugsgebiet"); }
	if (AITile.GetCargoAcceptance(nach, fracht, k.nach[2], k.nach[3], radius) < 8) { fehler++; this.Melde(k.name + " Ziel nimmt die Fracht nicht an"); }
	foreach (u in k.uebergaenge) if (!AIRail.IsLevelCrossingTile(this.Feld(u[0], u[1]))) { fehler++; this.Melde(k.name + " kein Bahnuebergang bei " + u[0] + "/" + u[1]); }
	if (fehler > 0) { this.Melde("bau " + k.name + " FEHLGESCHLAGEN"); return null; }
	konto = AICompany.GetBankBalance(AICompany.COMPANY_SELF);
	local zug = this.Zug(k, fracht, depot);
	if (zug == null) { this.Melde("bau " + k.name + " kein Zug: " + AIError.GetLastErrorString()); return null; }
	this.Melde("bau " + k.name + " ok, " + k.felder + " Felder Weg, Baukosten " + baukosten + ", Preis je Zug "
		+ (konto - AICompany.GetBankBalance(AICompany.COMPANY_SELF)));
	AIOrder.AppendOrder(zug, von, (k.voll ? AIOrder.OF_FULL_LOAD : 0) | AIOrder.OF_NON_STOP_INTERMEDIATE);
	AIOrder.AppendOrder(zug, nach, AIOrder.OF_UNLOAD | AIOrder.OF_NO_LOAD | AIOrder.OF_NON_STOP_INTERMEDIATE);
	AIVehicle.StartStopVehicle(zug);
	return { name = k.name, fracht = fracht, fahrzeuge = [zug], depot = depot, station = AIStation.GetStationID(von),
		quelle = AIIndustry.GetIndustryID(this.Feld(k.quelle[0], k.quelle[1])), ziel = AIIndustry.GetIndustryID(this.Feld(k.ziel[0], k.ziel[1])),
		art = "Zuege", anfangs = k.zuege, hoechstens = k.zuege, schub = 1, schwelle = 0 };
}
'''


class Bahnhof:
    """Zwei Bahnsteige in Richtung r, der zweite um p versetzt; dahinter Signale, Weiche und ein gerades Feld."""

    def __init__(self, x, y, r, p, laenge):
        self.r, self.laenge = r, laenge

        def feld(i, j=0):
            return x + i * r[0] + j * p[0], y + i * r[1] + j * p[1]

        self.feld = feld
        self.depot = feld(-1)
        self.steige = [feld(i, j) for i in range(laenge) for j in (0, 1)]
        self.felder = {*self.steige, *(feld(i) for i in range(-1, laenge + 3)), feld(laenge, 1), feld(laenge + 1, 1)}
        self.anschluss = feld(laenge + 3)
        self.ecke = min(f[0] for f in self.steige), min(f[1] for f in self.steige)

    def schritte(self, mit_depot):
        """Baubefehle: 0 Gleis, 1 Bruecke, 2 Bahnhof, 3 Signal, 4 Depot."""
        f, n = self.feld, self.laenge
        gleise = [(f(n - 1), f(n), f(n + 1)), (f(n), f(n + 1), f(n + 2)), (f(n + 1), f(n + 2), f(n + 3)),
                  (f(n - 1, 1), f(n, 1), f(n + 1, 1)), (f(n, 1), f(n + 1, 1), f(n + 1)), (f(n + 1, 1), f(n + 1), f(n + 2))]
        return [[2, *self.ecke, int(self.r[0] != 0), n, 2], *([0, *a, *b, *c] for a, b, c in gleise),
                *([3, *f(n, j), *f(n + SIGNAL, j)] for j in (0, 1)), *([[4, *self.depot, *f(0)]] if mit_depot else [])]

    def rechteck(self):
        masse = (self.laenge, 2) if self.r[0] else (2, self.laenge)
        return f"[{self.ecke[0]}, {self.ecke[1]}, {masse[0]}, {masse[1]}]"


def bahnhoefe(k, werk, laenge, art=Bahnhof, rand=2):
    """Alle ebenen Bauplaetze hoechstens rand Felder neben dem Werk. Das Einzugsgebiet reicht 4 Felder weit."""
    _, x0, y0, w, h = werk
    weit = laenge + rand + 1
    for x in range(x0 - weit, x0 + w + weit):
        for y in range(y0 - weit, y0 + h + weit):
            if not k.bauplatz(x, y):
                continue
            for r in RICHTUNGEN:
                for p in ((r[1], r[0]), (-r[1], -r[0])):
                    b = art(x, y, r, p, laenge)
                    if any(x0 - rand <= a < x0 + w + rand and y0 - rand <= c < y0 + h + rand for a, c in b.steige) \
                            and all(k.bauplatz(*f) for f in b.felder) and k.befahrbar(*b.anschluss):
                        yield b


def uebergang(k, f, r):
    """Kann ein Gleis in Richtung r das Feld als Bahnuebergang queren?"""
    m5 = k.m5[f[1] * k.breite + f[0]]
    return k.eben(*f) and m5 == (0x5 if r[0] else 0xA)


def strecke_suchen(k, quelle, ziel, laenge, abzweige, queren):
    """Guenstigste Gleisstrecke. Ein Zustand ist Feld, Fahrtrichtung, Richtung davor (keine 90-Grad-Kurven)
    und ob die Strecke schon eine Strasse gequert hat (nur mit queren noetig).

    Mit abzweige {Feld: (Richtung zum Ziel, Restweg)} endet sie an einem vorhandenen Gleis statt an einem Bahnhof.
    """
    starts, ziele = {}, {}
    for b in bahnhoefe(k, quelle, laenge):
        starts.setdefault((b.anschluss, b.r, b.r, not queren), b)
    for b in () if abzweige else bahnhoefe(k, ziel, laenge):
        ziele.setdefault(b.anschluss, []).append(b)
    if not starts or not (ziele or abzweige):
        raise SystemExit("Kein Platz fuer einen Bahnhof")
    mx, my = (sum(z[i] for z in ziele) / max(len(ziele), 1) for i in (0, 1))

    def rest(f):
        return 0 if abzweige else max(abs(f[0] - mx) + abs(f[1] - my) - 24, 0)

    def begehbar(f, n):
        if not k.befahrbar(*f):
            return False
        return uebergang(k, f, n) if k.art(*f) == STRASSE else k.eben(*f) or k.passt(*f, n, n)

    kosten, vor = dict.fromkeys((s for s in starts if begehbar(s[0], s[1])), 0), {}
    reihe = [(rest(z[0]), 0, z) for z in kosten]
    heapq.heapify(reihe)
    while reihe:
        _, c, z = heapq.heappop(reihe)
        f, r, q, gequert = z
        if c > kosten[z]:
            continue
        rampe = z in vor and abs(f[0] - vor[z][0][0]) + abs(f[1] - vor[z][0][1]) > 1
        gerade = rampe or k.art(*f) == STRASSE

        def erlaubt(n):
            return n not in ((-r[0], -r[1]), (-q[0], -q[1])) and (n == r or not gerade) and k.passt(*f, r, n)

        for b in [None] if f in abzweige else ziele.get(f, ()) if gequert else ():
            if b and not erlaubt((-b.r[0], -b.r[1])):
                continue
            weg = [z]
            while weg[-1] in vor:
                weg.append(vor[weg[-1]])
            a, felder = starts[weg[-1]], [w[0] for w in reversed(weg)]
            bahnhof = b.felder if b else set()
            if len(set(felder)) == len(felder) and not a.felder & bahnhof and not (a.felder | bahnhof) & set(felder):
                return a, b, felder
        for n in () if f in abzweige else RICHTUNGEN:
            if not erlaubt(n):
                continue
            g = (f[0] + n[0], f[1] + n[1])
            folge = []
            if g in abzweige and gequert and abzweige[g][0] not in (n, (-n[0], -n[1]), (-r[0], -r[1])):
                folge.append((g, 1 + 0.3 * abzweige[g][1]))
            if begehbar(g, n):
                folge.append((g, 5 if k.art(*g) == STRASSE else 1.3 if k.art(*g) == BAEUME else 1))
            if n == r and not gerade and k.art(*f) in (FREI, BAEUME) and (weite := k.bruecke(*f, n)):
                folge.append(((f[0] + weite * n[0], f[1] + weite * n[1]), 8 + 2 * weite))
            for g, preis in folge:
                neu, ns = c + preis + (0.5 if n != r else 0) + (0 if k.eben(*g) else 1), (g, n, r, gequert or k.art(*g) == STRASSE)
                if neu < kosten.get(ns, math.inf):
                    kosten[ns], vor[ns] = neu, z
                    heapq.heappush(reihe, (neu + rest(g), neu, ns))
    raise SystemExit("Keine Gleisstrecke gefunden")


def abzweige_finden(k, name):
    """Gerade, ebene Gleisfelder der Kette, an denen eine zweite Strecke in Fahrtrichtung einmuenden kann."""
    alle = k.strecken[name][1]
    ergebnis = {}
    for i in range(1, len(alle) - 2):
        schritte = {(alle[j + 1][0] - alle[j][0], alle[j + 1][1] - alle[j][1]) for j in (i - 1, i, i + 1)}
        if len(schritte) == 1 and schritte <= set(RICHTUNGEN) and k.eben(*alle[i]) and k.art(*alle[i]) in (FREI, BAEUME):
            ergebnis[alle[i]] = (schritte.pop(), len(alle) - i)
    return ergebnis


def kette_planen(k, werke, name, fracht, von, nach, *, bahnsteig=None, zuege=None, anschluss=None, queren=False, voll=True,
                 nachtrag=None):
    """Sucht die Strecke und schreibt sie als Squirrel-Tabelle.

    anschluss: Name einer Kette, in deren Gleis die Strecke einmuendet und deren Zielbahnhof sie mitbenutzt.
    nachtrag: Funktion (Karte, Stammgleis, Einmuendung), die weitere Bauschritte am Stammgleis liefert.
    queren: Die Strecke muss mindestens eine Strasse kreuzen. voll: Zuege warten auf volle Ladung.
    """
    n = bahnsteig or BAHNSTEIG[name]
    abzweige = abzweige_finden(k, anschluss) if anschluss else {}
    a, b, felder = strecke_suchen(k, werke[von], werke[nach], n, abzweige, queren)
    schritte, rest = a.schritte(True), 0
    if b:
        ende = b.feld(n + 2)
        schritte += b.schritte(False)
    else:
        b, d, rest = k.strecken[anschluss][0], *abzweige[felder[-1]]
        ende = (felder[-1][0] + d[0], felder[-1][1] + d[1])
    alle = [a.feld(n + 2), *felder, ende]
    k.strecken[name] = b, alle
    uebergaenge = [list(f) for f in felder if k.art(*f) == STRASSE]

    def sprung(i):
        return abs(alle[i][0] - alle[i + 1][0]) + abs(alle[i][1] - alle[i + 1][1]) > 1

    for i in range(1, len(alle) - 1):
        if sprung(i):
            schritte.append([1, *alle[i], *alle[i + 1]])
        elif not sprung(i - 1):
            schritte.append([0, *alle[i - 1], *alle[i], *alle[i + 1]])
    if nachtrag:
        schritte += nachtrag(k, k.strecken[anschluss][1], felder[-1])
    k.belegt |= a.felder | b.felder | set(felder)
    laenge = sum(abs(p[0] - q[0]) + abs(p[1] - q[1]) for p, q in zip(alle, alle[1:]))
    print(f"  {name}: {von} -> {nach}, {laenge} Felder ({laenge * karte.FELD_M / 1000:.0f} km), "
          f"{sum(s[0] == 1 for s in schritte)} Bruecken, {len(uebergaenge)} Bahnuebergaenge"
          + (f", dann {rest} Felder auf dem Gleis von {anschluss}" if rest else ""))
    quelle, ziel = (f"[{werke[w][1]}, {werke[w][2]}]" for w in (von, nach))
    return (f'{{ art = "Zug", name = "{name}", fracht = "{fracht}", felder = {laenge}, bahnsteig = {n}, zuege = {zuege or ZUEGE[name]}, '
            f"voll = {str(voll).lower()}, uebergaenge = {uebergaenge}, "
            f'schritte = {schritte}, '
            f"von = {a.rechteck()}, nach = {b.rechteck()}, depot = {list(a.depot)}, quelle = {quelle}, ziel = {ziel} }}")


def main():
    werte = [a for a in sys.argv[1:] if a != "--preise"]
    # Reicht der Kredit nicht fuer alle Strecken, nur einen Teil testen: --nur Kohle oder --nur Erz,Stahl
    nur = werte.pop(werte.index("--nur") + 1) if "--nur" in werte else None
    zuglaenge = werte.pop(werte.index("--zuglaenge") + 1) if "--zuglaenge" in werte else None
    werte = [a for a in werte if a not in ("--nur", "--zuglaenge")]
    region = werte[0] if werte else "niedersachsen"
    karte.region_setzen(region)
    arbeit, ki = schiffstest.ordner_anlegen("_".join(filter(None, ("zugtest", region, nur, zuglaenge))), f"{region}_industrie", "Liefertest",
                                            region if "--preise" in sys.argv else None)
    (arbeit / "lesen.cfg").write_text("[network]\nparticipate_survey = no\n")
    k = liefertest.karte_lesen(arbeit)
    ketten = [k for k in KETTEN_ZUG.get(region) or liefertest.KETTEN_REGION.get(region, liefertest.KETTEN) if nur is None or k[0] in nur.split(",")]
    werke = liefertest.werke_finden(k, ketten)
    print(region)
    tabellen = [kette_planen(k, werke, *kette) for kette in ketten if kette[0] in BAHNSTEIG]
    if not tabellen:
        raise SystemExit("Keine Kette fuer Zuege")
    (ki / "daten.nut").write_text(f"JAHRE <- {liefertest.JAHRE};\nZUGLAENGE <- {zuglaenge or 0};\nKETTEN <- [\n" + ",\n".join(tabellen) + "\n];\n", encoding="utf-8")
    (ki / "info.nut").write_text(liefertest.INFO)
    (ki / "main.nut").write_text(liefertest.HAUPT + ZUG_KI + liefertest.BEOBACHTEN)
    schiffstest.spiel_starten(arbeit, 74 * 366 * (liefertest.JAHRE + 1))


if __name__ == "__main__":
    main()
