#!/usr/bin/env python3
"""Ruft fuer Oesterreich Gemeinden (ab 3000 Einwohnern) und Schutzgebiete aus Wikidata ab.

Ergebnis: staedte_at.json und schutzgebiete_at.json, gleicher Aufbau wie die deutschen Dateien. Gemeinden werden ueber die
Gemeindekennziffer (P964) ausgewaehlt. Wikidata-Daten stehen unter CC0.
"""

import datetime
import json

import schutzgebiete_abrufen as schutz
import staedte_abrufen as staedte
from industrie_abrufen import punkt

MINDESTENS = 3000
RAHMEN = (46.3, 49.1, 9.5, 17.2)


def bindungen(abfrage):
    return json.loads(staedte.abfragen(abfrage))["results"]["bindings"]


def main():
    auswahl = bindungen(staedte.ABFRAGE_AUSWAHL.replace("P439", "P964").replace("Q183", "Q40").replace("10000", str(MINDESTENS)))
    schluessel = {z["stadt"]["value"].rsplit("/", 1)[1]: z["ags"]["value"] for z in auswahl}
    ids = sorted(schluessel)
    zeilen = []
    for a in range(0, len(ids), staedte.PAKET):
        zeilen += bindungen(staedte.ABFRAGE_DETAILS % " ".join("wd:" + i for i in ids[a:a + staedte.PAKET]))
    liste, meldungen, _ = staedte.auswerten({"schluessel": schluessel, "results": {"bindings": zeilen}},
                                            datetime.date.today(), MINDESTENS, RAHMEN)
    (staedte.ORDNER / "staedte_at.json").write_text(json.dumps(liste, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(liste)} Gemeinden")

    gebiete = {}
    for art, klasse in schutz.ARTEN.items():
        abfrage = schutz.ABFRAGE % (klasse, schutz.MINDESTFLAECHE_KM2 * 1_000_000)
        for zeile in bindungen(abfrage.replace("Q183", "Q40")):
            w = {k: v["value"] for k, v in zeile.items()}
            qid, ort = w["i"].rsplit("/", 1)[1], punkt(w["koord"])
            flaeche = round(float(w["flaeche"]) / 1_000_000, 2)
            if ort and flaeche <= schutz.GROESSTES_NSG_KM2 * 3 and qid not in gebiete:
                gebiete[qid] = {"wikidata": qid, "name": w["name"], "art": art, "breite": round(ort[0], 5),
                                "laenge": round(ort[1], 5), "flaeche_km2": flaeche}
    liste = sorted(gebiete.values(), key=lambda g: (g["art"], -g["flaeche_km2"], g["name"]))
    (staedte.ORDNER / "schutzgebiete_at.json").write_text(json.dumps(liste, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(liste)} Schutzgebiete")


if __name__ == "__main__":
    main()
