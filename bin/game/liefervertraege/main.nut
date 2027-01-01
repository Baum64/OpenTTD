/*
 * Lieferverträge: Werke bieten jeder Firma drei Verträge an, angenommen wird in der Chronik.
 * Es gibt nur Prämien, keine Strafen. Die Zeit läuft erst ab der ersten Lieferung.
 */

JAHR <- 360;            ///< Tage eines Wirtschaftsjahres mit Wanduhr, im Spiel 12 Minuten.
LAUFZEIT <- 3;          ///< Jahre je Vertrag.
HOECHSTENS <- 3;        ///< Verträge, die eine Firma gleichzeitig haben kann.
PRUEFEN <- 5;           ///< Alle so viele Tage werden die Lieferungen gezählt.
ANTEIL <- 40;           ///< Verlangte Menge in Prozent der Förderung der nächsten Quelle.
ANTEIL_JE_STUFE <- 5;   ///< So viel mehr nach jedem ganz erfüllten Vertrag.
GROESSTE_MENGE <- 1200;          ///< Mehr verlangt der erste Vertrag nie, auch nicht bei großen Gruben.
GROESSTE_MENGE_JE_STUFE <- 300;  ///< So viel mehr nach jedem ganz erfüllten Vertrag.
PRAEMIE <- 12;          ///< Jahresprämie in Prozent des Fuhrlohns für die verlangte Menge.
PRAEMIE_JE_STUFE <- 2;  ///< So viel mehr nach jedem ganz erfüllten Vertrag.
HOECHSTE_STUFE <- 5;
KLEINSTE_FOERDERUNG <- 20; ///< Quellen mit weniger Förderung im Monat zählen nicht.
KUERZESTER_WEG <- 15;

FRAGE_HINWEIS <- 0;     ///< Nummern der Rückfragen an den Spieler.
FRAGE_KUENDIGEN <- 1;

/** Arten der drei Angebote, zugleich ihr Platz in der Liste. */
enum Art { NAH, WEIT, NEU }

class Liefervertraege extends GSController {
	firmen = null;  ///< Firma -> { angebote, vertraege, stufe }
	seiten = null;  ///< Firma -> Seiten in der Chronik, siehe SeitenAnlegen. Nach dem Laden neu aufgebaut.
	geprueft = 0;   ///< Tag, an dem zuletzt Lieferungen gezählt wurden.
	monat = -1;     ///< Monat, in dem zuletzt die Angebote geprüft wurden.

	constructor()
	{
		this.firmen = {};
		this.seiten = {};
	}

	function Save() { return { firmen = this.firmen }; }
	function Load(version, daten) { this.firmen = daten.firmen; }

	function Start();
	function Ereignisse();
	function FirmenPruefen();
	function ListeDerZiele();
	function AngebotMachen(firma, art);
	function AngebotePruefen(firma);
	function Annehmen(firma, art);
	function Abgelehnt(firma, art);
	function KuendigungErfragen(firma, nummer);
	function Kuendigen(firma);
	function LieferungenZaehlen(firma);
	function Zahlen(firma, vertrag, betrag);
	function Beenden(firma, vertrag);
	function SeitenAnlegen(firma);
	function AngebotZeigen(firma, art);
	function VertraegeZeigen(firma);
	function Knopf(firma, seite, farbe, beschriftung, aktion, nummer);
}

function Runden(wert)
{
	local schritt = wert >= 1000 ? 100 : wert >= 200 ? 50 : 10;
	return max(schritt, (wert + schritt / 2) / schritt * schritt);
}

/** Platz des Werts in der Liste, -1 wenn er fehlt. */
function Position(liste, wert)
{
	foreach (i, w in liste) if (w == wert) return i;
	return -1;
}

