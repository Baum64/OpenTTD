#!/usr/bin/env python3
"""Ruft Standorte von Industrie und Rohstoffquellen aus Wikidata ab.

Kohlekraftwerke werden nach Regel gewaehlt (Leistung, nicht stillgelegt). Bei den anderen
Gruppen sind die Typangaben in Wikidata zu lueckenhaft: Dort steht die Auswahl fest in
AUSWAHL, Name und Koordinate kommen aus Wikidata. Kleinere Zentren stehen nach Orten in kleine_standorte.py
und brauchen staedte.json.

Ergebnis: industrie.json. Mit --neu wird erneut abgefragt. Wikidata-Daten stehen unter CC0.
"""

import argparse
import json
import pathlib
import re
import sys

from kleine_standorte import kleine_standorte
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
    # Heimisches Eisenerz: Konrad, Haverlahwiese, Lengede-Broistedt, Buelten-Adenstedt, Damme, Wohlverwahrt-Nammen.
    "erzgrube": ["Q1312814", "Q1378960", "Q1399006", "Q1549881", "Q1312826", "Q113994362"],
    # Orte mit grossen Saege- und Holzwerkstoffwerken. Unter "Saegewerk" fuehrt Wikidata fast nur alte Muehlen.
    "holzwerk": [
        "Q7030", "Q5642", "Q15977", "Q703670", "Q503181", "Q3771",  # Wismar, Brilon, Meppen, Nettgau, Herzberg, Guetersloh
        "Q311543", "Q572615", "Q8730", "Q506108",                   # Baruth, Beeskow, Lampertswalde, Kodersdorf
        "Q529842", "Q1464629", "Q625281",                           # Creuzburg, Friesau, Bromskirchen
        "Q519663", "Q494299", "Q547170", "Q278312", "Q507412",      # Koesching, Landsberg, Ploessberg, Vilshofen, Wilburgstetten
        "Q83215", "Q506856", "Q539645"],                            # Oberrot, Hausach, Leutkirch
    "wald": [
        "Q4186", "Q72949", "Q875908", "Q311124", "Q457147", "Q896176", "Q328764",  # Harz, Solling, Goehrde, Lueneburger Heide, Deister, Elm, Huemmling
        "Q179378", "Q109773", "Q31553414", "Q4219", "Q152356", "Q311234",  # Reinhardswald, Teutoburger, Arnsberger Wald, Rothaar, Eifel, Hunsrueck
        "Q640966", "Q158884", "Q317074", "Q148988", "Q182470", "Q8359",    # Westerwald, Taunus, Vogelsberg, Rhoen, Spessart, Odenwald
        "Q707004", "Q4204", "Q481600", "Q4207", "Q685984", "Q157728",      # Pfaelzerwald, Schwarzwald, Schoenbuch, Bayerischer, Oberpfaelzer Wald, Fichtelgebirge
        "Q282737", "Q15079119", "Q4210", "Q4198", "Q731001",               # Frankenwald, Steigerwald, Thueringer Wald, Erzgebirge, Ebersberg
        "Q821486", "Q1107636", "Q896078", "Q13218918", "Q1426692",         # Flaeming, Colbitz, Duebener Heide, Schorfheide, Muskauer Heide
        "Q1582233", "Q510383"],                                            # Rostocker Heide, Sachsenwald
    "bauernhof": [
        "Q1618449", "Q883889", "Q375953", "Q149731", "Q523001",            # Hildesheimer Boerde, Calenberg, Altes Land, Wendland, Hadeln
        "Q165269", "Q176279", "Q320641", "Q1700", "Q896058", "Q445609",    # Ostfriesland, Rheiderland, Oldenb. Muensterland, Muensterland, Hellweg, Niederrhein
        "Q446478", "Q442655", "Q316858", "Q338635", "Q26577",              # Magdeburger Boerde, Altmark, Prignitz, Uckermark, Oderbruch
        "Q32002824", "Q506043", "Q149861", "Q20741",                       # Fehmarn, Angeln, Dithmarschen, Eiderstedt
        "Q701658", "Q3237", "Q1776776", "Q567318", "Q316444", "Q2122845",  # Seenplatte, Ruegen, Kluetz, Thueringer Becken, Goldene Aue, Querfurt
        "Q702755", "Q22602", "Q835695", "Q1623749", "Q2013591",            # Wetterau, Vorderpfalz, Kraichgau, Hohenlohe, Ochsenfurt
        "Q538553", "Q1558873", "Q707665", "Q169276", "Q445702", "Q692712"],  # Ries, Gaeuboden, Hallertau, Allgaeu, Oberschwaben, Hegau
}
# Der deutsche Steinkohlebergbau endete 2018. Hier zaehlt der Ort, nicht der heutige Betrieb.
AUCH_STILLGELEGT = {"kohlebergwerk", "oelfeld", "erzhafen", "erzgrube", "holzwerk", "wald", "bauernhof"}
# Von Hand ergaenzt (Breite, Laenge), weil Wikidata keine Koordinate nennt.
VON_HAND = {"Q2430478": (51.49, 6.735)}  # Thyssenkrupp Steel Europe, Duisburg-Bruckhausen
# Ganz ohne brauchbaren Eintrag in Wikidata, Koordinate ungefaehr und von Hand. "stufe" stellt sie beim Bauen ans Ende,
# damit die uebrigen Standorte bleiben, wo sie sind (industrie_bauen.py).
OHNE_WIKIDATA = [{"wikidata": None, "name": "Holborn Europa Raffinerie", "art": "raffinerie", "breite": 53.474, "laenge": 9.968,
                  "stufe": 5}]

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
            if alt and art in ("holzwerk", "wald", "bauernhof"):  # mehrere Koordinaten: immer dieselbe nehmen
                ort = min(ort, (alt["breite"], alt["laenge"]))
            werke[qid] = {"wikidata": qid, "name": name, "art": art,
                          "breite": round(ort[0], 5), "laenge": round(ort[1], 5)}
            if "mw" in w:
                werke[qid]["leistung_mw"] = max(float(w["mw"]), alt.get("leistung_mw", 0))
    for qid in ausgelassen:
        werke.pop(qid, None)
    fehlend = set(art_von) - set(werke) - set(ausgelassen)
    if fehlend or len(werke) < 50:
        sys.exit(f"Unvollstaendige Antwort ({len(werke)} Werke, ohne Treffer: {sorted(fehlend)}). Nichts geschrieben.")

    liste = sorted([*werke.values(), *OHNE_WIKIDATA], key=lambda s: (s["art"], -s.get("leistung_mw", 0), s["name"]))
    kleine = kleine_standorte(json.loads((ORDNER / "staedte.json").read_text(encoding="utf-8")))
    liste += sorted(kleine, key=lambda s: (s["art"], s["name"]))
    AUSGABE.write_text(json.dumps(liste, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for art in ("kraftwerk", *AUSWAHL):
        namen = [s["name"] for s in liste if s["art"] == art and not s.get("klein")]
        print(f"{art}: {len(namen)}, dazu {sum(s['art'] == art for s in kleine)} kleine - {', '.join(namen)}")
    print("Ausgelassen:", "; ".join(sorted(ausgelassen.values())))


if __name__ == "__main__":
    main()
