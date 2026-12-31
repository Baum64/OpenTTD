#!/usr/bin/env python3
"""Setzt die fest eingebauten NewGRFs in fertige Szenarien ein: media/newgrf/newgrf.cfg, in Karten ausser Braunschweig
newgrf_klassisch.cfg.

Aufruf: newgrf_einsetzen.py [--ziel ORDNER] [Szenario ...]    zum Beispiel: newgrf_einsetzen.py niedersachsen
Ohne Namen werden alle Szenarien ohne Industrie aus ausgabe/ bearbeitet. Gelaende und Staedte bleiben, wie sie sind; das
Skript prueft das im Spiel und liest das gespeicherte Szenario zur Kontrolle neu ein. Erst dann ersetzt es die Datei.

Szenarien mit Industrie danach mit industrie_bauen.py neu bauen: Schon gesetzte Werke behalten die alten Frachtfaecher,
OpenGFX+ Industries belegt sie anders, und das Stahlwerk erzeugt dann keinen Stahl.
Ausnahme: Reine Preispakete am Ende der Liste gehen auch dort, zum Beispiel: newgrf_einsetzen.py braunschweig_industrie
szenario_bauen.sh ruft dieses Skript selbst auf.
Braucht gdb, einen Build mit Debug-Infos (RelWithDebInfo) in build/ und vorher: ninja -C build newgrf_files
"""

import argparse
import concurrent.futures
import json
import os
import pathlib
import shutil
import subprocess

HIER = pathlib.Path(__file__).resolve().parent
BUILD = HIER.parents[1] / "build"
LISTEN = HIER.parents[1] / "media" / "newgrf"
KOPF = "[network]\nparticipate_survey = no\n"


def liste_lesen(name):
    """NewGRF-Liste fuer eine Region oder ein Szenario."""
    datei = "newgrf.cfg" if name.startswith(("braunschweig", "nordsee", "steiermark")) else "newgrf_klassisch.cfg"
    return (LISTEN / datei).read_text(encoding="utf-8")


def spiel(arbeit, schritt, einstellungen):
    """Laesst newgrf_im_spiel.py im Szenario-Editor laufen und liefert dessen Ergebnis."""
    (arbeit / f"{schritt}.cfg").write_text(einstellungen, encoding="utf-8")
    # VS Code als Flatpak: das Spiel ist gegen die Bibliotheken des Hostsystems gebaut.
    host = ["flatpak-spawn", "--host", f"--directory={BUILD}"] if os.path.exists("/.flatpak-info") else []
    with open(arbeit / f"{schritt}.txt", "w", encoding="utf-8") as log:
        subprocess.run([*host, "env", f"ARBEITSORDNER={arbeit}", f"SCHRITT={schritt}", "timeout", "110", "gdb", "-q", "-batch",
                        "-x", str(HIER / "newgrf_im_spiel.py"), "--args", "./openttd", "-c", str(arbeit / f"{schritt}.cfg"),
                        "-v", "null:ticks=20", "-s", "null", "-m", "null", "-b", "null", "-e", "-g", str(arbeit / "karte.scn")],
                       cwd=BUILD, stdout=log, stderr=subprocess.STDOUT, check=False)
    ergebnis = arbeit / f"{schritt}.json"
    if not ergebnis.exists():
        raise RuntimeError(f"Fehlgeschlagen, siehe {arbeit / f'{schritt}.txt'}")
    return json.loads(ergebnis.read_text(encoding="utf-8"))


def einsetzen(name, ziel):
    arbeit = HIER / "cache" / "newgrf" / name
    shutil.rmtree(arbeit, ignore_errors=True)
    arbeit.mkdir(parents=True)
    shutil.copy(HIER / "ausgabe" / f"{name}.scn", arbeit / "karte.scn")
    liste = liste_lesen(name)
    soll = [z.split("|")[0].upper() for z in liste.splitlines() if "|" in z and not z.startswith(";")]
    davor = spiel(arbeit, "einsetzen", KOPF + liste)
    # Ohne NewGRF-Liste in der openttd.cfg: Was jetzt aktiv ist, steht wirklich im Szenario.
    danach = spiel(arbeit, "pruefen", KOPF)
    if danach["newgrfs"] != soll:
        raise RuntimeError(f"{name}: NewGRFs nicht vollstaendig aktiv: {danach['newgrfs']}")
    for was in ("staedte", "gelaende", "industrien"):
        if davor[was] != danach[was]:
            raise RuntimeError(f"{name}: {was} hat sich geaendert")
    ziel.mkdir(parents=True, exist_ok=True)
    shutil.copy(arbeit / "karte.scn", ziel / f"{name}.scn")
    return f"{name}: {len(soll)} NewGRFs aktiv, Gelaende und {len(danach['staedte'])} Staedte unveraendert"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ziel", type=pathlib.Path, default=HIER / "ausgabe")
    p.add_argument("szenario", nargs="*")
    a = p.parse_args()
    namen = a.szenario or sorted(f.stem for f in (HIER / "ausgabe").glob("*.scn") if not f.stem.endswith("_industrie"))
    with concurrent.futures.ThreadPoolExecutor(3) as gleichzeitig:
        for zeile in gleichzeitig.map(lambda n: einsetzen(n, a.ziel.resolve()), namen):
            print(zeile, flush=True)


if __name__ == "__main__":
    main()