function Liefervertraege::Start()
{
	/* Nach dem Laden stimmen Seiten und Ziele vielleicht nicht mehr mit den Daten überein, deshalb alles neu. */
	for (local firma = GSCompany.COMPANY_FIRST; firma < GSCompany.COMPANY_LAST; firma++) {
		if (GSCompany.ResolveCompanyID(firma) == GSCompany.COMPANY_INVALID) continue;
		foreach (seite, _ in GSStoryPageList(firma)) GSStoryPage.Remove(seite);
	}
	for (local ziel = 0; ziel < 256; ziel++) if (GSGoal.IsValidGoal(ziel)) GSGoal.Remove(ziel);
	foreach (daten in this.firmen) foreach (v in daten.vertraege) v.anzeige = -1;

	while (true) {
		this.Ereignisse();
		local heute = GSDate.GetCurrentDate();
		if (heute >= this.geprueft + PRUEFEN) {
			this.geprueft = heute;
			this.FirmenPruefen();
			local monat = GSDate.GetMonth(heute);
			local neuer_monat = monat != this.monat;
			this.monat = monat;
			foreach (firma, daten in this.firmen) {
				this.LieferungenZaehlen(firma);
				if (neuer_monat || Position(daten.angebote, null) >= 0) this.AngebotePruefen(firma);
			}
		}
		this.Sleep(10);
	}
}

function Liefervertraege::Ereignisse()
{
	while (GSEventController.IsEventWaiting()) {
		local e = GSEventController.GetNextEvent();
		switch (e.GetEventType()) {
			case GSEvent.ET_COMPANY_BANKRUPT: {
				local firma = GSEventCompanyBankrupt.Convert(e).GetCompanyID();
				if (firma in this.firmen) delete this.firmen[firma];
				if (firma in this.seiten) delete this.seiten[firma];
				break;
			}
			case GSEvent.ET_COMPANY_MERGER: {
				local firma = GSEventCompanyMerger.Convert(e).GetOldCompanyID();
				if (firma in this.firmen) delete this.firmen[firma];
				if (firma in this.seiten) delete this.seiten[firma];
				break;
			}
			case GSEvent.ET_INDUSTRY_CLOSE: {
				/* Nummern von Werken werden wieder vergeben, deshalb sofort aufräumen. */
				local werk = GSEventIndustryClose.Convert(e).GetIndustryID();
				foreach (firma, daten in this.firmen) {
					for (local i = daten.vertraege.len() - 1; i >= 0; i--) {
						if (daten.vertraege[i].ziel == werk) this.Beenden(firma, daten.vertraege[i]);
					}
					foreach (art, angebot in daten.angebote) {
						if (angebot != null && (angebot.ziel == werk || angebot.quelle == werk)) daten.angebote[art] = null;
					}
					this.AngebotePruefen(firma);
				}
				break;
			}
			case GSEvent.ET_STORYPAGE_BUTTON_CLICK: {
				local klick = GSEventStoryPageButtonClick.Convert(e);
				local firma = klick.GetCompanyID();
				if (!(firma in this.seiten) || !(klick.GetElementID() in this.seiten[firma].knoepfe)) break;
				local knopf = this.seiten[firma].knoepfe[klick.GetElementID()];
				switch (knopf[0]) {
					case "annehmen": this.Annehmen(firma, knopf[1]); break;
					case "ablehnen": this.Abgelehnt(firma, knopf[1]); break;
					case "kuendigen": this.KuendigungErfragen(firma, knopf[1]); break;
				}
				break;
			}
			case GSEvent.ET_GOAL_QUESTION_ANSWER: {
				local antwort = GSEventGoalQuestionAnswer.Convert(e);
				if (antwort.GetUniqueID() == FRAGE_KUENDIGEN && antwort.GetButton() == GSGoal.BUTTON_YES) this.Kuendigen(antwort.GetCompany());
				break;
			}
		}
	}
}

