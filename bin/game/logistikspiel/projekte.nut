/*
 * Großprojekte: freiwillige Bauvorhaben in mehreren Etappen, für volle Konten. Es läuft immer nur eines, mehrere Firmen können mitmachen.
 * Eine Etappe ist erreicht, wenn wirklich ein Schiff oder ein Straßenfahrzeug der Teilnehmer die Strecke gefahren ist. Wer wo gebaut hat, ist egal.
 */

/** Arten von Etappen. */
enum Etappe { SCHIFF, AUTOBAHN, FRACHT }

/** Felder um die Stadtmitte, in denen eine Station zu ihr gehört. */
PROJEKT_UMKREIS <- 20;
/** So viel Prozent der Strecke zwischen den Städten muss Autobahn sein. Auf Brücken lässt sie sich nicht erkennen. */
AUTOBAHN_ANTEIL <- 80;
/** Ansehen bei den Städten einer Etappe, auf einer Skala bis 1000. */
PROJEKT_ANSEHEN <- 200;
/** Zusätzliche Häuser im Jahr in Prozent, dauerhaft für die Städte eines fertigen Projekts. */
PROJEKT_HAEUSER <- 3;

/** Die Projekte. Die Prämien sind rund ein Drittel der geschätzten Baukosten, interne Werte (im Spiel mal 30 in Euro). */
PROJEKTE <- [
	{
		name = "STR_PROJEKT_KANAL", text = "STR_PROJEKT_KANAL_TEXT", orte = ["Hannover", "Peine", "Braunschweig", "Wolfsburg"],
		etappen = [
			{ art = Etappe.SCHIFF, orte = [0, 1], menge = 0, praemie = 45000 },
			{ art = Etappe.SCHIFF, orte = [1, 2], menge = 0, praemie = 40000 },
			{ art = Etappe.SCHIFF, orte = [2, 3], menge = 0, praemie = 75000 },
			{ art = Etappe.FRACHT, orte = [0, 1, 2, 3], menge = 2000, praemie = 100000 },
		],
	},
	{
		name = "STR_PROJEKT_A2", text = "STR_PROJEKT_A2_TEXT", orte = ["Hannover", "Braunschweig", "Magdeburg"],
		etappen = [
			{ art = Etappe.AUTOBAHN, orte = [0, 1], menge = 0, praemie = 25000 },
			{ art = Etappe.AUTOBAHN, orte = [1, 2], menge = 0, praemie = 50000 },
		],
	},
];

class Projekte {
	aktiv = -1;       ///< Nummer des laufenden Projekts, -1 wenn keines läuft.
	firmen = null;    ///< Teilnehmer.
	stand = null;     ///< Je Projekt { orte, fertig, menge }: Nummern der Städte, erreichte Etappen und gelieferte Fracht.
	fahrten = null;   ///< Fahrzeug -> { ort, felder, autobahn, last }, seit dem letzten Halt an einem Ort der Etappe.

	autobahn = -1;    ///< Straßentyp der Autobahn, -1 wenn es keine gibt. Ab hier wird nichts gespeichert.
	frachten = null;  ///< Alle Frachten außer Fahrgästen und Post.
	knoepfe = null;   ///< Element -> Nummer des Projekts, -1 für Aussteigen.
	seite = -1;       ///< Seite in der Chronik, -1 wenn die Karte kein Projekt hat.
	lage = -1;        ///< Textelement mit dem Stand.
	zeilen = null;    ///< Je Projekt die Textelemente der Etappen.
	ziel = -1;        ///< Eintrag in der Zielliste.
	gezeigt = null;   ///< Element -> zuletzt gesetzter Text.

	constructor()
	{
		this.firmen = [];
		this.stand = [];
		this.fahrten = {};
	}

	function Save() { return { aktiv = this.aktiv, firmen = this.firmen, stand = this.stand, fahrten = this.fahrten }; }
	function Load(g) { this.aktiv = g.aktiv; this.firmen = g.firmen; this.stand = g.stand; this.fahrten = g.fahrten; }

	function Vorbereiten();
	function Moeglich(nummer);
	function Klick(firma, nummer);
	function Aussteigen(firma);
	function Beobachten();
	function Fahrt(fahrzeug, etappe, orte);
	function Erreicht();
	function Zeigen();
	function TextSetzen(element, text, schluessel);
	function DauerhaftMehr(stadt);
}

