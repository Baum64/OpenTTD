"""Vergleicht die Importlaeufe von szenario_bauen.sh und uebernimmt den besten."""

import json
import pathlib
import shutil
import sys

arbeit, karte, zeilen, spalten = pathlib.Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
soll = {s["name"]: s for s in json.loads(pathlib.Path(karte + "_staedte.json").read_text(encoding="utf-8"))}
laeufe = []
for ordner in sorted(arbeit.glob("lauf*"), key=lambda p: int(p.name[4:])):
    szenario = ordner / "karte.scn"
    if not (ordner / "staedte_ergebnis.json").exists() or szenario.read_bytes()[:4] not in (b"OTTX", b"OTTZ", b"OTTS"):
        print(f"{ordner.name}: fehlgeschlagen, siehe {ordner / 'log.txt'}")
        continue
    e = json.loads((ordner / "staedte_ergebnis.json").read_text(encoding="utf-8"))
    anteil = {s["name"]: s["population"] / soll[s["name"]]["population"] for s in e["staedte"]}
    versatz = max(max(abs(s["x"] - int(soll[s["name"]]["x"] * (zeilen - 1))), abs(s["y"] - int(soll[s["name"]]["y"] * (spalten - 1))))
                  for s in e["staedte"])
    klein = {n: a for n, a in anteil.items() if a < 0.9}
    print(f"{ordner.name}: {len(anteil)}/{len(soll)} Staedte, {e['schilder']} Schilder, {e['ueberbrueckt']} Flussfelder bebaut, groesster Versatz {versatz} Felder, "
          "zu klein: " + (", ".join(f"{n} {a:.0%}" for n, a in klein.items()) or "keine"))
    verlust = sum(1 - min(a, 1) for a in anteil.values()) + 10 * (len(soll) - len(anteil))
    laeufe.append((verlust, ordner.name, szenario))
if not laeufe:
    sys.exit("Kein Lauf erfolgreich")
_, name, szenario = min(laeufe)
shutil.copy(szenario, karte + ".scn")
print(f"Uebernommen: {name} -> {karte}.scn")
