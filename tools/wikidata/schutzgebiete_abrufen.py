#!/usr/bin/env python3
"""Ruft Nationalparks und grosse Naturschutzgebiete in Deutschland aus Wikidata ab.

Wikidata kennt nur Mittelpunkt und Flaeche, keine Grenzen. Kleinere Gebiete als MINDESTFLAECHE_KM2 waeren
auf der Karte nur wenige Felder gross und bleiben weg.

Ergebnis: schutzgebiete.json. Mit --neu wird erneut abgefragt. Wikidata-Daten stehen unter CC0.
"""

import argparse
import concurrent.futures
import json
import pathlib
import sys

from industrie_abrufen import punkt
from staedte_abrufen import abfragen

ORDNER = pathlib.Path(__file__).resolve().parent
ROHDATEI = ORDNER / "cache" / "schutzgebiete_roh.json"
AUSGABE = ORDNER / "schutzgebiete.json"
MINDESTFLAECHE_KM2 = 5
GROESSTES_NSG_KM2 = 700  # darueber liegen nur Meeresgebiete
# Flaeche in Wikidata offensichtlich um ein Vielfaches zu gross (Hektar als Quadratkilometer oder Aehnliches).
FALSCHE_FLAECHE = {"Q55745627", "Q61890264", "Q61896084", "Q1384798", "Q128841291", "Q61761878"}

# Klassen: Q46169 = Nationalpark (auch Unterklassen), Q759421 = Naturschutzgebiet.
# Getrennte Abfragen, zusammen dauern sie dem Server zu lange.
ARTEN = {"nationalpark": "wdt:P31/wdt:P279* wd:Q46169", "naturschutzgebiet": "wdt:P31 wd:Q759421"}
# psn liefert die Flaeche immer in Quadratmetern.
ABFRAGE = """
SELECT ?i ?name ?koord ?flaeche WHERE {
  ?i %s ; wdt:P17 wd:Q183 ; wdt:P625 ?koord ; rdfs:label ?name ;
     p:P2046/psn:P2046/wikibase:quantityAmount ?flaeche .
  FILTER(LANG(?name) = "de" && ?flaeche >= %d)
  FILTER NOT EXISTS { ?i wdt:P576 ?ende }
}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--neu", action="store_true", help="Wikidata erneut abfragen")
    if parser.parse_args().neu or not ROHDATEI.exists():
        ROHDATEI.parent.mkdir(exist_ok=True)
        with concurrent.futures.ThreadPoolExecutor() as gleichzeitig:
            antworten = gleichzeitig.map(lambda k: abfragen(ABFRAGE % (k, MINDESTFLAECHE_KM2 * 1_000_000)), ARTEN.values())
            roh = {art: json.loads(a)["results"]["bindings"] for art, a in zip(ARTEN, antworten)}
        ROHDATEI.write_text(json.dumps(roh, ensure_ascii=False), encoding="utf-8")
    gebiete, ausgelassen = {}, set()
    roh = json.loads(ROHDATEI.read_text(encoding="utf-8"))
    for art, zeile in ((art, zeile) for art in ARTEN for zeile in roh[art]):
        w = {k: v["value"] for k, v in zeile.items()}
        qid, ort = w["i"].rsplit("/", 1)[1], punkt(w["koord"])
        flaeche = round(float(w["flaeche"]) / 1_000_000, 2)
        if not ort or not (47.2 <= ort[0] <= 55.1 and 5.8 <= ort[1] <= 15.1):
            ausgelassen.add(f"{w['name']}: keine brauchbare Koordinate")
            continue
        if qid in FALSCHE_FLAECHE:
            ausgelassen.add(f"{w['name']}: Flaeche {flaeche} km2 falsch")
            continue
        if art == "naturschutzgebiet" and flaeche > GROESSTES_NSG_KM2:
            ausgelassen.add(f"{w['name']}: {flaeche} km2, Meeresgebiet")
            continue
        alt = gebiete.get(qid)
        if alt:  # mehrere Angaben: immer dieselbe nehmen
            ort = min(ort, (alt["breite"], alt["laenge"]))
            flaeche = max(flaeche, alt["flaeche_km2"])
            art = min(art, alt["art"])  # alphabetisch: "nationalpark" geht vor
        gebiete[qid] = {"wikidata": qid, "name": w["name"], "art": art,
                        "breite": round(ort[0], 5), "laenge": round(ort[1], 5), "flaeche_km2": flaeche}
    liste = sorted(gebiete.values(), key=lambda g: (g["art"], -g["flaeche_km2"], g["name"]))
    parks = [g["name"] for g in liste if g["art"] == "nationalpark"]
    if len(parks) < 16 or len(liste) < 500:
        sys.exit(f"Unvollstaendige Antwort ({len(parks)} Nationalparks, {len(liste)} Gebiete). Nichts geschrieben.")
    AUSGABE.write_text(json.dumps(liste, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(parks)} Nationalparks: {', '.join(parks)}")
    print(f"{len(liste) - len(parks)} Naturschutzgebiete ab {MINDESTFLAECHE_KM2} km2")
    print("Ausgelassen:", "; ".join(sorted(ausgelassen)) or "keine")


if __name__ == "__main__":
    main()
