"""Industriestandorte in und um die Steiermark, nach Orten aus staedte_at.json.

Die Zuordnung von Ort und Branche ist von Hand gewaehlt (aus allgemeinem Wissen, nicht einzeln belegt), die Koordinate
ist die des Ortes. Wie bei den deutschen Listen zaehlt der Ort, nicht der heutige Betrieb. Orte mit * sind die grossen
Standorte, die uebrigen starten mit halber Foerderung.
"""

ORTE = {
    "stahlwerk": "Leoben*; Kapfenberg*; Judenburg; Mürzzuschlag; Kindberg",
    "erzgrube": "Eisenerz*; Trofaiach",
    "autowerk": """Graz*; Weiz*; St. Veit an der Glan; Gleisdorf; Villach; Klagenfurt am Wörthersee; Wolfsberg;
        Deutschlandsberg; Kalsdorf bei Graz; Waidhofen an der Ybbs; Vorchdorf""",
    "kraftwerk": "Voitsberg*; Wildon*; Zeltweg*; Sankt Andrä*; Graz; Klagenfurt am Wörthersee; Ternitz",
    "kohlebergwerk": "Köflach*; Fohnsdorf*; Bärnbach; Eibiswald; Wolfsberg; Gloggnitz",
    "holzwerk": "Gratkorn*; Frohnleiten*; Wolfsberg; Liezen; Rottenmann; St. Veit an der Glan; Sankt Ruprecht an der Raab",
    "wald": """Mariazell; Admont; Murau; Neumarkt in der Steiermark; Birkfeld; Deutschlandsberg; Sankt Barbara im Mürztal;
        Waidhofen an der Ybbs; Eberndorf; Trofaiach; Krieglach; Scheifling""",
    "bauernhof": """Feldbach*; Hartberg*; Fürstenfeld; Leibnitz; Mureck; Fehring; Stainz; Gnas; Pöllau; Völkermarkt;
        Sankt Andrä; Knittelfeld""",
}


def standorte(staedte):
    """Liefert die Orte im Format von industrie.json; Orte, die staedte_at.json nicht kennt, werden gemeldet."""
    ort_von = {s["name"]: s for s in staedte}
    liste = []
    for art, orte in ORTE.items():
        for eintrag in (o.strip() for o in orte.split(";")):
            name = eintrag.rstrip("*")
            if name not in ort_von:
                print(f"Ort unbekannt, ausgelassen: {name} ({art})")
                continue
            s = ort_von[name]
            # "klein" steuert Umkreis, Reihenfolge und halbe Foerderung (industrie_bauen.py).
            liste.append({"wikidata": s["wikidata"], "name": name, "art": art, "breite": round(s["breite"], 5),
                          "laenge": round(s["laenge"], 5), "klein": not eintrag.endswith("*"),
                          # Gruben und Waelder liegen oft in steilen Talschluessen: weiter nach ebenem Grund suchen.
                          **({"umkreis": 80} if art in ("erzgrube", "wald") else {})})
    return liste
