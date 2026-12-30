#!/bin/bash
# Legt Szenarien, die Grafik OpenGFX2 High Def und die NewGRF ModernGFX in ein fertiges Spielpaket (.zip oder .tar.xz aus CPack).
# Aufruf: tools/release/paket_ergaenzen.sh <Paket> <Zielordner>
# Wird vom Workflow release-deutschland.yml benutzt, läuft aber auch von Hand.
# Die Grafik (389 MB) wird geladen, weil GitHub im Repository höchstens 100 MB je Datei annimmt.
# Ist sie schon da, spart OPENGFX2_DATEI=<Pfad zur .tar> den Download. Geprüft wird sie immer.
# ModernGFX (131 MB) kommt aus demselben Grund erst hier dazu. Liegt es in media/newgrf/, wird diese Datei benutzt.
# Sie bleibt das einzige Grafikpaket: Bei mehreren hängt die Vorauswahl des Spiels von der Reihenfolge ab.
set -euo pipefail

if [ $# -ne 2 ]; then
	echo "Aufruf: $0 <Paket.zip|Paket.tar.xz> <Zielordner>" >&2
	exit 1
fi

OPENGFX2_URL="https://github.com/OpenTTD/OpenGFX2/releases/download/0.9/OpenGFX2_HighDef-20261202-main-ge51dbe9556.tar"
OPENGFX2_SHA256="3615a542fa22799c90d6740f2340737274c05c84e5ec7a7227424b192670ee87"
SZENARIEN=(deutschland deutschland_industrie niedersachsen niedersachsen_industrie braunschweig braunschweig_industrie)

wurzel=$(cd "$(dirname "$0")/../.." && pwd)
paket=$(realpath "$1")
mkdir -p "$2"
ziel="$(realpath "$2")/$(basename "$paket")"
if [ "$paket" = "$ziel" ]; then
	echo "Der Zielordner muss ein anderer sein als der Ordner des Pakets." >&2
	exit 1
fi

arbeit=$(mktemp -d)
trap 'rm -rf "$arbeit"' EXIT
mkdir "$arbeit/inhalt"

case "$paket" in
	*.zip) unzip -q "$paket" -d "$arbeit/inhalt" ;;
	*.tar.xz) tar -xJf "$paket" -C "$arbeit/inhalt" ;;
	*) echo "Unbekanntes Format: $paket" >&2; exit 1 ;;
esac

# CPack legt alles in genau einen Ordner.
ordner=("$arbeit/inhalt"/*)
if [ ${#ordner[@]} -ne 1 ] || [ ! -d "${ordner[0]}/baseset" ] || [ ! -d "${ordner[0]}/newgrf" ]; then
	echo "Unerwarteter Aufbau: ein Ordner mit baseset/ und newgrf/ fehlt." >&2
	exit 1
fi

grafik="${ordner[0]}/baseset/OpenGFX2_HighDef-0.9.tar"
if [ -n "${OPENGFX2_DATEI:-}" ]; then
	cp "$OPENGFX2_DATEI" "$grafik"
else
	curl -fsSL --retry 3 "$OPENGFX2_URL" -o "$grafik"
fi
echo "$OPENGFX2_SHA256  $grafik" | sha256sum --check --quiet

moderngfx="52564d01-ModernGFX-0.1.0.tar"
if [ -e "$wurzel/media/newgrf/$moderngfx" ]; then cp "$wurzel/media/newgrf/$moderngfx" "${ordner[0]}/newgrf/"; fi
"$wurzel/tools/release/moderngfx_laden.sh" "${ordner[0]}/newgrf"

mkdir -p "${ordner[0]}/scenario"
for szenario in "${SZENARIEN[@]}"; do
	cp "$wurzel/tools/karte/ausgabe/$szenario.scn" "${ordner[0]}/scenario/"
done

rm -f "$ziel"
cd "$arbeit/inhalt"
case "$paket" in
	*.zip) zip -q -r "$ziel" . ;;
	*.tar.xz) XZ_OPT=-T0 tar --owner=0 --group=0 -cJf "$ziel" -- * ;;
esac
echo "Fertig: $ziel"
