#!/bin/bash
# Baut autobahn.nml und legt das Archiv nach media/newgrf/. Danach die MD5 (letzte Ausgabe) in newgrf.cfg eintragen.
# Aufruf: bauen.sh [OpenGFX2_HighDef-0.9.tar]
set -euo pipefail
hier=$(cd "$(dirname "$0")" && pwd)
wurzel=$(cd "$hier/../.." && pwd)
python="$wurzel/../.venv/bin/python"
basis=${1:-$HOME/.local/share/openttd/baseset/OpenGFX2_HighDef-0.9.tar}
name=4c445004-Autobahn-1.1
arbeit=$(mktemp -d)
trap 'rm -rf "$arbeit"' EXIT
mkdir "$arbeit/$name"
"$python" -W ignore "$hier/grafik.py" "$basis" "$arbeit/bilder"
"$python" -W ignore - "$arbeit/bilder/leer.png" <<'EOF'
import sys
from nml.palette import palette_data
from PIL import Image
bild = Image.new("P", (1, 1), 0)
bild.putpalette(palette_data[0])
bild.save(sys.argv[1])
EOF
# Die Bilder muessen vor ihrer Verwendung stehen, der grf-Block aber ganz vorn.
sed -e "/^roadtypetable/r $arbeit/bilder/bilder.pnml" "$hier/autobahn.nml" > "$arbeit/bilder/autobahn.nml"
(cd "$arbeit/bilder" && "$python" -W ignore -c "from nml.main import run; run()" --grf "$arbeit/$name/autobahn.grf" \
	--lang-dir "$hier/lang" --cache-dir "$arbeit/nml" autobahn.nml)
cp "$wurzel/COPYING.md" "$arbeit/$name/license.txt"
cp "$hier/autobahn.nml" "$hier/grafik.py" "$arbeit/$name/"
tar --sort=name --mtime=2026-12-30 --owner=0 --group=0 --numeric-owner -C "$arbeit" -cf "$wurzel/media/newgrf/$name.tar" "$name"
ls -l "$wurzel/media/newgrf/$name.tar"
md5sum "$arbeit/$name/autobahn.grf"
