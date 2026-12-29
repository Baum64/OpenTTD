#!/bin/bash
# Baut flughafen.nml und legt das Archiv nach media/newgrf/. Danach die MD5 (letzte Ausgabe) in newgrf.cfg eintragen.
set -euo pipefail
hier=$(cd "$(dirname "$0")" && pwd)
wurzel=$(cd "$hier/../../.." && pwd)
name=4c445002-Flughafenpreise-1.1
arbeit=$(mktemp -d)
trap 'rm -rf "$arbeit"' EXIT
mkdir "$arbeit/$name"
(cd "$arbeit" && "$wurzel/../.venv/bin/python" -W ignore -c "from nml.main import run; run()" --grf "$arbeit/$name/flughafen.grf" \
	--lang-dir "$hier/lang" --cache-dir "$arbeit/nml" "$hier/flughafen.nml")
cp "$wurzel/COPYING.md" "$arbeit/$name/license.txt"
cp "$hier/flughafen.nml" "$arbeit/$name/"
tar --sort=name --mtime=2026-12-29 --owner=0 --group=0 --numeric-owner -C "$arbeit" -cf "$wurzel/media/newgrf/$name.tar" "$name"
md5sum "$arbeit/$name/flughafen.grf"
