"""Zusaetzliche Standorte nur fuer die Karte nordsee: Seehandel und Landwirtschaft.

Auswahl von Hand (aus allgemeinem Wissen, nicht einzeln belegt). ORTE nehmen die Koordinate des Ortes aus staedte.json,
KUESTE nennt ungefaehre Koordinaten am Ufer. Als "autowerk" (Fabrik im Spiel) stehen hier Molkereien, Muehlen und
Fleischwerke: Sie nehmen Getreide und Vieh an.
Nord- und Ostsee sind auf der Karte nicht verbunden, deshalb hat Luebeck eigene Importhaefen.
"""

ORTE = {
    # * = grosser Standort, sonst halbe Foerderung; MEHR in industrie_bauen.py verdoppelt alle Hoefe.
    "bauernhof": """Aurich*; Leer*; Wiesmoor; Großefehn; Jever*; Schortens; Friesoythe; Cloppenburg*; Lohne; Ganderkesee;
        Wildeshausen; Twistringen; Achim; Zeven*; Buxtehude; Geestland*; Itzehoe*; Bad Segeberg*;
        Eutin*; Ratzeburg; Lüneburg; Uelzen; Walsrode; Rastede; Ludwigslust; Hagenow; Schwerin""",
    "autowerk": "Cuxhaven*; Zeven; Aurich; Cloppenburg*; Itzehoe; Bad Segeberg; Eutin; Verden (Aller); Schwerin*; Salzwedel; Westerstede; Heide",
}
# Name, Art, Breite, Laenge, Foerderung (1 = normal)
KUESTE = [
    ("Mittelplate", "bohrinsel", 54.02, 8.62, 1), ("Borkum Riff", "bohrinsel", 53.80, 6.75, 1),
    ("Juister Riff", "bohrinsel", 53.90, 7.25, 1), ("Helgolaender Bucht", "bohrinsel", 54.08, 7.95, 1),
    ("Schwedeneck", "bohrinsel", 54.12, 11.10, 1),  # Ostsee, in Wirklichkeit vor Kiel
    ("Bremen-Oslebshausen", "raffinerie", 53.14, 8.72, 1), ("Emden", "raffinerie", 53.34, 7.17, 1),
    ("Luebeck-Siems", "raffinerie", 53.91, 10.80, 1),
    ("Nordenham", "erzhafen", 53.49, 8.48, 1), ("Wismar", "erzhafen", 53.93, 11.42, 1),
    ("Luebeck-Herrenwyk", "stahlwerk", 53.93, 10.86, 1), ("Emden", "kraftwerk", 53.36, 7.22, 1),
    ("Holzhafen Brake", "holzhafen", 53.34, 8.47, 2), ("Holzhafen Cuxhaven", "holzhafen", 53.86, 8.60, 2),
    ("Holzhafen Neustadt", "holzhafen", 54.09, 10.83, 2), ("Emden", "holzwerk", 53.38, 7.05, 1), ("Hamburg", "holzwerk", 53.52, 9.80, 1),
    ("Otterndorf", "bauernhof", 53.81, 8.90, 0.5), ("Meldorf", "bauernhof", 54.09, 9.07, 0.5), ("Ploen", "bauernhof", 54.16, 10.42, 0.5),
    ("Luechow", "bauernhof", 52.97, 11.15, 1), ("Wittenburg", "bauernhof", 53.51, 11.07, 0.5),
    ("Muehle Brake", "autowerk", 53.31, 8.50, 1), ("Muehle Hamburg", "autowerk", 53.56, 9.72, 1),
    ("Muehle Wilhelmshaven", "autowerk", 53.50, 8.03, 1),
]


def standorte(staedte):
    """Liefert die Standorte im Format von industrie.json; unbekannte Orte werden gemeldet."""
    ort_von = {s["name"]: s for s in reversed(staedte)}
    liste = []
    for art, orte in ORTE.items():
        for eintrag in (" ".join(o.split()) for o in orte.split(";")):
            name = eintrag.rstrip("*")
            if name not in ort_von:
                print(f"Ort unbekannt, ausgelassen: {name} ({art})")
                continue
            s = ort_von[name]
            liste.append({"wikidata": s["wikidata"], "name": name, "art": art, "breite": s["breite"], "laenge": s["laenge"],
                          "klein": not eintrag.endswith("*")})
    return liste + [{"wikidata": None, "name": n, "art": a, "breite": b, "laenge": l, "klein": False, "faktor": f, "umkreis": 40}
                    for n, a, b, l, f in KUESTE]
