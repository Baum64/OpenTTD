#!/usr/bin/env python3
"""Ruft deutsche Staedte mit Einwohnerzahl und Koordinaten aus Wikidata ab.

Die Rohantwort liegt danach in cache/ und wird wiederverwendet; --neu fragt
erneut ab. Ergebnis: staedte.json (bereinigt) und pruefbericht.txt.
Wikidata-Daten stehen unter CC0.
"""

import argparse
import datetime
import json
import math
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ORDNER = pathlib.Path(__file__).resolve().parent
ROHDATEI = ORDNER / "cache" / "staedte_roh.json"
AUSGABE = ORDNER / "staedte.json"
BERICHT = ORDNER / "pruefbericht.txt"

ENDPUNKT = "https://query.wikidata.org/sparql"
# Bewusst allgemein gehalten: keine persoenlichen Daten.
USER_AGENT = "city-data-import/1.0 (Python urllib)"

# Zwei kleine Abfragen statt einer grossen: die kombinierte Fassung brach der
# Server mit Fehler 500 ab.
# Auswahl ueber den Amtlichen Gemeindeschluessel (P439). Der Weg ueber den Typ
# "Stadt" (P31) uebersah Staedte wie Aalen, bei denen andere Typen Vorrang haben.
ABFRAGE_AUSWAHL = """
SELECT ?stadt (SAMPLE(?schluessel) AS ?ags) WHERE {
  ?stadt wdt:P439 ?schluessel ; wdt:P17 wd:Q183 ; wdt:P1082 ?ew .
  FILTER(?ew >= 10000)
} GROUP BY ?stadt
"""
MINDESTENS = 10000   # Einwohner; passend zum Filter oben
PAKET = 300          # Staedte je Detailabfrage
# Alle Einwohnerangaben mit Datum und Rang; die Auswertung passiert in Python.
ABFRAGE_DETAILS = """
SELECT ?stadt ?name ?name_mul ?ew ?datum ?rang ?koord ?koordrang ?ende WHERE {
  VALUES ?stadt { %s }
  ?stadt p:P1082 ?angabe .
  ?angabe ps:P1082 ?ew ; wikibase:rank ?rang .
  OPTIONAL { ?angabe pq:P585 ?datum }
  OPTIONAL { ?stadt p:P625 ?ort . ?ort ps:P625 ?koord ; wikibase:rank ?koordrang }
  OPTIONAL { ?stadt wdt:P576 ?ende }
  OPTIONAL { ?stadt rdfs:label ?name FILTER(LANG(?name) = "de") }
  # Gleicht der Name der sprachuebergreifenden Bezeichnung, fehlt "de" oft.
  OPTIONAL { ?stadt rdfs:label ?name_mul FILTER(LANG(?name_mul) = "mul") }
}
"""


def abfragen(abfrage):
    """Schickt eine SPARQL-Abfrage; wiederholt bei voruebergehenden Fehlern."""
    anfrage = urllib.request.Request(
        ENDPUNKT,
        data=urllib.parse.urlencode({"query": abfrage}).encode(),
        headers={"User-Agent": USER_AGENT, "Accept": "application/sparql-results+json"},
    )
    for versuch in range(3):
        try:
            with urllib.request.urlopen(anfrage, timeout=70) as antwort:
                return antwort.read()
        except urllib.error.HTTPError as fehler:
            if fehler.code not in (429, 502, 503, 504) or versuch == 2:
                raise
            warten = fehler.headers.get("Retry-After", "")
            time.sleep(min(int(warten), 60) if warten.isdigit() else 5 * (versuch + 1))


def rohdaten_holen(neu):
    """Liefert die Rohantwort, bevorzugt aus dem lokalen Zwischenspeicher."""
    if ROHDATEI.exists() and not neu:
        print(f"Nutze gespeicherte Antwort: {ROHDATEI}")
        return json.loads(ROHDATEI.read_text(encoding="utf-8"))

    auswahl = json.loads(abfragen(ABFRAGE_AUSWAHL))["results"]["bindings"]
    schluessel = {z["stadt"]["value"].rsplit("/", 1)[1]: z["ags"]["value"] for z in auswahl}
    ids = sorted(schluessel)
    abfrageliste = [ABFRAGE_DETAILS % " ".join("wd:" + i for i in ids[a:a + PAKET])
                    for a in range(0, len(ids), PAKET)]
    with ThreadPoolExecutor(3) as gleichzeitig:  # Wikidata erlaubt hoechstens fuenf
        pakete = [json.loads(p) for p in gleichzeitig.map(abfragen, abfrageliste)]
    daten = {"schluessel": schluessel,
             "results": {"bindings": [z for p in pakete for z in p["results"]["bindings"]]}}
    ROHDATEI.parent.mkdir(exist_ok=True)
    ROHDATEI.write_text(json.dumps(daten, ensure_ascii=False), encoding="utf-8")
    print(f"Neu abgefragt und gespeichert: {ROHDATEI}")
    return daten