/** Legt neue Firmen an. */
function Liefervertraege::FirmenPruefen()
{
	for (local firma = GSCompany.COMPANY_FIRST; firma < GSCompany.COMPANY_LAST; firma++) {
		if (GSCompany.ResolveCompanyID(firma) == GSCompany.COMPANY_INVALID) continue;
		if (!(firma in this.firmen)) this.firmen[firma] <- { angebote = [null, null, null], vertraege = [], stufe = 0, begruesst = false };
		if (!(firma in this.seiten)) {
			this.SeitenAnlegen(firma);
			/* Nach dem Laden gibt es schon Angebote. */
			for (local art = Art.NAH; art <= Art.NEU; art++) this.AngebotZeigen(firma, art);
			this.AngebotePruefen(firma);
			this.VertraegeZeigen(firma);
		}
	}
}

/**
 * Alle Werke mit einer Fracht, die sie brauchen, und der nächsten Quelle dafür.
 * @return Liste aus { ziel, fracht, quelle, weg, foerderung }, kurze Wege zuerst.
 */
function Liefervertraege::ListeDerZiele()
{
	local liste = [];
	foreach (fracht, _ in GSCargoList()) {
		if (!GSCargo.IsFreight(fracht)) continue;
		local quellen = GSIndustryList_CargoProducing(fracht);
		quellen.Valuate(GSIndustry.GetLastMonthProduction, fracht);
		quellen.KeepAboveValue(KLEINSTE_FOERDERUNG - 1);
		if (quellen.IsEmpty()) continue;
		foreach (ziel, _ in GSIndustryList_CargoAccepting(fracht)) {
			quellen.Valuate(GSIndustry.GetDistanceManhattanToTile, GSIndustry.GetLocation(ziel));
			quellen.Sort(GSList.SORT_BY_VALUE, GSList.SORT_ASCENDING);
			local quelle = quellen.Begin();
			if (quelle == ziel || quellen.GetValue(quelle) < KUERZESTER_WEG) continue;
			liste.append({ ziel = ziel, fracht = fracht, quelle = quelle, weg = quellen.GetValue(quelle),
					foerderung = 12 * GSIndustry.GetLastMonthProduction(quelle, fracht) });
		}
	}
	liste.sort(function(a, b) { return a.weg < b.weg ? -1 : a.weg > b.weg ? 1 : 0; });
	return liste;
}

/** Hat jemand das Werk in den letzten Tagen mit der Fracht beliefert? Mit tage = null: jemals. */
function Beliefert(z, tage)
{
	local zuletzt = GSIndustry.GetCargoLastAcceptedDate(z.ziel, z.fracht);
	if (!GSDate.IsValidDate(zuletzt) || zuletzt <= 0) return false;
	return tage == null || zuletzt > GSDate.GetCurrentDate() - tage;
}

/**
 * Sucht ein Angebot: aus dem kurzen Drittel, dem langen Drittel oder ein Werk, das noch niemand mit dieser Fracht beliefert.
 * Wer gerade beliefert wird, kommt nur dran, wenn es sonst nichts gibt. Ein Vertrag soll ein Grund sein, etwas Neues zu bauen.
 */
function Liefervertraege::AngebotMachen(firma, art)
{
	local daten = this.firmen[firma];
	local belegt = {};
	foreach (v in daten.vertraege) belegt[v.ziel] <- true;
	foreach (a in daten.angebote) if (a != null) belegt[a.ziel] <- true;
	local frei = [];
	foreach (z in this.ListeDerZiele()) if (!(z.ziel in belegt)) frei.append(z);
	if (frei.len() == 0) return null;

	local wahl = [];
	foreach (z in frei) if (!Beliefert(z, art == Art.NEU ? null : JAHR)) wahl.append(z);
	if (wahl.len() == 0) wahl = frei;
	if (art != Art.NEU && wahl.len() >= 3) {
		local drittel = wahl.len() / 3;
		wahl = art == Art.NAH ? wahl.slice(0, drittel) : wahl.slice(wahl.len() - drittel);
	}

	local z = wahl[GSBase.RandRange(wahl.len())];
	local stufe = min(daten.stufe, HOECHSTE_STUFE);
	local menge = min(Runden(z.foerderung * (ANTEIL + stufe * ANTEIL_JE_STUFE) / 100), GROESSTE_MENGE + stufe * GROESSTE_MENGE_JE_STUFE);
	/* Fuhrlohn bei einem Tempo von rund zwei Tagen je drei Felder. */
	local lohn = GSCargo.GetCargoIncome(z.fracht, z.weg, z.weg * 2 / 3) * menge;
	return { art = art, ziel = z.ziel, fracht = z.fracht, quelle = z.quelle, weg = z.weg, menge = menge,
			praemie = Runden(lohn * (PRAEMIE + stufe * PRAEMIE_JE_STUFE) / 100) };
}