/** Sucht die Städte und legt die Seite an. Die Nummern werden gespeichert, weil Spieler Städte umbenennen können. */
function Projekte::Vorbereiten()
{
	this.knoepfe = {};
	this.zeilen = [];
	this.gezeigt = {};
	this.frachten = [];
	this.ziel = -1;
	this.seite = -1;
	foreach (fracht, _ in GSCargoList()) if (GSCargo.IsFreight(fracht)) this.frachten.append(fracht);
	foreach (typ, _ in GSRoadTypeList(GSRoad.ROADTRAMTYPES_ROAD)) {
		local name = GSRoad.GetName(typ);
		if (name == "Autobahn" || name == "Motorway") this.autobahn = typ;
	}
	for (local i = this.stand.len(); i < PROJEKTE.len(); i++) {
		local orte = [];
		foreach (gesucht in PROJEKTE[i].orte) {
			local nummer = -1;
			foreach (stadt, _ in GSTownList()) if (GSTown.GetName(stadt) == gesucht) nummer = stadt;
			orte.append(nummer);
		}
		this.stand.append({ orte = orte, fertig = 0, menge = 0 });
	}
	local moeglich = false;
	foreach (i, _ in PROJEKTE) if (this.Moeglich(i)) moeglich = true;
	if (!moeglich) return;

	this.seite = GSStoryPage.New(GSCompany.COMPANY_INVALID, GSText(GSText.STR_TITEL_PROJEKTE));
	GSStoryPage.NewElement(this.seite, GSStoryPage.SPET_TEXT, 0, GSText(GSText.STR_PROJEKTE, PROJEKT_UMKREIS));
	this.lage = GSStoryPage.NewElement(this.seite, GSStoryPage.SPET_TEXT, 0, GSText(GSText.STR_PROJEKT_KEINES));
	foreach (i, p in PROJEKTE) {
		local z = [];
		this.zeilen.append(z);
		if (!this.Moeglich(i)) continue;
		local text = GSText(GSText[p.text], GSText(GSText[p.name]));
		if (p.etappen[0].art == Etappe.AUTOBAHN) text.AddParam(AUTOBAHN_ANTEIL);
		GSStoryPage.NewElement(this.seite, GSStoryPage.SPET_TEXT, 0, text);
		foreach (_ in p.etappen) z.append(GSStoryPage.NewElement(this.seite, GSStoryPage.SPET_TEXT, 0, GSText(GSText.STR_LEER)));
		local knopf = GSStoryPage.NewElement(this.seite, GSStoryPage.SPET_BUTTON_PUSH,
				GSStoryPage.MakePushButtonReference(GSStoryPage.SPBC_GREEN, GSStoryPage.SPBF_NONE), GSText(GSText.STR_KNOPF_MITMACHEN, GSText(GSText[p.name])));
		this.knoepfe[knopf] <- i;
	}
	local knopf = GSStoryPage.NewElement(this.seite, GSStoryPage.SPET_BUTTON_PUSH,
			GSStoryPage.MakePushButtonReference(GSStoryPage.SPBC_GREY, GSStoryPage.SPBF_NONE), GSText(GSText.STR_KNOPF_AUSSTEIGEN));
	this.knoepfe[knopf] <- -1;
	this.Zeigen();
}

/** Hat die Karte alles für das Projekt? */
function Projekte::Moeglich(nummer)
{
	foreach (stadt in this.stand[nummer].orte) if (!GSTown.IsValidTown(stadt)) return false;
	foreach (e in PROJEKTE[nummer].etappen) if (e.art == Etappe.AUTOBAHN && this.autobahn == -1) return false;
	return true;
}

function Projekte::Klick(firma, nummer)
{
	if (nummer == -1) {
		this.Aussteigen(firma);
		return;
	}
	local meldung = -1;
	if (this.stand[nummer].fertig >= PROJEKTE[nummer].etappen.len()) {
		meldung = GSText.STR_FRAGE_PROJEKT_FERTIG;
	} else if (this.aktiv != -1 && this.aktiv != nummer) {
		meldung = GSText.STR_FRAGE_PROJEKT_ANDERES;
	} else if (Position(this.firmen, firma) >= 0) {
		meldung = GSText.STR_FRAGE_PROJEKT_DABEI;
	}
	if (meldung != -1) {
		GSGoal.Question(FRAGE_HINWEIS, firma, GSText(meldung), GSGoal.QT_INFORMATION, GSGoal.BUTTON_OK);
		return;
	}
	this.aktiv = nummer;
	this.firmen.append(firma);
	this.Zeigen();
}

