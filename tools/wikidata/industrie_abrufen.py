#!/usr/bin/env python3
"""Ruft Standorte von Industrie und Rohstoffquellen aus Wikidata ab.

Kohlekraftwerke werden nach Regel gewaehlt (Leistung, nicht stillgelegt). Bei den anderen
Gruppen sind die Typangaben in Wikidata zu lueckenhaft: Dort steht die Auswahl fest in
AUSWAHL, Name und Koordinate kommen aus Wikidata.

Ergebnis: industrie.json. Mit --neu wird erneut abgefragt. Wikidata-Daten stehen unter CC0.
"""

import argparse
import json
import pathlib
import re
import sys

from staedte_abrufen import abfragen

ORDNER = pathlib.Path(__file__).resolve().parent
ROHDATEI = ORDNER / "cache" / "industrie_roh.json"
AUSGABE = ORDNER / "industrie.json"

MINDESTLEISTUNG_MW = 250
# Kraftwerke, die Wikidata noch als Kohlekraftwerk fuehrt, die aber keine Kohle mehr verbrennen.
KEINE_KOHLE = {"Q1144058": "Cuno-Kraftwerk, heute Gaskraftwerk"}

AUSWAHL = {
    "raffinerie": ["Q1349579", "Q117813125", "Q1761694", "Q14524622", "Q15125781", "Q15841584",
                   "Q1782213", "Q1260981", "Q111976857", "Q812511", "Q796891"],
    "stahlwerk": ["Q631839", "Q631845", "Q652442", "Q879223", "Q984953", "Q1202318", "Q1652646",
                  "Q1811251", "Q2329064", "Q1638205", "Q114679470", "Q2430478"],
    "autowerk": ["Q796355", "Q796359", "Q796356", "Q796361", "Q41793815", "Q1921368", "Q23902064",
                 "Q15142918", "Q75327597", "Q878315", "Q1796139", "Q2532300", "Q2532312", "Q2532338",
                 "Q774201", "Q1665931", "Q28966212", "Q5147848", "Q23317"],
    "kohlebergwerk": [
        "Q205775", "Q315371", "Q1674024",                 # Rheinland: Garzweiler, Hambach, Inden
        "Q1119299", "Q1771820", "Q2387880", "Q2387872",   # Lausitz: Welzow, Nochten, Reichwalde, Jaenschwalde
        "Q16968864", "Q16976142", "Q21293233",            # Profen, Schleenhain, Schoeningen
        "Q820480", "Q820488", "Q184113", "Q820470", "Q820462", "Q820471",  # Ruhr
        "Q820465", "Q820490", "Q1549985"],                # Ibbenbueren; Saar: Ensdorf, Goettelborn
    # Teils Oelfelder, teils die Orte, nach denen das Feld heisst (Feld selbst ohne Koordinate).
    "oelfeld": ["Q514150", "Q1715586", "Q897543", "Q621869", "Q808075", "Q374704", "Q633148", "Q1339123"],
    # Eisenerz kommt heute ueber See: Hansaport Hamburg, Bremerhaven, Emden, Europoort Rotterdam.
    "erzhafen": ["Q1583648", "Q850424", "Q883613", "Q1336552"],
}
# Der deutsche Steinkohlebergbau endete 2018. Hier zaehlt der Ort, nicht der heutige Betrieb.
AUCH_STILLGELEGT = {"kohlebergwerk", "oelfeld", "erzhafen"}
# Von Hand ergaenzt (Breite, Laenge), weil Wikidata keine Koordinate nennt.
VON_HAND = {"Q2430478": (51.49, 6.735)}  # Thyssenkrupp Steel Europe, Duisburg-Bruckhausen

