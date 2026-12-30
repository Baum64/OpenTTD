#!/usr/bin/env python3
"""Baut die Preis-Erweiterung und setzt sie in eine Kopie des Industrie-Szenarios ein.

Aufruf: preise_einsetzen.py [niedersachsen|deutschland]
Schreibt nach tools/karte/cache/preise_<Region>/ (karte.scn und preise.grf), ausgabe/ bleibt unveraendert.
Danach testen: liefertest.py <Region> --preise und zugtest.py <Region> --preise
"""

import json
import os
import pathlib
import shutil
import subprocess
import sys

HIER = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent / "karte"))
import erzeuge_karte as karte  # noqa: E402

BUILD = HIER.parents[1] / "build"
NEWGRFS = HIER.parents[1] / "media" / "newgrf" / "newgrf.cfg"  # die fest eingebauten bleiben im Szenario


def main():
    region = sys.argv[1] if len(sys.argv) > 1 else "niedersachsen"
    if region not in karte.REGIONEN:
        raise SystemExit(f"Unbekannte Region, moeglich sind: {', '.join(karte.REGIONEN)}")
    arbeit = karte.CACHE / f"preise_{region}"
    shutil.rmtree(arbeit, ignore_errors=True)
    (arbeit / "newgrf").mkdir(parents=True)
    grf = arbeit / "newgrf" / "preise.grf"
    subprocess.run([sys.executable, "-c", "from nml.main import run; run()", "--grf", str(grf), "--lang-dir", str(HIER / "lang"),
                    "--cache-dir", str(arbeit / "nml"), str(HIER / "preise.nml")], cwd=arbeit, check=True)
    # Ohne das Paket "Transportkosten": Es aendert dieselben Preise.
    liste = "".join(z for z in NEWGRFS.read_text(encoding="utf-8").splitlines(True) if not z.startswith(("4C445003", "4C445004")))
    shutil.copy(karte.AUSGABE / f"{region}_industrie.scn", arbeit / "karte.scn")
    (arbeit / "openttd.cfg").write_text("[network]\nparticipate_survey = no\n" + liste
                                         + "preise.grf = \n", encoding="utf-8")

    host = ["flatpak-spawn", "--host"] if os.path.exists("/.flatpak-info") else []
    with open(arbeit / "log.txt", "w", encoding="utf-8") as log:
        subprocess.run([*host, "env", f"ARBEITSORDNER={arbeit}", "timeout", "110", "gdb", "-q", "-batch",
                        "-x", str(HIER / "preise_im_spiel.py"), "--args", str(BUILD / "openttd"),
                        "-c", str(arbeit / "openttd.cfg"), "-v", "null:ticks=20", "-s", "null", "-m", "null", "-b", "null",
                        "-e", "-g", str(arbeit / "karte.scn")], cwd=BUILD, stdout=log, stderr=subprocess.STDOUT, check=False)
    if not (arbeit / "preise.json").exists():
        raise SystemExit(f"Fehlgeschlagen, siehe {arbeit / 'log.txt'}")
    werte = json.loads((arbeit / "preise.json").read_text(encoding="utf-8"))
    print(f"{'Preis im Spiel':<24}{'vorher':>10}{'nachher':>10}  Faktor")
    for name, alt in werte["vorher"].items():
        neu = werte["nachher"][name]
        print(f"{name:<24}{alt:>10}{neu:>10}  {neu / alt:.2f}")
    print("Geschrieben:", arbeit / "karte.scn")


if __name__ == "__main__":
    main()
