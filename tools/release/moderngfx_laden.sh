#!/bin/bash
# Laedt ModernGFX 0.1.0 (GPL v2) aus dem offiziellen Inhaltsdienst von OpenTTD und prueft es.
# Aufruf: tools/release/moderngfx_laden.sh [Zielordner]    Voreinstellung: media/newgrf/
# Entpackt 131 MB. GitHub nimmt im Repository hoechstens 100 MB je Datei an, deshalb liegt das Paket nicht darin.
# Nach dem ersten Laden: cmake -S . -B build, dann ninja -C build newgrf_files.
set -euo pipefail

URL="https://bananas-cdn.openttd.org/newgrf/52564d01/adb35557192a89582bb6a3aacafcfd09/52564d01-ModernGFX-0.1.0.tar.gz"
SHA256="89d52d75da3b0d640a3f8ddbc2b71754ad5093e7a51238626ab8dfbf1694c596"  # der entpackten .tar

ziel="${1:-$(cd "$(dirname "$0")/../.." && pwd)/media/newgrf}/52564d01-ModernGFX-0.1.0.tar"
if [ -e "$ziel" ] && echo "$SHA256  $ziel" | sha256sum --check --quiet 2> /dev/null; then
	echo "Schon da: $ziel"
	exit
fi
trap 'rm -f "$ziel.teil"' EXIT
curl -fsSL --retry 3 "$URL" | gunzip > "$ziel.teil"
echo "$SHA256  $ziel.teil" | sha256sum --check --quiet
mv "$ziel.teil" "$ziel"
echo "Geladen: $ziel"