/** Nimmt eine Firma aus dem Projekt. Geht die letzte, ist es unterbrochen, erreichte Etappen bleiben. */
function Projekte::Aussteigen(firma)
{
	local platz = Position(this.firmen, firma);
	if (platz < 0) return;
	this.firmen.remove(platz);
	if (this.firmen.len() == 0) {
		this.aktiv = -1;
		this.fahrten = {};
	}
	this.Zeigen();
}

/** Verfolgt die Fahrzeuge der Teilnehmer. Muss oft laufen, denn manche halten nur kurz. */
function Projekte::Beobachten()
{
	if (this.aktiv == -1 || this.seite == -1) return;
	local etappe = PROJEKTE[this.aktiv].etappen[this.stand[this.aktiv].fertig];
	local orte = [];
	foreach (o in etappe.orte) orte.append(GSTown.GetLocation(this.stand[this.aktiv].orte[o]));
	local liste = GSVehicleList();
	liste.Valuate(GSVehicle.GetVehicleType);
	liste.KeepValue(etappe.art == Etappe.AUTOBAHN ? GSVehicle.VT_ROAD : GSVehicle.VT_WATER);
	local menge = this.stand[this.aktiv].menge;
	foreach (fahrzeug, _ in liste) {
		if (Position(this.firmen, GSVehicle.GetOwner(fahrzeug)) < 0) continue;
		if (this.Fahrt(fahrzeug, etappe, orte)) {
			this.Erreicht();
			return;
		}
	}
	if (this.stand[this.aktiv].menge != menge) this.Zeigen();
}

/**
 * Hält fest, was ein Fahrzeug seit dem letzten Mal getan hat.
 * @return Ob die Etappe damit erreicht ist.
 */
function Projekte::Fahrt(fahrzeug, etappe, orte)
{
	local feld = GSVehicle.GetLocation(fahrzeug), hier = -1;
	foreach (i, ort in orte) if (GSMap.DistanceManhattan(feld, ort) <= PROJEKT_UMKREIS) hier = i;
	local haelt = hier != -1 && GSVehicle.GetState(fahrzeug) == GSVehicle.VS_AT_STATION;

	if (etappe.art == Etappe.FRACHT) {
		local last = 0;
		foreach (fracht in this.frachten) last += GSVehicle.GetCargoLoad(fahrzeug, fracht);
		local vorher = fahrzeug in this.fahrten ? this.fahrten[fahrzeug].last : 0;
		this.fahrten[fahrzeug] <- { ort = hier, felder = 0, autobahn = 0, last = last };
		if (!haelt || last >= vorher) return false;
		local s = this.stand[this.aktiv];
		s.menge += vorher - last;
		return s.menge >= etappe.menge;
	}

	if (haelt) {
		local fertig = false;
		if (fahrzeug in this.fahrten) {
			local f = this.fahrten[fahrzeug];
			fertig = f.ort != hier && (etappe.art == Etappe.SCHIFF || f.felder > 0 && f.autobahn * 100 >= f.felder * AUTOBAHN_ANTEIL);
		}
		this.fahrten[fahrzeug] <- { ort = hier, felder = 0, autobahn = 0, last = 0 };
		return fertig;
	}
	if (hier == -1 && fahrzeug in this.fahrten && etappe.art == Etappe.AUTOBAHN) {
		/* Stichproben zwischen den Städten. Wer steht, zählt nicht mehrfach. */
		local f = this.fahrten[fahrzeug];
		if (f.last != feld) {
			f.last = feld;
			f.felder++;
			if (GSRoad.HasRoadType(feld, this.autobahn)) f.autobahn++;
		}
	}
	return false;
}

