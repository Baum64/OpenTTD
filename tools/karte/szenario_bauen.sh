#!/bin/bash
# Baut die Szenarien im echten Spiel. Aufruf: szenario_bauen.sh <Region> [Laeufe] [Minuten]
# Minuten je Kalenderjahr: 12 ist das uebliche Tempo. Hoehere Werte verlangsamen nur den Kalender
# (Datum, neue Fahrzeuge); Fahrzeuge und Wirtschaft laufen gleich schnell weiter.
#   1. Hoehenkarte laden, Fluesse und Seen setzen -> ausgabe/<Region>_ohne_staedte.scn
#   2. Staedte mehrfach importieren, besten Lauf uebernehmen -> ausgabe/<Region>.scn
# Braucht gdb und einen Build mit Debug-Infos (RelWithDebInfo) in build/.
set -eu
hier=$(dirname "$(readlink -f "$0")")
# VS Code als Flatpak: das Spiel ist gegen die Bibliotheken des Hostsystems gebaut.
if [ -e /.flatpak-info ]; then exec flatpak-spawn --host "$hier/szenario_bauen.sh" "$@"; fi

region=${1:?Region fehlt, zum Beispiel deutschland oder niedersachsen}
laeufe=${2:-12}
[ "$region" = niedersachsen ] && standard=60 || standard=12
minuten=${3:-$standard}
[ "$minuten" = 12 ] && zeit=0 || zeit=1  # Zeiteinheit: 0 = Kalender, 1 = Wanduhr
arbeit=$hier/cache/szenario_$region
karte=$hier/ausgabe/$region
# Kartengroesse als Zweierpotenz, aus der Bildbreite im PNG-Kopf gelesen.
bits=$(python3 -c 'import sys; print(int.from_bytes(open(sys.argv[1], "rb").read(20)[16:], "big").bit_length() - 1)' "$karte.png")
rm -rf "$arbeit"
cd "$hier/../../build"

# spiel <Ordner> <Schritt> <Datei> <Startwert>
spiel() {
	export ARBEITSORDNER=$arbeit/$1 SCHRITT=$2 DATEI=$3 STARTWERT=$4 MINUTEN=$minuten
	printf '[game_creation]\nmap_x = %d\nmap_y = %d\nheightmap_rotation = 1\nheightmap_height = 30\namount_of_rivers = 0\n[economy]\ntimekeeping_units = %d\nminutes_per_calendar_year = %d\n' "$bits" "$bits" "$zeit" "$minuten" > "$ARBEITSORDNER/openttd.cfg"
	timeout 110 gdb -q -batch -x "$hier/import_im_spiel.py" --args ./openttd -c "$ARBEITSORDNER/openttd.cfg" \
		-v null:ticks=20 -s null -m null -b null -e -g "$ARBEITSORDNER/$DATEI" > "$ARBEITSORDNER/log.txt" 2>&1
}

mkdir -p "$arbeit/gewaesser"
cp "$karte.png" "$arbeit/gewaesser/karte.png"
cp "${karte}_gewaesser.json" "$arbeit/gewaesser/gewaesser.json"
spiel gewaesser gewaesser karte.png 0 || { tail -5 "$arbeit/gewaesser/log.txt"; exit 1; }
python3 - "$arbeit/gewaesser/gewaesser_ergebnis.json" <<'EOF'
import json, sys
e = json.load(open(sys.argv[1]))
print(f"Gewaesser: {e['gesetzt']} von {e['soll']} Feldern gesetzt, {e['zusaetzlich']} zusaetzlich; "
      f"{e['felsen']} Felsen vor der Kueste entfernt, {e['felsen_uebrig']} uebrig")
sys.exit(e["gesetzt"] != e["soll"] or e["zusaetzlich"] != 0 or e["felsen_uebrig"] != 0)
EOF
cp "$arbeit/gewaesser/karte.png" "${karte}_ohne_staedte.scn"

for ((i = 1; i <= laeufe; i++)); do
	mkdir -p "$arbeit/lauf$i"
	cp "${karte}_ohne_staedte.scn" "$arbeit/lauf$i/karte.scn"
	cp "${karte}_staedte.json" "$arbeit/lauf$i/staedte.json"
	spiel "lauf$i" staedte karte.scn "$i" || true &
	((i % 4)) || wait
done
wait
python3 "$hier/bestes_szenario.py" "$arbeit" "$karte" $((1 << bits))
