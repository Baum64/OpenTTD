#!/bin/bash
# Baut die Szenarien im echten Spiel. Aufruf: szenario_bauen.sh [Laeufe]
#   1. Hoehenkarte laden, Fluesse und Seen setzen -> ausgabe/deutschland_ohne_staedte.scn
#   2. Staedte mehrfach importieren, besten Lauf uebernehmen -> ausgabe/deutschland.scn
# Braucht gdb und einen Build mit Debug-Infos (RelWithDebInfo) in build/.
set -eu
hier=$(dirname "$(readlink -f "$0")")
# VS Code als Flatpak: das Spiel ist gegen die Bibliotheken des Hostsystems gebaut.
if [ -e /.flatpak-info ]; then exec flatpak-spawn --host "$hier/szenario_bauen.sh" "$@"; fi

laeufe=${1:-12}
arbeit=$hier/cache/szenario
rm -rf "$arbeit"
cd "$hier/../../build"

# spiel <Ordner> <Schritt> <Datei> <Startwert>
spiel() {
	export ARBEITSORDNER=$arbeit/$1 SCHRITT=$2 DATEI=$3 STARTWERT=$4
	printf '[game_creation]\nmap_x = 11\nmap_y = 11\nheightmap_rotation = 1\nheightmap_height = 30\namount_of_rivers = 0\n' > "$ARBEITSORDNER/openttd.cfg"
	timeout 110 gdb -q -batch -x "$hier/import_im_spiel.py" --args ./openttd -c "$ARBEITSORDNER/openttd.cfg" \
		-v null:ticks=20 -s null -m null -b null -e -g "$ARBEITSORDNER/$DATEI" > "$ARBEITSORDNER/log.txt" 2>&1
}

mkdir -p "$arbeit/gewaesser"
cp "$hier/ausgabe/deutschland.png" "$arbeit/gewaesser/karte.png"
cp "$hier/ausgabe/deutschland_gewaesser.json" "$arbeit/gewaesser/gewaesser.json"
spiel gewaesser gewaesser karte.png 0 || { tail -5 "$arbeit/gewaesser/log.txt"; exit 1; }
python3 - "$arbeit/gewaesser/gewaesser_ergebnis.json" <<'EOF'
import json, sys
e = json.load(open(sys.argv[1]))
print(f"Gewaesser: {e['gesetzt']} von {e['soll']} Feldern gesetzt, {e['zusaetzlich']} zusaetzlich")
sys.exit(e["gesetzt"] != e["soll"] or e["zusaetzlich"] != 0)
EOF
cp "$arbeit/gewaesser/karte.png" "$hier/ausgabe/deutschland_ohne_staedte.scn"

for ((i = 1; i <= laeufe; i++)); do
	mkdir -p "$arbeit/lauf$i"
	cp "$hier/ausgabe/deutschland_ohne_staedte.scn" "$arbeit/lauf$i/karte.scn"
	cp "$hier/ausgabe/deutschland_staedte.json" "$arbeit/lauf$i/staedte.json"
	spiel "lauf$i" staedte karte.scn "$i" || true &
	((i % 4)) || wait
done
wait
python3 "$hier/bestes_szenario.py" "$arbeit" "$hier/ausgabe"