/** Ersetzt Angebote, deren Quelle nicht mehr fördert, und füllt leere Plätze. */
function Liefervertraege::AngebotePruefen(firma)
{
	local daten = this.firmen[firma];
	for (local art = Art.NAH; art <= Art.NEU; art++) {
		local a = daten.angebote[art];
		if (a != null && GSIndustry.IsValidIndustry(a.ziel) && GSIndustry.IsValidIndustry(a.quelle) &&
				GSIndustry.GetLastMonthProduction(a.quelle, a.fracht) > 0) continue;
		daten.angebote[art] = null;
		daten.angebote[art] = this.AngebotMachen(firma, art);
		if (a != null || daten.angebote[art] != null) this.AngebotZeigen(firma, art);
	}
	if (!daten.begruesst && daten.angebote[0] != null) {
		daten.begruesst = true;
		GSNews.Create(GSNews.NT_GENERAL, GSText(GSText.STR_NEWS_ANGEBOTE), firma, GSNews.NR_NONE, 0);
	}
}

function Liefervertraege::Annehmen(firma, art)
{
	local daten = this.firmen[firma], a = daten.angebote[art];
	if (a == null || !GSIndustry.IsValidIndustry(a.ziel)) return;
	if (daten.vertraege.len() >= HOECHSTENS) {
		GSGoal.Question(FRAGE_HINWEIS, firma, GSText(GSText.STR_FRAGE_VOLL, HOECHSTENS), GSGoal.QT_INFORMATION, GSGoal.BUTTON_OK);
		return;
	}
	daten.angebote[art] = null;
	daten.vertraege.append({ ziel = a.ziel, fracht = a.fracht, quelle = a.quelle, menge = a.menge, praemie = a.praemie,
			beginn = 0, jahr = 1, geliefert = 0, bezahlt = false, erfuellt = 0, anzeige = -1 });
	/* Ab jetzt zählen, was vorher kam, gilt nicht. */
	GSCargoMonitor.GetIndustryDeliveryAmount(firma, a.fracht, a.ziel, true);
	daten.angebote[art] = this.AngebotMachen(firma, art);
	this.AngebotZeigen(firma, art);
	this.VertraegeZeigen(firma);
	GSNews.Create(GSNews.NT_GENERAL, GSText(GSText.STR_NEWS_ANGENOMMEN, a.ziel), firma, GSNews.NR_INDUSTRY, a.ziel);
}

function Liefervertraege::Abgelehnt(firma, art)
{
	/* Das alte Angebot bleibt bis zum Schluss in der Liste, damit nicht dasselbe noch einmal kommt. */
	local neu = this.AngebotMachen(firma, art);
	if (neu == null) return;
	this.firmen[firma].angebote[art] = neu;
	this.AngebotZeigen(firma, art);
}

function Liefervertraege::KuendigungErfragen(firma, nummer)
{
	local vertraege = this.firmen[firma].vertraege;
	if (nummer >= vertraege.len()) return;
	this.seiten[firma].gekuendigt = vertraege[nummer];
	GSGoal.Question(FRAGE_KUENDIGEN, firma, GSText(GSText.STR_FRAGE_KUENDIGEN, vertraege[nummer].ziel), GSGoal.QT_QUESTION, GSGoal.BUTTON_YES | GSGoal.BUTTON_NO);
}

