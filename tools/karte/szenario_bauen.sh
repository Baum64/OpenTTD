#!/bin/bash
# Baut die Szenarien im echten Spiel. Aufruf: szenario_bauen.sh <Region> [Laeufe] [Minuten] [Wertverlust] [Verteilung] [Zuglaenge] [Ladestrafe]
# Minuten je Kalenderjahr: Voreinstellung 60, im Spiel ueblich sind 12. Hoehere Werte verlangsamen nur den Kalender
# (Datum, neue Fahrzeuge); Fahrzeuge und Wirtschaft laufen gleich schnell weiter.
# Wertverlust der Fracht unterwegs in Prozent: Voreinstellung 25, im Spiel ueblich sind 100.
# Verteilung von Fahrgaesten und Post: 0 = ohne festes Ziel (Voreinstellung), 2 = symmetrisch zwischen allen Stationen.
# Zuglaenge: hoechstens so viele Felder, Voreinstellung 7.
# Ladestrafe: 1 = Zuege, die laenger als der Bahnsteig sind, laden viel langsamer (Voreinstellung), 0 = nicht.
# Mit 0 Laeufen bleiben Gelaende, Staedte und Werke, nur diese Einstellungen werden geaendert. Sonst:
#   1. Hoehenkarte laden, Fluesse und Seen setzen, NewGRFs einsetzen -> ausgabe/<Region>_ohne_staedte.scn
#   2. Staedte mehrfach importieren, besten Lauf uebernehmen -> ausgabe/<Region>.scn
# Braucht gdb und einen Build mit Debug-Infos (RelWithDebInfo) in build/.
set -eu
hier=$(dirname "$(readlink -f "$0")")
# VS Code als Flatpak: das Spiel ist gegen die Bibliotheken des Hostsystems gebaut.
if [ -e /.flatpak-info ]; then exec flatpak-spawn --host "$hier/szenario_bauen.sh" "$@"; fi

region=${1:?Region fehlt, zum Beispiel deutschland, niedersachsen oder braunschweig}
laeufe=${2:-12}
minuten=${3:-60}
wertverlust=${4:-25}
verteilung=${5:-0}
zuglaenge=${6:-7}
ladestrafe=${7:-1}
[ "$minuten" = 12 ] && zeit=0 || zeit=1  # Zeiteinheit: 0 = Kalender, 1 = Wanduhr
arbeit=$hier/cache/szenario_$region
karte=$hier/ausgabe/$region
# Kartengroesse als Zweierpotenzen, aus dem PNG-Kopf gelesen. Im Spiel ist x die Bildzeile, also die Bildhoehe.
read -r bits_x bits_y < <(python3 -c 'import sys, struct; b, h = struct.unpack(">II", open(sys.argv[1], "rb").read(24)[16:]); print(h.bit_length() - 1, b.bit_length() - 1)' "$karte.png")
rm -rf "$arbeit"
cd "$hier/../../build"

# spiel <Ordner> <Schritt> <Datei> <Startwert>
spiel() {
	export ARBEITSORDNER=$arbeit/$1 SCHRITT=$2 DATEI=$3 STARTWERT=$4 MINUTEN=$minuten WERTVERLUST=$wertverlust VERTEILUNG=$verteilung ZUGLAENGE=$zuglaenge LADESTRAFE=$ladestrafe
	printf '[game_creation]\nmap_x = %d\nmap_y = %d\nheightmap_rotation = 1\nheightmap_height = 30\namount_of_rivers = 0\n[economy]\ntimekeeping_units = %d\nminutes_per_calendar_year = %d\ncargo_aging_rate = %d\n[linkgraph]\ndistribution_pax = %d\ndistribution_mail = %d\n[vehicle]\nmax_train_length = %d\n[order]\nstation_length_loading_penalty = %d\n' \
		"$bits_x" "$bits_y" "$zeit" "$minuten" "$wertverlust" "$verteilung" "$verteilung" "$zuglaenge" "$ladestrafe" > "$ARBEITSORDNER/openttd.cfg"
	timeout 110 gdb -q -batch -x "$hier/import_im_spiel.py" --args ./openttd -c "$ARBEITSORDNER/openttd.cfg" \
		-v null:ticks=20 -s null -m null -b null -e -g "$ARBEITSORDNER/$DATEI" > "$ARBEITSORDNER/log.txt" 2>&1
}

if [ "$laeufe" = 0 ]; then
	namen=("${region}_ohne_staedte" "$region")
	[ -e "${karte}_industrie.scn" ] && namen+=("${region}_industrie")
	for name in "${namen[@]}"; do
		mkdir -p "$arbeit/$name"
		cp "$hier/ausgabe/$name.scn" "$arbeit/$name/karte.scn"
		spiel "$name" einstellungen karte.scn 0 && [ -e "$arbeit/$name/einstellungen_ergebnis.json" ] \
			|| { tail -5 "$arbeit/$name/log.txt"; exit 1; }
	done
	for name in "${namen[@]}"; do cp "$arbeit/$name/karte.scn" "$hier/ausgabe/$name.scn"; done
	echo "Einstellungen geaendert: $minuten Minuten je Kalenderjahr, $wertverlust % Wertverlust, Verteilung $verteilung, Zuege bis $zuglaenge Felder, Ladestrafe $ladestrafe"
	exit
fi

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
python3 "$hier/newgrf_einsetzen.py" "${region}_ohne_staedte"

for ((i = 1; i <= laeufe; i++)); do
	mkdir -p "$arbeit/lauf$i"
	cp "${karte}_ohne_staedte.scn" "$arbeit/lauf$i/karte.scn"
	cp "${karte}_staedte.json" "$arbeit/lauf$i/staedte.json"
	spiel "lauf$i" staedte karte.scn "$i" || true &
	((i % 4)) || wait
done
wait
python3 "$hier/bestes_szenario.py" "$arbeit" "$karte" $((1 << bits_x)) $((1 << bits_y))
