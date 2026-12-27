#!/bin/bash
# Importiert Hoehenkarte und Staedte mehrfach im echten Spiel und speichert den
# besten Lauf als ausgabe/deutschland.scn. Aufruf: szenario_bauen.sh [Laeufe]
# Braucht gdb und einen Build mit Debug-Infos (RelWithDebInfo) in build/.
set -eu
hier=$(dirname "$(readlink -f "$0")")
# VS Code als Flatpak: das Spiel ist gegen die Bibliotheken des Hostsystems gebaut.
if [ -e /.flatpak-info ]; then exec flatpak-spawn --host "$hier/szenario_bauen.sh" "$@"; fi

laeufe=${1:-12}
arbeit=$hier/cache/szenario
rm -rf "$arbeit"
cd "$hier/../../build"

lauf() {
	export ARBEITSORDNER=$arbeit/lauf$1
	mkdir -p "$ARBEITSORDNER"
	cp "$hier/ausgabe/deutschland.png" "$ARBEITSORDNER/karte.png"
	cp "$hier/ausgabe/deutschland_staedte.json" "$ARBEITSORDNER/staedte.json"
	printf '[game_creation]\nmap_x = 11\nmap_y = 11\nheightmap_rotation = 1\nheightmap_height = 30\n' > "$ARBEITSORDNER/openttd.cfg"
	timeout 110 gdb -q -batch -x "$hier/import_im_spiel.py" --args ./openttd -c "$ARBEITSORDNER/openttd.cfg" \
		-v null:ticks=20 -s null -m null -b null -G "$1" -e -g "$ARBEITSORDNER/karte.png" > "$ARBEITSORDNER/log.txt" 2>&1 || true
}

for ((i = 1; i <= laeufe; i++)); do
	lauf "$i" &
	((i % 4)) || wait
done
wait
python3 "$hier/bestes_szenario.py" "$arbeit" "$hier/ausgabe"