function Liefervertraege::Kuendigen(firma)
{
	if (!(firma in this.seiten) || this.seiten[firma].gekuendigt == null) return;
	local v = this.seiten[firma].gekuendigt, vertraege = this.firmen[firma].vertraege;
	this.seiten[firma].gekuendigt = null;
	local nummer = Position(vertraege, v);
	if (nummer < 0) return; // Er ist inzwischen von selbst zu Ende gegangen.
	vertraege.remove(nummer);
	GSCargoMonitor.GetIndustryDeliveryAmount(firma, v.fracht, v.ziel, false);
	if (v.anzeige != -1) GSGoal.Remove(v.anzeige);
	this.VertraegeZeigen(firma);
}

function Liefervertraege::Zahlen(firma, v, betrag)
{
	GSCompany.ChangeBankBalance(firma, betrag, GSCompany.EXPENSES_OTHER, GSIndustry.GetLocation(v.ziel));
}

/** Zählt die Lieferungen und zahlt Prämien. Erst die Daten ändern, dann zahlen: Dazwischen kann gespeichert werden. */
function Liefervertraege::LieferungenZaehlen(firma)
{
	local daten = this.firmen[firma], heute = GSDate.GetCurrentDate();
	for (local i = daten.vertraege.len() - 1; i >= 0; i--) {
		local v = daten.vertraege[i];
		if (!GSIndustry.IsValidIndustry(v.ziel)) { this.Beenden(firma, v); continue; }
		local neu = GSCargoMonitor.GetIndustryDeliveryAmount(firma, v.fracht, v.ziel, true);
		if (neu > 0) v.geliefert += neu;

		if (v.beginn == 0) {
			if (v.geliefert == 0) continue;
			v.beginn = heute;
			this.Zahlen(firma, v, v.praemie / 2);
			GSNews.Create(GSNews.NT_ECONOMY, GSText(GSText.STR_NEWS_ERSTE_LIEFERUNG, v.ziel, v.praemie / 2), firma, GSNews.NR_INDUSTRY, v.ziel);
		}
		if (!v.bezahlt && v.geliefert >= v.menge) {
			v.bezahlt = true;
			v.erfuellt++;
			this.Zahlen(firma, v, v.praemie);
			GSNews.Create(GSNews.NT_ECONOMY, GSText(GSText.STR_NEWS_ERFUELLT, v.ziel, v.jahr, LAUFZEIT, v.praemie), firma, GSNews.NR_INDUSTRY, v.ziel);
		}
		if (v.jahr == LAUFZEIT && v.bezahlt || heute >= v.beginn + v.jahr * JAHR && v.jahr == LAUFZEIT) {
			this.Beenden(firma, v);
		} else if (heute >= v.beginn + v.jahr * JAHR) {
			/* Was zu viel war, zählt für das nächste Jahr. */
			v.geliefert = v.bezahlt ? v.geliefert - v.menge : 0;
			v.bezahlt = false;
			v.jahr++;
		}
	}
	if (daten.vertraege.len() > 0 || this.seiten[firma].zeilen.len() > 0) this.VertraegeZeigen(firma);
}

/** Zahlt die Schlussprämie: noch einmal so viel wie alle Jahresprämien zusammen. */
function Liefervertraege::Beenden(firma, v)
{
	local daten = this.firmen[firma];
	daten.vertraege.remove(Position(daten.vertraege, v));
	if (v.erfuellt == LAUFZEIT) daten.stufe++;
	if (v.anzeige != -1) GSGoal.Remove(v.anzeige);
	GSCargoMonitor.GetIndustryDeliveryAmount(firma, v.fracht, v.ziel, false);
	if (!GSIndustry.IsValidIndustry(v.ziel)) {
		if (v.erfuellt > 0) GSCompany.ChangeBankBalance(firma, v.erfuellt * v.praemie, GSCompany.EXPENSES_OTHER, GSMap.TILE_INVALID);
		GSNews.Create(GSNews.NT_ECONOMY, GSText(GSText.STR_NEWS_GESCHLOSSEN, v.erfuellt * v.praemie), firma, GSNews.NR_NONE, 0);
		return;
	}
	if (v.erfuellt > 0) this.Zahlen(firma, v, v.erfuellt * v.praemie);
	local text = v.erfuellt == LAUFZEIT ? GSText.STR_NEWS_ENDE_GANZ : GSText.STR_NEWS_ENDE;
	GSNews.Create(GSNews.NT_ECONOMY, GSText(text, v.ziel, v.erfuellt, LAUFZEIT, v.erfuellt * v.praemie), firma, GSNews.NR_INDUSTRY, v.ziel);
}