ABFRAGE_KRAFTWERKE = """
SELECT ?i ?name ?koord ?mw ?ende ?zustand WHERE {
  ?i wdt:P31/wdt:P279* wd:Q6558431 ; wdt:P17 wd:Q183 ; wdt:P2109 ?mw .
  FILTER(?mw >= %d)
  OPTIONAL { ?i rdfs:label ?name FILTER(LANG(?name) = "de") }
  OPTIONAL { ?i wdt:P625 ?koord }
  OPTIONAL { ?i wdt:P576|wdt:P3999|wdt:P730 ?ende }
  OPTIONAL { ?i wdt:P5817|wdt:P5816 ?z . ?z rdfs:label ?zustand FILTER(LANG(?zustand) = "de") }
}
""" % MINDESTLEISTUNG_MW
# Firmen haben oft nur am Sitz (P159) eine Koordinate; bei den gewaehlten liegt er am Werk.
ABFRAGE_AUSWAHL = """
SELECT ?i ?name ?koord ?sitz ?ende WHERE {
  VALUES ?i { %s }
  OPTIONAL { ?i rdfs:label ?name FILTER(LANG(?name) = "de") }
  OPTIONAL { ?i wdt:P625 ?koord }
  OPTIONAL { ?i p:P159/pq:P625 ?sitz }
  OPTIONAL { ?i wdt:P576|wdt:P3999 ?ende }
}
""" % " ".join("wd:" + q for liste in AUSWAHL.values() for q in liste)


def punkt(text):
    """Liest Breite und Laenge aus einer WKT-Angabe."""
    treffer = re.fullmatch(r"Point\(([-\d.eE]+) ([-\d.eE]+)\)", text or "")
    return (float(treffer[2]), float(treffer[1])) if treffer else None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--neu", action="store_true", help="Wikidata erneut abfragen")
    if parser.parse_args().neu or not ROHDATEI.exists():
        roh = [json.loads(abfragen(a))["results"]["bindings"] for a in (ABFRAGE_KRAFTWERKE, ABFRAGE_AUSWAHL)]
        ROHDATEI.parent.mkdir(exist_ok=True)
        ROHDATEI.write_text(json.dumps(roh, ensure_ascii=False), encoding="utf-8")
    zeilen = [z for paket in json.loads(ROHDATEI.read_text(encoding="utf-8")) for z in paket]

    art_von = {q: art for art, liste in AUSWAHL.items() for q in liste}
    werke, ausgelassen = {}, {}
    for zeile in zeilen:
        w = {k: v["value"] for k, v in zeile.items()}
        qid = w["i"].rsplit("/", 1)[1]
        name, art = w.get("name", qid), art_von.get(qid, "kraftwerk")
        ort = VON_HAND.get(qid) or punkt(w.get("koord")) or punkt(w.get("sitz"))
        if qid in KEINE_KOHLE:
            ausgelassen[qid] = KEINE_KOHLE[qid]
        elif art not in AUCH_STILLGELEGT and (w.get("ende") or w.get("zustand") in ("stillgelegt", "abgerissen oder zerstört")):
            ausgelassen[qid] = f"{name}: stillgelegt"
        elif not ort or not (47.2 <= ort[0] <= 55.1 and 4.0 <= ort[1] <= 15.1):
            ausgelassen[qid] = f"{name}: keine brauchbare Koordinate"
        elif float(w.get("mw", 0)) > 6000:
            ausgelassen[qid] = f"{name}: Leistung {w['mw']} unplausibel, vermutlich andere Einheit"
        else:
            alt = werke.get(qid, {})
            werke[qid] = {"wikidata": qid, "name": name, "art": art,
                          "breite": round(ort[0], 5), "laenge": round(ort[1], 5)}
            if "mw" in w:
                werke[qid]["leistung_mw"] = max(float(w["mw"]), alt.get("leistung_mw", 0))
    for qid in ausgelassen:
        werke.pop(qid, None)
    fehlend = set(art_von) - set(werke) - set(ausgelassen)
    if fehlend or len(werke) < 50:
        sys.exit(f"Unvollstaendige Antwort ({len(werke)} Werke, ohne Treffer: {sorted(fehlend)}). Nichts geschrieben.")

    liste = sorted(werke.values(), key=lambda s: (s["art"], -s.get("leistung_mw", 0), s["name"]))
    AUSGABE.write_text(json.dumps(liste, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for art in ("kraftwerk", *AUSWAHL):
        namen = [s["name"] for s in liste if s["art"] == art]
        print(f"{art}: {len(namen)} - {', '.join(namen)}")
    print("Ausgelassen:", "; ".join(sorted(ausgelassen.values())))


if __name__ == "__main__":
    main()