def abstand_km(a, b):
    """Grosskreisabstand zweier Staedte in Kilometern."""
    p1, p2 = math.radians(a["breite"]), math.radians(b["breite"])
    dl = math.radians(b["laenge"] - a["laenge"])
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def auswerten(daten, heute, mindestens=MINDESTENS, rahmen=(47.2, 55.1, 5.8, 15.1)):
    """Fasst die Zeilen je Stadt zusammen; liefert (staedte, meldungen)."""
    gruppen = {}
    for zeile in daten["results"]["bindings"]:
        wert = {k: v["value"] for k, v in zeile.items()}
        g = gruppen.setdefault(wert["stadt"].rsplit("/", 1)[1],
                               {"name": wert.get("name") or wert.get("name_mul"), "ende": wert.get("ende"), "ew": set(), "koord": set()})
        rang = wert["rang"].rsplit("#", 1)[1]
        if rang != "DeprecatedRank":
            g["ew"].add((wert.get("datum", "")[:10], rang == "PreferredRank", int(float(wert["ew"]))))
        if "koord" in wert and not wert["koordrang"].endswith("DeprecatedRank"):
            punkt = re.fullmatch(r"Point\(([-\d.eE]+) ([-\d.eE]+)\)", wert["koord"])
            if punkt:
                g["koord"].add((not wert["koordrang"].endswith("PreferredRank"),
                                float(punkt[1]), float(punkt[2])))

    staedte, meldungen = [], []
    for qid, g in gruppen.items():
        kennung = f"{g['name'] or '(ohne Namen)'} [{qid}]"
        # Ein Aufloesungsdatum vor der neuesten Einwohnerzahl ist ein Datenfehler.
        if g["ende"] and g["ende"][:10] >= max((e[0] for e in g["ew"]), default=""):
            meldungen.append(f"AUSGELASSEN {kennung}: aufgeloest am {g['ende'][:10]}")
            continue
        datiert = [e for e in g["ew"] if e[0] and e[0] <= heute.isoformat()]
        if not g["name"] or not g["koord"] or not g["ew"]:
            meldungen.append(f"AUSGELASSEN {kennung}: Name, Koordinate oder Einwohnerzahl fehlt")
            continue
        # Neuestes Datum gewinnt, bei gleichem Datum der bevorzugte Rang.
        stand, _, ew = max(datiert or g["ew"])
        if not stand:
            meldungen.append(f"PRUEFEN {kennung}: Einwohnerzahl {ew} ohne Datum")
        elif int(stand[:4]) < heute.year - 5:
            meldungen.append(f"PRUEFEN {kennung}: neueste Einwohnerzahl ist von {stand}")
        gleiche = {e[2] for e in datiert if e[0] == stand}
        if len(gleiche) > 1 and max(gleiche) > 1.02 * min(gleiche):
            meldungen.append(f"PRUEFEN {kennung}: mehrere Werte zum {stand}: {sorted(gleiche)}, genommen {ew}")
        # Vergleich mit der naechstaelteren Angabe der letzten zehn Jahre davor.
        aeltere = [e for e in datiert if stand and e[0] < stand and int(e[0][:4]) >= int(stand[:4]) - 10]
        if aeltere and not 0.85 <= ew / max(aeltere)[2] <= 1.15:
            meldungen.append(f"PRUEFEN {kennung}: Sprung von {max(aeltere)[2]} ({max(aeltere)[0]}) auf {ew} ({stand})")
        _, laenge, breite = min(g["koord"])
        if not (rahmen[2] <= laenge <= rahmen[3] and rahmen[0] <= breite <= rahmen[1]):
            meldungen.append(f"AUSGELASSEN {kennung}: Koordinate {breite}, {laenge} liegt nicht im Land")
            continue
        if ew < mindestens:
            continue
        staedte.append({"wikidata": qid, "gemeindeschluessel": daten["schluessel"][qid], "name": g["name"], "einwohner": ew, "stand": stand,
                        "breite": breite, "laenge": laenge})

    # Dubletten: gleicher Name in weniger als 15 km Abstand; der groessere Eintrag bleibt.
    staedte.sort(key=lambda s: (-s["einwohner"], s["wikidata"]))
    eindeutig = []
    for s in staedte:
        doppelt = next((e for e in eindeutig if e["name"] == s["name"] and abstand_km(e, s) < 15), None)
        if doppelt:
            meldungen.append(f"DUBLETTE {s['name']} [{s['wikidata']}] entfaellt zugunsten von {doppelt['wikidata']}")
        else:
            eindeutig.append(s)
    return eindeutig, meldungen, len(gruppen)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--neu", action="store_true", help="Wikidata erneut abfragen")
    args = parser.parse_args()

    daten = rohdaten_holen(args.neu)
    abruf = datetime.date.fromtimestamp(ROHDATEI.stat().st_mtime)
    staedte, meldungen, roh = auswerten(daten, abruf)
    if len(staedte) < 1000:
        sys.exit(f"Nur {len(staedte)} Staedte gefunden, das ist unplausibel wenig. Nichts geschrieben.")

    AUSGABE.write_text(json.dumps(staedte, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    kopf = [f"Quelle: Wikidata (CC0), Abruf vom {abruf}",
            f"{roh} Eintraege in der Rohantwort, {len(staedte)} Staedte und Gemeinden ab {MINDESTENS} Einwohnern uebernommen", ""]
    BERICHT.write_text("\n".join(kopf + sorted(meldungen)) + "\n", encoding="utf-8")
    print("\n".join(kopf + sorted(meldungen)))


if __name__ == "__main__":
    main()