/** Text mit dem Stand eines Vertrags. */
function StandDesVertrags(v)
{
	if (v.beginn == 0) return GSText(GSText.STR_STAND_WARTET, v.fracht, v.menge);
	local minuten = max(0, (v.beginn + v.jahr * JAHR - GSDate.GetCurrentDate() + 29) / 30);
	return GSText(v.bezahlt ? GSText.STR_STAND_ERFUELLT : GSText.STR_STAND, v.jahr, LAUFZEIT, v.fracht, v.geliefert, v.fracht, v.menge, minuten);
}

function Liefervertraege::Knopf(firma, seite, farbe, beschriftung, aktion, nummer)
{
	local id = GSStoryPage.NewElement(seite, GSStoryPage.SPET_BUTTON_PUSH,
			GSStoryPage.MakePushButtonReference(farbe, GSStoryPage.SPBF_NONE), GSText(beschriftung));
	this.seiten[firma].knoepfe[id] <- [aktion, nummer];
	return id;
}

/**
 * Legt beide Seiten an: Angebote und laufende Verträge.
 * Später werden nur Texte ersetzt. Jeder Befehl kostet einen Tick, ein Neuaufbau würde sichtbar flackern.
 */
function Liefervertraege::SeitenAnlegen(firma)
{
	local s = { knoepfe = {}, plaetze = [null, null, null], zeilen = [], angebote = -1, kopf = -1, vertraege = -1, stand = -1, gekuendigt = null };
	this.seiten[firma] <- s;
	s.angebote = GSStoryPage.New(firma, GSText(GSText.STR_TITEL_ANGEBOTE));
	GSStoryPage.NewElement(s.angebote, GSStoryPage.SPET_TEXT, 0, GSText(GSText.STR_EINLEITUNG, HOECHSTENS));
	s.kopf = GSStoryPage.NewElement(s.angebote, GSStoryPage.SPET_TEXT, 0, GSText(GSText.STR_ANGEBOTE_BALD));
	s.vertraege = GSStoryPage.New(firma, GSText(GSText.STR_TITEL_VERTRAEGE));
	s.stand = GSStoryPage.NewElement(s.vertraege, GSStoryPage.SPET_TEXT, 0, GSText(GSText.STR_KEINE_VERTRAEGE));
}

