"""Kleinere Industriezentren und Foerderorte, nach Orten aus staedte.json.

Fuer Betriebe dieser Groesse hat Wikidata kaum brauchbare Eintraege. Die Zuordnung von Ort und Branche ist deshalb von
Hand gewaehlt (aus allgemeinem Wissen, nicht einzeln belegt), die Koordinate ist die des Ortes. Wie bei den grossen
Standorten zaehlt der Ort, nicht der heutige Betrieb. Neue Orte duerfen ueberall in die Listen; dabei koennen sich aber
Foerdermengen und einzelne Plaetze der anderen kleinen Standorte aendern.
"""

ORTE = {
    # Heizkraftwerke und fruehere Kohlekraftwerke
    "kraftwerk": """
        Flensburg; Kiel; Lübeck; Wolfsburg; Braunschweig; Helmstedt; Stade; Porta Westfalica; Kassel; Göttingen;
        Magdeburg; Dessau-Roßlau; Gräfenhainichen; Halle (Saale); Frankfurt (Oder); Cottbus; Lübbenau/Spreewald; Görlitz; Chemnitz;
        Dresden; Erfurt; Gera; Hagen; Wuppertal; Krefeld; Aschaffenburg; Würzburg; Erlangen; Marktredwitz;
        Ulm; Pforzheim; Besigheim; Rosenheim; Neubrandenburg; Schwerin; Stendal; Lüneburg""",
    # Heide, Emsland, Burghausen usw. stehen schon in der grossen Liste.
    "raffinerie": "Wilhelmshaven; Lehrte; Zeitz; Mannheim; Raunheim; Dinslaken; Würzburg; Lauenburg/Elbe",
    "stahlwerk": """
        Hamburg; Lingen; Burg; Thale; Hennigsdorf; Brandenburg an der Havel; Riesa; Freital; Dortmund; Bochum;
        Hagen; Siegen; Krefeld; Olsberg; Wetzlar; Trier; Kehl; Singen (Hohentwiel); Aalen; Sulzbach-Rosenberg""",
    "autowerk": """
        Kiel; Lübeck; Neumünster; Rostock; Stralsund; Neubrandenburg; Stade; Nordenham; Varel; Papenburg; Nordhorn; Vechta; Diepholz;
        Nienburg/Weser; Celle; Uelzen; Lüneburg; Soltau; Hameln; Hildesheim; Alfeld; Holzminden; Göttingen; Northeim; Goslar; Braunschweig;
        Gifhorn; Helmstedt; Magdeburg; Halberstadt; Wernigerode; Stendal; Dessau-Roßlau; Halle (Saale); Ludwigsfelde; Rathenow; Eberswalde;
        Cottbus; Görlitz; Bautzen; Dresden; Chemnitz; Plauen; Gera; Jena; Gotha; Suhl; Sonneberg; Nordhausen; Sömmerda;
        Bielefeld; Paderborn; Harsewinkel; Lippstadt; Bocholt; Rheine; Lüdenscheid; Remscheid; Düsseldorf; Mönchengladbach; Aachen;
        Baunatal; Fulda; Stadtallendorf; Bad Hersfeld; Hanau; Darmstadt; Koblenz; Kaiserslautern; Saarlouis; Homburg;
        Neckarsulm; Rastatt; Stuttgart; Reutlingen; Göppingen; Heidenheim an der Brenz; Offenburg; Villingen-Schwenningen; Tuttlingen;
        Friedrichshafen; Biberach an der Riß; Ulm; Kempten; Künzelsau; Schweinfurt; Bamberg; Coburg; Hof; Nürnberg; Ansbach; Amberg;
        Donauwörth; Augsburg; Straubing; Passau; Rosenheim; Traunreut""",
    # Kleine und fruehere Reviere
    "kohlebergwerk": """
        Barsinghausen; Bückeburg; Ahlen; Alsdorf; Hückelhoven; Frechen; Homberg (Efze); Hungen; St. Ingbert; Ottweiler;
        Aschersleben; Staßfurt; Bitterfeld-Wolfen; Braunsbedra; Meuselwitz; Zwickau; Oelsnitz/Erzgeb.; Zittau; Senftenberg;
        Lauchhammer; Finsterwalde; Schwandorf; Peißenberg; Penzberg; Miesbach""",
    "oelfeld": """
        Brunsbüttel; Bad Bramstedt; Edemissen; Burgdorf; Gifhorn; Nienburg/Weser; Wolgast; Lübben; Landau in der Pfalz;
        Speyer; Riedstadt; Pfullendorf; Schwabmünchen; Dorfen""",
    "erzhafen": "Rostock",
    "erzgrube": """
        Bad Harzburg; Northeim; Gifhorn; Blankenburg; Oebisfelde-Weferlingen; Marsberg; Warstein; Betzdorf; Haiger; Weilburg;
        Schmalkalden; Saalfeld/Saale; Schwarzenberg/Erzgeb.; Pirna; Pegnitz; Amberg; Geislingen an der Steige; Donaueschingen;
        Herbolzheim; Bad Lauterberg im Harz""",
    # Saegewerke, Holzwerkstoffe, Papier
    "holzwerk": """
        Varel; Papenburg; Walsrode; Uelzen; Verden (Aller); Bremervörde; Uslar; Osterode am Harz; Alfeld; Gardelegen; Hagenow; Güstrow;
        Ribnitz-Damgarten; Templin; Schwedt/Oder; Eilenburg; Torgau; Freiberg; Ilmenau; Bad Salzungen; Bad Berleburg; Meschede;
        Korbach; Eschwege; Lauterbach; Büdingen; Montabaur; Wittlich; Morbach; Pirmasens; Lohr am Main; Buchen;
        Baiersbronn; Titisee-Neustadt; Stockach; Isny im Allgäu; Schongau; Kelheim; Weißenburg in Bayern; Kronach; Cham; Regen;
        Plattling; Traunstein""",
    "wald": """
        Munster; Schneverdingen; Bergen; Wittingen; Bad Harzburg; Clausthal-Zellerfeld; Bad Lauterberg im Harz; Hann. Münden; Holzminden;
        Bad Pyrmont; Friesoythe; Haselünne; Bad Iburg; Rotenburg; Zeven; Bad Segeberg; Mölln; Eckernförde;
        Neustrelitz; Waren; Ludwigslust; Wittstock/Dosse; Bad Belzig; Bad Freienwalde; Spremberg; Kamenz; Marienberg;
        Auerbach/Vogtl.; Zeulenroda-Triebes; Schleusingen; Heilbad Heiligenstadt; Olpe; Winterberg; Gummersbach; Schleiden; Bitburg;
        Boppard; Idar-Oberstein; Bad Wildungen; Schlüchtern; Michelstadt; Bad Kissingen; Freudenstadt; Murrhardt; Schramberg;
        Pegnitz; Roding; Waldkirchen; Füssen; Bad Tölz; Garmisch-Partenkirchen; Ellwangen""",
    "bauernhof": """
        Husum; Heide; Schleswig; Neustadt in Holstein; Bad Oldesloe; Grevesmühlen; Parchim; Demmin; Anklam; Prenzlau;
        Perleberg; Neuruppin; Nauen; Jüterbog; Luckenwalde; Salzwedel; Haldensleben; Wanzleben-Börde; Zerbst/Anhalt; Köthen; Bernburg;
        Oschatz; Döbeln; Großenhain; Löbau; Altenburg; Apolda; Sondershausen; Bad Langensalza;
        Norden; Wittmund; Westerstede; Bassum; Syke; Meppen; Bad Bentheim; Bremervörde;
        Winsen (Luhe); Neustadt am Rübenberge; Peine; Wolfenbüttel; Einbeck; Duderstadt; Burgdorf;
        Coesfeld; Warendorf; Soest; Warburg; Kleve; Geldern; Euskirchen; Jülich; Hofgeismar; Fritzlar; Alsfeld; Limburg an der Lahn;
        Alzey; Bad Kreuznach; Mayen; Merzig; Sinsheim; Bad Mergentheim; Schwäbisch Hall; Ehingen; Bad Waldsee; Donaueschingen; Breisach am Rhein;
        Kitzingen; Haßfurt; Neustadt an der Aisch; Gunzenhausen; Aichach; Dillingen an der Donau; Landau an der Isar; Vilsbiburg;
        Pfarrkirchen; Mühldorf am Inn; Mindelheim; Marktoberdorf; Weiden in der Oberpfalz""",
}


def kleine_standorte(staedte):
    """Liefert die Orte im Format von industrie.json."""
    ort_von = {}
    for s in staedte:
        ort_von.setdefault(s["name"], []).append(s)
    liste = []
    for art, orte in ORTE.items():
        for name in (o.strip() for o in orte.split(";")):
            if len(ort_von.get(name, ())) != 1:
                raise SystemExit(f"{name} ({art}): in staedte.json nicht oder nicht eindeutig vorhanden")
            s = ort_von[name][0]
            liste.append({"wikidata": s["wikidata"], "name": name, "art": art, "breite": round(s["breite"], 5),
                          "laenge": round(s["laenge"], 5), "klein": True})
    return liste
