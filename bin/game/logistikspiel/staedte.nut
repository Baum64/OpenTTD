/*
 * Städte versorgen: Jede Stadt hat eine von fünf Stufen. Es zählt, was alle Firmen zusammen in zwölf Monaten (12 Minuten) bringen.
 * Stufe 1 wächst wie ab Werk, höhere Stufen bekommen zusätzliche Häuser. Langsamer als ab Werk wächst keine Stadt.
 */

/** Was Stufe 2 bis 5 verlangen: Fahrgäste, Post und Güter in Prozent der Einwohner. */
BEDARF <- [[10, 0, 0], [25, 2, 0], [50, 5, 2], [100, 10, 5]];
HAEUSER_JE_JAHR <- [0, 2, 4, 6, 9]; ///< Zusätzliche Häuser je Stufe in zwölf Monaten, in Prozent des Bestands.
ZUM_HALTEN <- 75;      ///< So viel Prozent des Bedarfs reichen, um eine Stufe zu halten.
SCHWACHE_MONATE <- 12; ///< Nach so vielen Monaten darunter fällt die Stadt eine Stufe.

class Staedte {
	projekte = null; ///< Siehe projekte.nut.
	daten = null;   ///< Stadt -> { stufe, monate, schwach, rest }, nur Städte, die schon einmal etwas bekommen haben.
	monat = -1;     ///< Zuletzt gezählter Monat.
	gezeigt = null; ///< Stadt -> zuletzt gesetzter Text. Wird nicht gespeichert.
	gueter = -1;    ///< Nummer der Fracht Güter.

	constructor(projekte)
	{
		this.projekte = projekte;
		this.daten = {};
		this.gezeigt = {};
	}

	function Save() { return { daten = this.daten, monat = this.monat }; }
	function Load(gespeichert) { this.daten = gespeichert.daten; this.monat = gespeichert.monat; }

	function Empfangen(stadt);
	function Bedarf(stadt, stufe, prozent);
	function Pruefen();
	function StadtPruefen(stadt, monat);
	function Zeigen(stadt);
}

/** Fahrgäste, Post und Güter, die im letzten Monat ankamen. */
function Staedte::Empfangen(stadt)
{
	return [GSTown.GetLastMonthReceived(stadt, GSCargo.TE_PASSENGERS), GSTown.GetLastMonthReceived(stadt, GSCargo.TE_MAIL),
			GSTown.GetLastMonthReceived(stadt, GSCargo.TE_GOODS)];
}

/**
 * Menge je Fracht, die eine Stufe verlangt. Güter nur, wenn ein Bahnhof in der Stadtmitte (Umkreis 5 Felder) sie annehmen würde:
 * Kleine Orte haben keine Läden. In Braunschweig sind das am Anfang die größten acht Städte, mit dem Wachstum kommen weitere dazu.
 */
function Staedte::Bedarf(stadt, stufe, prozent)
{
	local bedarf = [], einwohner = GSTown.GetPopulation(stadt);
	foreach (art, anteil in BEDARF[stufe - 2]) {
		if (anteil == 0 || art == 2 && GSTile.GetCargoAcceptance(GSTown.GetLocation(stadt), this.gueter, 1, 1, 5) < 8) break;
		bedarf.append(Runden(einwohner * anteil / 100 * prozent / 100));
	}
	return bedarf;
}

/** Einmal im Monat: erst zählen, dann Häuser bauen und Texte erneuern. */
function Staedte::Pruefen()
{
	local monat = GSDate.GetMonth(GSDate.GetCurrentDate());
	if (monat == this.monat) return;
	this.monat = monat;
	if (this.gueter == -1) foreach (fracht, _ in GSCargoList()) if (GSCargo.GetTownEffect(fracht) == GSCargo.TE_GOODS) this.gueter = fracht;
	foreach (stadt, _ in GSTownList()) {
		this.StadtPruefen(stadt, monat);
		this.Zeigen(stadt);
	}
}