/** Zeigt ein Angebot. Die drei Plätze entstehen zusammen, damit ihre Reihenfolge stimmt. */
function Liefervertraege::AngebotZeigen(firma, art)
{
	local s = this.seiten[firma], a = this.firmen[firma].angebote[art];
	if (s.plaetze[0] == null) {
		if (a == null) return;
		GSStoryPage.UpdateElement(s.kopf, 0, GSText(GSText.STR_ANGEBOTE));
		for (local i = Art.NAH; i <= Art.NEU; i++) {
			local platz = {};
			platz.text <- GSStoryPage.NewElement(s.angebote, GSStoryPage.SPET_TEXT, 0, GSText(GSText.STR_KEIN_ANGEBOT));
			platz.ziel <- GSStoryPage.NewElement(s.angebote, GSStoryPage.SPET_LOCATION, GSIndustry.GetLocation(a.ziel), GSText(GSText.STR_LEER));
			platz.quelle <- GSStoryPage.NewElement(s.angebote, GSStoryPage.SPET_LOCATION, GSIndustry.GetLocation(a.quelle), GSText(GSText.STR_LEER));
			this.Knopf(firma, s.angebote, GSStoryPage.SPBC_GREEN, GSText.STR_KNOPF_ANNEHMEN, "annehmen", i);
			this.Knopf(firma, s.angebote, GSStoryPage.SPBC_GREY, GSText.STR_KNOPF_ABLEHNEN, "ablehnen", i);
			s.plaetze[i] = platz;
		}
	}
	local platz = s.plaetze[art];
	if (a == null) {
		GSStoryPage.UpdateElement(platz.text, 0, GSText(GSText.STR_KEIN_ANGEBOT));
		return;
	}
	local titel = [GSText.STR_ANGEBOT_NAH, GSText.STR_ANGEBOT_WEIT, GSText.STR_ANGEBOT_NEU][art];
	GSStoryPage.UpdateElement(platz.text, 0, GSText(titel, a.ziel, a.fracht, a.menge, a.praemie / 2, a.praemie, a.praemie));
	GSStoryPage.UpdateElement(platz.ziel, GSIndustry.GetLocation(a.ziel), GSText(GSText.STR_ORT_ZIEL, a.ziel));
	GSStoryPage.UpdateElement(platz.quelle, GSIndustry.GetLocation(a.quelle), GSText(GSText.STR_ORT_QUELLE, a.quelle, a.weg));
}

/** Bringt die Seite der laufenden Verträge und die Zielliste auf den neuen Stand. */
function Liefervertraege::VertraegeZeigen(firma)
{
	local s = this.seiten[firma], vertraege = this.firmen[firma].vertraege;
	local anzahl_neu = vertraege.len() != s.zeilen.len();
	while (s.zeilen.len() > vertraege.len()) {
		local zeile = s.zeilen.pop();
		delete s.knoepfe[zeile.knopf];
		foreach (element in [zeile.knopf, zeile.ort, zeile.stand, zeile.titel]) GSStoryPage.RemoveElement(element);
	}
	foreach (i, v in vertraege) {
		local feld = GSIndustry.GetLocation(v.ziel);
		if (i >= s.zeilen.len()) {
			local zeile = {};
			zeile.titel <- GSStoryPage.NewElement(s.vertraege, GSStoryPage.SPET_TEXT, 0, GSText(GSText.STR_VERTRAG, v.ziel, v.praemie));
			zeile.stand <- GSStoryPage.NewElement(s.vertraege, GSStoryPage.SPET_TEXT, 0, StandDesVertrags(v));
			zeile.ort <- GSStoryPage.NewElement(s.vertraege, GSStoryPage.SPET_LOCATION, feld, GSText(GSText.STR_ORT_ZIEL, v.ziel));
			zeile.knopf <- this.Knopf(firma, s.vertraege, GSStoryPage.SPBC_GREY, GSText.STR_KNOPF_KUENDIGEN, "kuendigen", i);
			s.zeilen.append(zeile);
		} else {
			if (anzahl_neu) {
				GSStoryPage.UpdateElement(s.zeilen[i].titel, 0, GSText(GSText.STR_VERTRAG, v.ziel, v.praemie));
				GSStoryPage.UpdateElement(s.zeilen[i].ort, feld, GSText(GSText.STR_ORT_ZIEL, v.ziel));
			}
			GSStoryPage.UpdateElement(s.zeilen[i].stand, 0, StandDesVertrags(v));
		}
		if (v.anzeige == -1) v.anzeige = GSGoal.New(firma, GSText(GSText.STR_ZIEL, 1 << v.fracht, v.ziel), GSGoal.GT_INDUSTRY, v.ziel);
		GSGoal.SetProgress(v.anzeige, GSText(GSText.STR_FORTSCHRITT, v.geliefert * 100 / v.menge, v.jahr, LAUFZEIT));
	}
	if (anzahl_neu) {
		GSStoryPage.UpdateElement(s.stand, 0, vertraege.len() == 0 ? GSText(GSText.STR_KEINE_VERTRAEGE) : GSText(GSText.STR_LAUFENDE, vertraege.len(), HOECHSTENS));
	}
}
