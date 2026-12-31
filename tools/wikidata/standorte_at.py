"""Industriestandorte in und um die Steiermark, nach Orten aus staedte_at.json.

Die Zuordnung von Ort und Branche ist von Hand gewaehlt (aus allgemeinem Wissen, nicht einzeln belegt), die Koordinate
ist die des Ortes. Wie bei den deutschen Listen zaehlt der Ort, nicht der heutige Betrieb. Orte mit * sind die grossen
Standorte, mit ** foerdern sie doppelt, die uebrigen starten mit halber Foerderung. GRUBEN stehen nicht in staedte_at.json,
ihre Koordinaten sind von Hand und ungefaehr.
"""

ORTE = {
    "stahlwerk": "Leoben*; Kapfenberg*; Judenburg; Mürzzuschlag; Kindberg",
    "erzgrube": "Eisenerz**; Trofaiach*",
    "autowerk": """Graz*; Weiz*; St. Veit an der Glan; Gleisdorf; Villach; Klagenfurt am Wörthersee; Wolfsberg;
        Deutschlandsberg; Kalsdorf bei Graz; Waidhofen an der Ybbs; Vorchdorf""",
    "kraftwerk": "Voitsberg*; Wildon*; Zeltweg*; Sankt Andrä*; Graz; Klagenfurt am Wörthersee; Ternitz",
    "kohlebergwerk": "Köflach**; Fohnsdorf**; Bärnbach*; Eibiswald*; Wolfsberg*; Gloggnitz*",
    "holzwerk": "Gratkorn*; Frohnleiten*; Wolfsberg; Liezen; Rottenmann; St. Veit an der Glan; Sankt Ruprecht an der Raab",
    "wald": """Mariazell**; Admont**; Murau**; Neumarkt in der Steiermark*; Birkfeld**; Deutschlandsberg*; Sankt Barbara im Mürztal*;
        Waidhofen an der Ybbs*; Eberndorf*; Trofaiach*; Krieglach*""",
    "bauernhof": """Feldbach**; Hartberg**; Fürstenfeld*; Leibnitz**; Mureck*; Fehring*; Stainz*; Gnas*; Pöllau*; Völkermarkt**;
        Sankt Andrä*; Knittelfeld*""",
}
# Name, Art, Breite, Laenge
GRUBEN = [
    ("Hüttenberg", "erzgrube", 46.94, 14.56), ("Neuberg an der Mürz", "erzgrube", 47.67, 15.60),
    ("Waldenstein", "erzgrube", 46.83, 14.80), ("Radmer", "erzgrube", 47.55, 14.75),
    ("Seegraben", "kohlebergwerk", 47.40, 15.08), ("Ratten", "kohlebergwerk", 47.48, 15.72),
]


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
                          "laenge": round(s["laenge"], 5), "klein": not eintrag.endswith("*"), "faktor": 2 if eintrag.endswith("**") else 1,
                          # In den engen Taelern weiter nach ebenem Grund suchen, fuer Gruben und Waelder am weitesten.
                          "umkreis": 80 if art in ("erzgrube", "wald") else 60})
    liste += [{"wikidata": None, "name": n, "art": a, "breite": b, "laenge": l, "klein": False, "umkreis": 80} for n, a, b, l in GRUBEN]
    return liste