/** Zahlt die Prämie der laufenden Etappe. Erst die Daten ändern, dann zahlen: Dazwischen kann gespeichert werden. */
function Projekte::Erreicht()
{
	local nummer = this.aktiv, p = PROJEKTE[nummer], s = this.stand[nummer], firmen = clone this.firmen;
	local etappe = p.etappen[s.fertig];
	s.fertig++;
	s.menge = 0;
	this.fahrten = {};
	local ende = s.fertig >= p.etappen.len();
	if (ende) {
		this.aktiv = -1;
		this.firmen = [];
	}
	local anteil = etappe.praemie / firmen.len();
	foreach (firma in firmen) {
		GSCompany.ChangeBankBalance(firma, anteil, GSCompany.EXPENSES_OTHER, GSTown.GetLocation(s.orte[etappe.orte[0]]));
		foreach (o in etappe.orte) GSTown.ChangeRating(s.orte[o], firma, PROJEKT_ANSEHEN);
	}
	local name = GSText(GSText[p.name]), stadt = s.orte[etappe.orte[etappe.orte.len() - 1]];
	GSNews.Create(GSNews.NT_GENERAL, ende ? GSText(GSText.STR_NEWS_PROJEKT_ENDE, name, etappe.praemie) :
			GSText(GSText.STR_NEWS_PROJEKT, name, s.fertig, p.etappen.len(), etappe.praemie), GSCompany.COMPANY_INVALID, GSNews.NR_TOWN, stadt);
	this.Zeigen();
}

/** Zusätzliche Häuser im Jahr in Prozent für die Städte fertiger Projekte. */
function Projekte::DauerhaftMehr(stadt)
{
	foreach (i, s in this.stand) {
		if (s.fertig >= PROJEKTE[i].etappen.len() && Position(s.orte, stadt) >= 0) return PROJEKT_HAEUSER;
	}
	return 0;
}

/** Jeder Befehl kostet einen Tick, deshalb nur ändern, was anders ist. */
function Projekte::TextSetzen(element, text, schluessel)
{
	if (element in this.gezeigt && this.gezeigt[element] == schluessel) return;
	this.gezeigt[element] <- schluessel;
	GSStoryPage.UpdateElement(element, 0, text);
}

/** Bringt Seite und Zielliste auf den neuen Stand. */
function Projekte::Zeigen()
{
	if (this.seite == -1) return;
	local f = this.firmen;
	if (this.aktiv == -1) {
		this.TextSetzen(this.lage, GSText(GSText.STR_PROJEKT_KEINES), "");
	} else {
		local name = GSText(GSText[PROJEKTE[this.aktiv].name]);
		local text = f.len() == 1 ? GSText(GSText.STR_PROJEKT_LAEUFT_1, name, f[0]) : f.len() == 2 ?
				GSText(GSText.STR_PROJEKT_LAEUFT_2, name, f[0], f[1]) : GSText(GSText.STR_PROJEKT_LAEUFT_MEHR, name, f.len());
		local schluessel = "" + this.aktiv;
		foreach (firma in f) schluessel += " " + firma;
		this.TextSetzen(this.lage, text, schluessel);
	}

	foreach (i, zeile in this.zeilen) {
		local s = this.stand[i];
		foreach (j, element in zeile) {
			local e = PROJEKTE[i].etappen[j], text;
			local zustand = j < s.fertig ? GSText.STR_ETAPPE_FERTIG : j == s.fertig && i == this.aktiv ? GSText.STR_ETAPPE_LAEUFT : GSText.STR_ETAPPE_OFFEN;
			if (e.art == Etappe.FRACHT) {
				text = GSText(GSText.STR_ETAPPE_FRACHT, j + 1, GSText(zustand), j < s.fertig ? e.menge : j == s.fertig ? s.menge : 0, e.menge, e.praemie);
			} else {
				text = GSText(e.art == Etappe.SCHIFF ? GSText.STR_ETAPPE_SCHIFF : GSText.STR_ETAPPE_AUTOBAHN, j + 1, GSText(zustand),
						s.orte[e.orte[0]], s.orte[e.orte[1]], e.praemie);
			}
			this.TextSetzen(element, text, zustand + " " + (j == s.fertig ? s.menge : 0));
		}
	}

	if (this.aktiv == -1) {
		if (this.ziel != -1) GSGoal.Remove(this.ziel);
		this.ziel = -1;
		return;
	}
	if (this.ziel == -1) {
		this.ziel = GSGoal.New(GSCompany.COMPANY_INVALID, GSText(GSText.STR_ZIEL_PROJEKT, GSText(GSText[PROJEKTE[this.aktiv].name])), GSGoal.GT_STORY_PAGE, this.seite);
	}
	local s = this.stand[this.aktiv], etappen = PROJEKTE[this.aktiv].etappen;
	GSGoal.SetProgress(this.ziel, GSText(GSText.STR_FORTSCHRITT_PROJEKT, s.fertig, etappen.len()));
}
