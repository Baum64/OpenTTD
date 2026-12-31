#!/usr/bin/env python3
"""Setzt echte Industriestandorte in ein fertiges Szenario.

Aufruf: industrie_bauen.py [deutschland|niedersachsen|braunschweig] [--nur-importhaefen]
Liest ausgabe/<Region>.scn und schreibt ausgabe/<Region>_industrie.scn. Das Ausgangsszenario
bleibt unveraendert. Nach jedem Lauf von szenario_bauen.sh wiederholen.
Mit --nur-importhaefen kommen nur die Importhaefen in das vorhandene <Region>_industrie.scn, alles andere bleibt.
Braucht gdb und einen Build mit Debug-Infos (RelWithDebInfo) in build/.
"""

import json
import math
import os
import pathlib
import shutil
import subprocess
import sys

import erzeuge_karte as karte

STANDORTE = karte.ORDNER.parent / "wikidata" / "industrie.json"
BUILD = karte.ORDNER.parent.parent / "build"
# Industrienummern des gemaessigten Klimas (src/table/build_industry.h)
TYPEN = {"kraftwerk": 1, "raffinerie": 4, "autowerk": 6, "stahlwerk": 8,
         "kohlebergwerk": 0, "oelfeld": 11, "erzhafen": 18,
         "holzwerk": 2, "wald": 3, "bauernhof": 9, "erzgrube": 18, "kohlehafen": 0,
         "bohrinsel": 5, "holzhafen": 3}
# Importkohle ueber See: Kohlebergwerke mit doppelter Foerderung dort, wo ein schiffbarer Fluss die Karte verlaesst.
# Feste Kartenfelder (x, y), denn der Kartenrand ist in jeder Region ein anderer.
IMPORTHAEFEN = {"braunschweig": {"Elbmuendung": (30, 30), "Aller": (300, 12), "Weser": (542, 18)},
                "nordsee": {"Wilhelmshaven": (221, 323), "Brunsbuettel": (110, 508)}}
# Rohstoffe kommen nach den Werken und weichen ihnen aus: Das Spiel verlangt mehr als 14 Felder Abstand
# zwischen Bergwerk und Kraftwerk, Oelfeld und Raffinerie, Erzmine und Stahlwerk, Wald und Saegewerk,
# Bauernhof und Fabrik. Neue Arten bekommen die hoechste Stufe, damit die uebrigen Standorte bleiben, wo sie sind.
ROHSTOFFE = {"kohlebergwerk", "oelfeld", "erzhafen", "wald", "bauernhof", "erzgrube", "kohlehafen", "bohrinsel", "holzhafen"}
STUFE = {"kohlebergwerk": 1, "oelfeld": 1, "erzhafen": 1, "holzwerk": 2, "wald": 3, "bauernhof": 3,
         "erzgrube": 4, "kohlehafen": 8, "bohrinsel": 9, "holzhafen": 9}
# Mehr Foerderung je Region und Art: Damit laufen kleine Hoefe normal und die grossen doppelt.
MEHR = {"nordsee": {"bauernhof": 2, "erzhafen": 2}}
# Waelder und Agrarregionen sind grosse Flaechen, die Koordinate ist nur ihre Mitte.
UMKREIS = {"wald": 50, "bauernhof": 50}
# Kleine Zentren (kleine_standorte.py) kommen ganz zuletzt: Werke in Stufe 6, Rohstoffe in Stufe 7. Ihre Koordinate ist
# die Stadtmitte, deshalb der groessere Umkreis.
KLEIN_STUFE, KLEIN_UMKREIS = 6, 40
# Auf der Karte nordsee direkt ans Wasser, damit sich Seehandel lohnt.
AM_UFER = {"raffinerie", "erzhafen", "kohlehafen", "holzhafen", "stahlwerk"}
HINWEIS_AB = 8  # Felder Abstand zum echten Standort


def stufe(s):
    if s.get("klein"):
        return KLEIN_STUFE + (s["art"] in ROHSTOFFE)
    return s.get("stufe", STUFE.get(s["art"], 0))


def ufer_felder():
    """Startfelder fuer Werke, die hoechstens drei Felder neben Meer oder schiffbaren Fluessen liegen, ohne einzelne Seen."""
    import schiffstest
    _, wasser = schiffstest.gelaende_lesen()
    offen = {(int(x), int(y)) for x, y in zip(*wasser.nonzero())}
    nah = set()
    while offen:
        teil, rand = set(), [offen.pop()]
        while rand:
            x, y = rand.pop()
            teil.add((x, y))
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n in offen:
                    offen.remove(n)
                    rand.append(n)
        if len(teil) > 1500:
            # Werke sind rund 4 x 4 Felder gross, das Startfeld ist ihre obere Ecke.
            nah |= {(x - a, y - b) for x, y in teil for a in range(-3, 7) for b in range(-3, 7)}
    return [f for f in nah if min(f) >= 0 and f[0] < wasser.shape[0] and f[1] < wasser.shape[1] and not wasser[f]]