/** Summe der letzten zwölf Monate je Fracht. */
function Summe(monate)
{
	local summe = [0, 0, 0];
	foreach (m in monate) foreach (art, menge in m) summe[art] += menge;
	return summe;
}

/** Kommt von jeder verlangten Fracht genug an? */
function Reicht(summe, bedarf)
{
	foreach (art, menge in bedarf) if (summe[art] < menge) return false;
	return true;
}

function Staedte::StadtPruefen(stadt, monat)
{
	local neu = this.Empfangen(stadt);
	if (!(stadt in this.daten)) {
		if (neu[0] + neu[1] + neu[2] <= 0) return;
		local monate = [];
		for (local i = 0; i < 12; i++) monate.append([0, 0, 0]);
		this.daten[stadt] <- { stufe = 1, monate = monate, schwach = 0, rest = 0 };
	}
	local s = this.daten[stadt];
	s.monate[monat - 1] = neu;
	local summe = Summe(s.monate), vorher = s.stufe;
	if (s.stufe <= BEDARF.len() && Reicht(summe, this.Bedarf(stadt, s.stufe + 1, 100))) {
		s.stufe++;
		s.schwach = 0;
	} else if (s.stufe > 1 && !Reicht(summe, this.Bedarf(stadt, s.stufe, ZUM_HALTEN))) {
		s.schwach++;
		if (s.schwach >= SCHWACHE_MONATE) {
			s.stufe--;
			s.schwach = 0;
		}
	} else {
		s.schwach = 0;
	}

	/* Bruchteile von Häusern sammeln, in 1/1200. */
	s.rest += GSTown.GetHouseCount(stadt) * (HAEUSER_JE_JAHR[s.stufe - 1] + this.projekte.DauerhaftMehr(stadt));
	local haeuser = s.rest / 1200;
	s.rest = s.rest % 1200;
	if (haeuser > 0) GSTown.ExpandTown(stadt, haeuser);
	if (s.stufe != vorher) {
		GSNews.Create(GSNews.NT_GENERAL, GSText(s.stufe > vorher ? GSText.STR_NEWS_STADT_AUF : GSText.STR_NEWS_STADT_AB, stadt, s.stufe),
				GSCompany.COMPANY_INVALID, GSNews.NR_TOWN, stadt);
	}
}

/** Setzt den Text im Stadtfenster: was für die nächste Stufe fehlt, oder was nötig ist, um die jetzige zu halten. */
function Staedte::Zeigen(stadt)
{
	local s = stadt in this.daten ? this.daten[stadt] : { stufe = 1, schwach = 0, monate = [] };
	local werte = [s.stufe];
	local text = GSText.STR_STADT_HOECHSTE;
	if (s.schwach > 0 || s.stufe <= BEDARF.len()) {
		local halten = s.schwach > 0, summe = Summe(s.monate);
		local bedarf = halten ? this.Bedarf(stadt, s.stufe, ZUM_HALTEN) : this.Bedarf(stadt, s.stufe + 1, 100);
		text = (halten ? [GSText.STR_STADT_HALTEN_1, GSText.STR_STADT_HALTEN_2, GSText.STR_STADT_HALTEN_3] :
				[GSText.STR_STADT_WEITER_1, GSText.STR_STADT_WEITER_2, GSText.STR_STADT_WEITER_3])[bedarf.len() - 1];
		werte.append(halten ? SCHWACHE_MONATE - s.schwach : s.stufe + 1);
		foreach (art, menge in bedarf) {
			werte.append(summe[art]);
			werte.append(menge);
		}
	}

	local schluessel = text.tostring();
	foreach (w in werte) schluessel += " " + w;
	if (stadt in this.gezeigt && this.gezeigt[stadt] == schluessel) return;
	this.gezeigt[stadt] <- schluessel;
	local fertig = GSText(text);
	foreach (w in werte) fertig.AddParam(w);
	GSTown.SetText(stadt, fertig);
}
