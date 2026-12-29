#!/bin/bash
# Legt Szenarien und OpenGFX in ein fertiges Spielpaket (.zip oder .tar.xz aus CPack).
# Aufruf: tools/release/paket_ergaenzen.sh <Paket> <Zielordner>
# Wird vom Workflow release-deutschland.yml benutzt, läuft aber auch von Hand.
set -euo pipefail

if [ $# -ne 2 ]; then
	echo "Aufruf: $0 <Paket.zip|Paket.tar.xz> <Zielordner>" >&2
	exit 1
fi

OPENGFX_URL="https://cdn.openttd.org/opengfx-releases/8.0/opengfx-8.0-all.zip"
OPENGFX_SHA256="43a0c1dabf39cb865394f3a6cc36d4da5c10ecfaaf55652043104806810903be"
SZENARIEN=(deutschland deutschland_industrie niedersachsen niedersachsen_industrie)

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

curl -fsSL --retry 3 "$OPENGFX_URL" -o "$arbeit/opengfx.zip"
echo "$OPENGFX_SHA256  $arbeit/opengfx.zip" | sha256sum --check --quiet
unzip -q "$arbeit/opengfx.zip" -d "${ordner[0]}/baseset"

mkdir -p "${ordner[0]}/scenario"
for szenario in "${SZENARIEN[@]}"; do
	cp "$wurzel/tools/karte/ausgabe/$szenario.scn" "${ordner[0]}/scenario/"
done

rm -f "$ziel"
cd "$arbeit/inhalt"
case "$paket" in
	*.zip) zip -q -9 -r "$ziel" . ;;
	*.tar.xz) tar --owner=0 --group=0 -cJf "$ziel" -- * ;;
esac
echo "Fertig: $ziel"