def main():
    argumente = [a for a in sys.argv[1:] if a != "--nur-importhaefen"]
    nachtragen = len(argumente) < len(sys.argv) - 1
    region = argumente[0] if argumente else "deutschland"
    if region not in karte.REGIONEN:
        raise SystemExit(f"Unbekannte Region, moeglich sind: {', '.join(karte.REGIONEN)}")
    karte.region_setzen(region)
    arbeit = karte.CACHE / f"industrie_{region}"
    bisher = []
    if nachtragen:
        bisher = json.loads((arbeit / "industrie_ergebnis.json").read_text(encoding="utf-8"))
        if any(e["art"] == "kohlehafen" for e in bisher):
            raise SystemExit("Die Importhaefen stehen schon im Szenario.")
    shutil.rmtree(arbeit, ignore_errors=True)
    arbeit.mkdir(parents=True)
    quelle = f"{region}_industrie.scn" if nachtragen else f"{region}.scn"
    shutil.copy(karte.AUSGABE / quelle, arbeit / "karte.scn")
    (arbeit / "openttd.cfg").write_text("", encoding="utf-8")

    liste = []
    standorte = json.loads(STANDORTE.read_text(encoding="utf-8"))
    if karte.REGION.get("land") == "AUT":
        sys.path.insert(0, str(STANDORTE.parent))
        import standorte_at
        standorte += standorte_at.standorte(json.loads((STANDORTE.parent / "staedte_at.json").read_text(encoding="utf-8")))
    ufer = ufer_felder() if region == "nordsee" else None
    if region == "nordsee":
        sys.path.insert(0, str(STANDORTE.parent))
        import standorte_nordsee
        standorte += standorte_nordsee.standorte(json.loads((STANDORTE.parent / "staedte.json").read_text(encoding="utf-8")))
    for s in [] if nachtragen else sorted(standorte, key=stufe):
        rechts, hoch = karte.NACH_KARTE.transform(s["laenge"], s["breite"])
        # Wie bei den Staedten: x ist die Bildzeile, y die Bildspalte.
        x, y = int((karte.OBEN - hoch) / karte.FELD_M), int((rechts - karte.LINKS) / karte.FELD_M)
        if karte.auf_karte(x, y):
            liste.append({"name": s["name"], "art": s["art"], "typ": TYPEN[s["art"]], "x": x, "y": y,
                          "klein": s.get("klein", False),
                          "umkreis": s["umkreis"] if "umkreis" in s else KLEIN_UMKREIS if s.get("klein") else UMKREIS.get(s["art"], 30 if s["art"] in ROHSTOFFE else 20),
                          # Oelquellen koennen im gemaessigten Klima nur schrumpfen, nie wachsen.
                          "schrumpft": s["art"] not in ("oelfeld", "bohrinsel"),
                          "faktor": (0.5 if s.get("klein") else s.get("faktor", 1)) * MEHR.get(region, {}).get(s["art"], 1)})
    liste += [{"name": f"Importhafen {name}", "art": "kohlehafen", "typ": TYPEN["kohlehafen"], "x": x, "y": y, "klein": False,
               "umkreis": 3 if region == "braunschweig" else 30, "schrumpft": False, "faktor": 2}
              for name, (x, y) in IMPORTHAEFEN.get(region, {}).items()]
    if ufer:
        for s in liste:
            if s["art"] in AM_UFER or s["name"].startswith(("Muehle", "Holzhafen")):
                s["felder"] = sorted((f for f in ufer if math.dist(f, (s["x"] - 2, s["y"] - 2)) < 70), key=lambda f, s=s: math.dist(f, (s["x"] - 2, s["y"] - 2)))
    (arbeit / "industrie.json").write_text(json.dumps(liste, ensure_ascii=False), encoding="utf-8")

    # VS Code als Flatpak: das Spiel ist gegen die Bibliotheken des Hostsystems gebaut.
    host = ["flatpak-spawn", "--host"] if os.path.exists("/.flatpak-info") else []
    befehl = [*host, "env", f"ARBEITSORDNER={arbeit}", "timeout", "300", "gdb", "-q", "-batch",
              "-x", str(karte.ORDNER / "industrie_im_spiel.py"), "--args", str(BUILD / "openttd"),
              "-c", str(arbeit / "openttd.cfg"), "-v", "null:ticks=20", "-s", "null", "-m", "null", "-b", "null",
              "-e", "-g", str(arbeit / "karte.scn")]
    with open(arbeit / "log.txt", "w", encoding="utf-8") as log:
        subprocess.run(befehl, cwd=BUILD, stdout=log, stderr=subprocess.STDOUT, check=False)
    if not (arbeit / "industrie_ergebnis.json").exists():
        raise SystemExit(f"Fehlgeschlagen, siehe {arbeit / 'log.txt'}")
    ergebnis = json.loads((arbeit / "industrie_ergebnis.json").read_text(encoding="utf-8"))

    gebaut = [e for e in ergebnis if e["gebaut"]]
    for e in gebaut:
        e["abstand"] = math.dist(e["gebaut"], (e["x"], e["y"]))
    print(f"{len(gebaut)} von {len(ergebnis)} Standorten gebaut: "
          + ", ".join(f"{sum(e['art'] == a for e in gebaut)} {a}" for a in TYPEN))
    print(f"davon {sum(e['klein'] for e in gebaut)} kleine")
    abstaende = sorted(e["abstand"] for e in gebaut)
    print(f"Abstand zum echten Standort: Median {abstaende[len(abstaende) // 2]:.1f} Felder, groesster {abstaende[-1]:.1f}")
    for e in sorted(gebaut, key=lambda e: -e["abstand"]):
        if e["abstand"] >= (20 if e["klein"] else HINWEIS_AB):
            print(f"  {e['name']} ({e['art']}): {e['abstand']:.1f} Felder, {e['abstand'] * karte.FELD_M / 1000:.1f} km")
    for e in ergebnis:
        if not e["gebaut"]:
            print(f"  KEIN PLATZ: {e['name']} ({e['art']})")
    if nachtragen:
        (arbeit / "industrie_ergebnis.json").write_text(json.dumps(bisher + ergebnis, ensure_ascii=False), encoding="utf-8")
    ziel = karte.AUSGABE / f"{region}_industrie.scn"
    shutil.copy(arbeit / "karte.scn", ziel)
    print("Geschrieben:", ziel)


if __name__ == "__main__":
    main()
