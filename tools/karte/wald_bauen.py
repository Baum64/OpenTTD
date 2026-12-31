#!/usr/bin/env python3
"""Pflanzt die echten Waelder in fertige Szenarien und legt Schutzgebiete an.

Aufruf: wald_bauen.py [deutschland|niedersachsen|braunschweig]
Aendert ausgabe/<Region>.scn und ausgabe/<Region>_industrie.scn. Staedte, Werke, Wasser und Hoehen bleiben, wie sie
sind; das Skript prueft das. Es darf mehrfach laufen und kommt immer zuletzt, nach industrie_bauen.py.

Wald        Landbedeckung aus Satellitendaten. Nadel-, Laub- und Mischwald bekommen passende Baumarten, die Baeume sind
            unterschiedlich alt. Im Spiel wachsen sie weiter, sterben ab und breiten sich aus.
Schutzgebiete  schutzgebiete.json nennt nur Mittelpunkt und Flaeche, daher Kreise gleicher Flaeche. Darin steht alter,
            dichter Wald, offenes Land wird zu rauem Gelaende. Bauen ist dort verboten, ausser nahe an
            Staedten, Werken und Strassen (ABSTAND in wald_im_spiel.py). Nationalparks und grosse Gebiete bekommen ein Schild.

Quelle Landbedeckung: NASA, MODIS MCD12Q1 v061 (IGBP), doi:10.5067/MODIS/MCD12Q1.061, ueber NASA GIBS;
frei nutzbar und weitergebbar.
Braucht gdb und einen Build mit Debug-Infos (RelWithDebInfo) in build/.
"""

import concurrent.futures
import json
import math
import os
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request

import numpy as np
from PIL import Image
from rasterio.features import rasterize, shapes
from rasterio.transform import from_bounds
from rasterio.warp import Resampling, reproject

import erzeuge_karte as karte

GEBIETE = karte.ORDNER.parent / "wikidata" / "schutzgebiete.json"
BUILD = karte.ORDNER.parent.parent / "build"
JAHR = 2022
BEDECKUNG = f"MCD12Q1_{JAHR}.png"
# Laenge und Breite des Ausschnitts, fuer alle Regionen gleich; 240 Pixel je Grad, die Daten haben rund 228.
WEST, SUED, OST, NORD = 2, 46, 19, 57
DICHTE = 240
DIENST = "https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?"

NADEL, LAUB, MISCH, LICHT, EINZELN = 1, 2, 3, 4, 5
# Farben der NASA-Farbtabelle MODIS_IGBP_Land_Cover_Type
FARBEN = {(33, 138, 33): NADEL, (152, 204, 49): NADEL,    # Needleleaf Forests
          (150, 250, 150): LAUB, (49, 204, 49): LAUB,     # Broadleaf Forests
          (141, 186, 141): MISCH,                         # Mixed Forests
          (218, 235, 157): LICHT,                         # Woody Savannas, 30 bis 60 % Baeume
          (255, 213, 0): EINZELN}                         # Savannas, 10 bis 30 % Baeume
# Baumnummern des gemaessigten Klimas, nach dem Aussehen in OpenGFX+ Trees. 6 und 7 (rot) bleiben weg.
ARTEN = {NADEL: [2, 3, 3, 11], LAUB: [1, 8, 9, 10], MISCH: [0, 1, 2, 3, 8, 10], LICHT: [0, 1, 2, 3, 8, 10],
         EINZELN: [1, 8, 10]}
ANTEIL = {NADEL: 1, LAUB: 1, MISCH: 1, LICHT: 0.8, EINZELN: 0.2}  # Anteil der Felder mit Baeumen
BAEUME = {NADEL: (2, 4), LAUB: (2, 4), MISCH: (2, 4), LICHT: (1, 3), EINZELN: (1, 2)}  # je Feld, von bis
AUSGEWACHSEN = 0.7  # Rest: junge Baeume in den drei Wachstumsstufen
KORRIDOR = 3  # Felder beiderseits der Mitte, die eingeschlossene Werke mit dem Rest der Karte verbinden
SCHILD_AB_KM2 = 50  # Naturschutzgebiete ab dieser Flaeche; Nationalparks immer
# Schilder fassen 31 Zeichen.
KURZ = {"Nationalpark Schleswig-Holsteinisches Wattenmeer": "NP S.-H. Wattenmeer",
        "Nationalpark Vorpommersche Boddenlandschaft": "NP Vorpomm. Boddenlandschaft",
        "Peenemünder Haken, Struck und Ruden - Gebietsteil A": "NSG Peenemünder Haken",
        "Niedersächsischer Mündungstrichter der Elbe": "NSG Mündungstrichter der Elbe",
        "Wattenmeer nördlich des Hindenburgdammes": "NSG Wattenmeer bei Sylt",
        "Oberlausitzer Heide- und Teichlandschaft": "NSG Oberlausitzer Heide",
        "Mittelelbe zwischen Mulde und Saale": "NSG Mittelelbe",
        "Karwendel und Karwendelvorgebirge": "NSG Karwendel",
        "Heideflächen mittleres Lüßplateau": "NSG Lüßplateau",
        "Forst Zinna-Jüterbog-Keilberg": "NSG Forst Zinna",
        "Wildnisgebiet Königsbrücker Heide": "NSG Königsbrücker Heide",
        "Peenetal von Salem bis Jarmen": "NSG Peenetal",
        "Grumsiner Forst/Redernswalde": "NSG Grumsiner Forst",
        "Kienhorst/Köllnseen/Eichheide": "NSG Kienhorst"}
# Werte, die wald_im_spiel.py versteht
LASSEN, RAU, BAUM = 0, 1, 2
WIESE, BAUMFELD, GESCHUETZT = 0, 4, 3  # Feldarten und Klimazone im Spiel (src/tile_type.h)


def bedeckung():
    """Liefert die Waldart je Feld, laedt die Karte bei Bedarf."""
    ziel = karte.CACHE / BEDECKUNG
    if not ziel.exists():
        karte.CACHE.mkdir(exist_ok=True)
        url = DIENST + urllib.parse.urlencode({
            "SERVICE": "WMS", "REQUEST": "GetMap", "VERSION": "1.3.0", "CRS": "EPSG:4326", "FORMAT": "image/png",
            "LAYERS": "MODIS_Combined_L3_IGBP_Land_Cover_Type_Annual", "TIME": f"{JAHR}-01-01",
            "BBOX": f"{SUED},{WEST},{NORD},{OST}", "WIDTH": (OST - WEST) * DICHTE, "HEIGHT": (NORD - SUED) * DICHTE})
        print("Lade", url)
        anfrage = urllib.request.Request(url, headers={"User-Agent": "map-data-import/1.0 (Python urllib)"})
        with urllib.request.urlopen(anfrage, timeout=120) as antwort:
            daten = antwort.read()
        if not daten.startswith(b"\x89PNG"):  # Fehlermeldungen kommen als XML mit Status 200
            raise SystemExit(f"Kein Bild erhalten: {daten[:300]!r}")
        ziel.write_bytes(daten)
    bild = np.array(Image.open(ziel).convert("RGB"))
    quelle = np.zeros(bild.shape[:2], dtype="uint8")
    for farbe, art in FARBEN.items():
        quelle[(bild == farbe).all(axis=2)] = art
    wald = np.zeros((karte.ZEILEN, karte.SPALTEN), dtype="uint8")
    reproject(quelle, wald, src_transform=from_bounds(WEST, SUED, OST, NORD, bild.shape[1], bild.shape[0]),
              src_crs="EPSG:4326", dst_transform=karte.TRANSFORM, dst_crs=karte.KRS, resampling=Resampling.nearest)
    return wald


def schutzgebiete():
    """Liefert die geschuetzten Felder und die Schilder (Text, Zeile, Spalte)."""
    geschuetzt = np.zeros((karte.ZEILEN, karte.SPALTEN), dtype=bool)
    schilder, anzahl = [], 0
    gebiete = [g for datei in (GEBIETE, GEBIETE.with_name("schutzgebiete_at.json"))
               for g in json.loads(datei.read_text(encoding="utf-8"))]
    for g in gebiete:
        rechts, hoch = karte.NACH_KARTE.transform(g["laenge"], g["breite"])
        z, s = (karte.OBEN - hoch) / karte.FELD_M, (rechts - karte.LINKS) / karte.FELD_M
        if not karte.auf_karte(z, s):
            continue
        anzahl += 1
        radius = math.sqrt(g["flaeche_km2"] / math.pi) * 1000 / karte.FELD_M
        z1, s1 = max(int(z - radius), 0), max(int(s - radius), 0)
        teil = geschuetzt[z1:int(z + radius) + 2, s1:int(s + radius) + 2]
        zeilen, spalten = np.ogrid[z1:z1 + teil.shape[0], s1:s1 + teil.shape[1]]
        teil |= (zeilen + 0.5 - z) ** 2 + (spalten + 0.5 - s) ** 2 <= radius ** 2
        park = g["art"] == "nationalpark"
        # Das Untere Odertal ist als Nationalpark und als Naturschutzgebiet eingetragen.
        if park or g["flaeche_km2"] >= SCHILD_AB_KM2 and not g["name"].startswith("Nationalpark"):
            text = KURZ.get(g["name"]) or (g["name"].replace("Nationalpark", "NP") if park else "NSG " + g["name"])
            if len(text) > 31:
                raise SystemExit(f"Name zu lang fuer ein Schild, in KURZ eintragen: {g['name']}")
            schilder.append((text, int(z), int(s)))
    return geschuetzt, schilder, anzahl


def pflanzplan(wald, geschuetzt):
    """Legt fuer jedes Feld fest: was geschieht, Baumart und m5 (Anzahl und Alter der Baeume, src/tree_map.h)."""
    zufall = np.random.default_rng(2022)  # fest, damit jeder Lauf dasselbe Ergebnis hat
    was = np.where(geschuetzt, RAU, LASSEN).astype("uint8")
    baumart, anzahl = np.zeros_like(was), np.ones_like(was)
    wurf = zufall.random(was.shape)
    for art, arten in ARTEN.items():
        hier = wald == art
        was[hier & (wurf < np.where(geschuetzt, max(ANTEIL[art], 0.6), ANTEIL[art]))] = BAUM
        baumart[hier] = zufall.choice(arten, hier.sum())
        von, bis = BAEUME[art]
        anzahl[hier] = zufall.integers(von, bis + 1, hier.sum())
    anzahl[geschuetzt] = np.maximum(anzahl[geschuetzt], 3)
    alt = geschuetzt | (zufall.random(was.shape) < AUSGEWACHSEN)
    stufe = np.where(alt, 3, zufall.integers(0, 3, was.shape)).astype("uint8")
    return was, baumart, (anzahl - 1) << 6 | stufe, geschuetzt


def eingeschlossen(typen, orte):
    """Sucht Orte, die Schutzgebiete vom Rest der Karte abschneiden.

    Liefert die Zahl der geschuetzten Felder und je Ort die Strecke (Start, Ziel) zum naechsten Feld ausserhalb.
    """
    verboten = np.isin(typen >> 4, (WIESE, BAUMFELD)) & (typen & 3 == GESCHUETZT)
    flaechen = [f for f, wert in shapes((~verboten).astype("uint8"), connectivity=4) if wert]
    # Die groesste zusammenhaengende Flaeche ist der Rest der Karte.
    groessen = [rasterize([f], out_shape=typen.shape).sum() for f in flaechen] if len(flaechen) > 1 else [1]
    rest = rasterize([flaechen[int(np.argmax(groessen))]], out_shape=typen.shape).astype(bool)
    draussen, strecken = np.argwhere(rest), []
    for ort in orte:
        if not rest.flat[ort]:
            start = np.array(divmod(ort, typen.shape[1]))
            strecken.append((start, draussen[((draussen - start) ** 2).sum(axis=1).argmin()]))
    return int(verboten.sum()), strecken


def korridore(geschuetzt, strecken):
    """Hebt das Bauverbot entlang der Strecken auf. Sie zaehlen wie im Spiel (y, x), der Plan umgekehrt."""
    frei = geschuetzt.copy()
    for start, ziel in strecken:
        for y, x in np.linspace(start, ziel, 2 * int(np.abs(ziel - start).max()) + 2).round().astype(int):
            frei[max(x - KORRIDOR, 0):x + KORRIDOR + 1, max(y - KORRIDOR, 0):y + KORRIDOR + 1] = False
    return frei


def einsetzen(name, plan, schilder, korridor=0):
    arbeit = karte.CACHE / "wald" / name
    shutil.rmtree(arbeit, ignore_errors=True)
    arbeit.mkdir(parents=True)
    shutil.copy(karte.AUSGABE / f"{name}.scn", arbeit / "karte.scn")
    (arbeit / "openttd.cfg").write_text("[network]\nparticipate_survey = no\n", encoding="utf-8")
    # Im Spiel ist x die Bildzeile, y die Bildspalte und die Feldnummer y * Breite + x.
    (arbeit / "plan.bin").write_bytes(b"".join(p.astype("uint8").T.tobytes() for p in plan))
    (arbeit / "schilder.json").write_text(json.dumps(schilder, ensure_ascii=False), encoding="utf-8")
    # VS Code als Flatpak: das Spiel ist gegen die Bibliotheken des Hostsystems gebaut.
    host = ["flatpak-spawn", "--host", f"--directory={BUILD}"] if os.path.exists("/.flatpak-info") else []
    for schritt in ("pflanzen", "pruefen"):  # pruefen liest das gespeicherte Szenario neu ein
        with open(arbeit / f"{schritt}.txt", "w", encoding="utf-8") as log:
            subprocess.run([*host, "env", f"ARBEITSORDNER={arbeit}", f"SCHRITT={schritt}", "timeout", "110", "gdb", "-q",
                            "-batch", "-x", str(karte.ORDNER / "wald_im_spiel.py"), "--args", "./openttd",
                            "-c", str(arbeit / "openttd.cfg"), "-v", "null:ticks=20", "-s", "null", "-m", "null",
                            "-b", "null", "-e", "-g", str(arbeit / "karte.scn")],
                           cwd=BUILD, stdout=log, stderr=subprocess.STDOUT, check=False)
        if not (arbeit / f"{schritt}.json").exists():
            raise RuntimeError(f"Fehlgeschlagen, siehe {arbeit / f'{schritt}.txt'}")
    davor, danach = (json.loads((arbeit / f"{s}.json").read_text(encoding="utf-8")) for s in ("pflanzen", "pruefen"))
    for was in ("staedte", "industrien", "gelaende"):
        if davor[was] != danach[was]:
            raise RuntimeError(f"{name}: {was} hat sich geaendert")
    if danach["schilder"] != davor["schilder"] + davor["neue_schilder"]:
        raise RuntimeError(f"{name}: Schilder fehlen")
    # In den wenigen Ticks beim Speichern wachsen einzelne Baeume dazu.
    if abs(danach["baumfelder"] - davor["gepflanzt"]) > davor["gepflanzt"] * 0.02:
        raise RuntimeError(f"{name}: {davor['gepflanzt']} Felder bepflanzt, aber {danach['baumfelder']} gefunden")
    typen = np.fromfile(arbeit / "typen.bin", dtype="uint8").reshape(karte.SPALTEN, karte.ZEILEN)
    verboten, abgeschnitten = eingeschlossen(typen, [o for o, _ in danach["staedte"] + danach["industrien"]])
    if verboten != davor["geschuetzt"]:
        raise RuntimeError(f"{name}: {davor['geschuetzt']} Felder geschuetzt, aber {verboten} gespeichert")
    if abgeschnitten:
        if korridor:
            raise RuntimeError(f"{name}: Trotz Korridor eingeschlossen: {abgeschnitten}")
        return einsetzen(name, (*plan[:3], korridore(plan[3], abgeschnitten)), schilder, len(abgeschnitten))
    shutil.copy(arbeit / "karte.scn", karte.AUSGABE / f"{name}.scn")
    return (f"{name}: {danach['baumfelder']} Felder mit Baeumen, {davor['rau']} raue Felder in Schutzgebieten, "
            f"Bauverbot auf {verboten} Feldern, {korridor} Korridore, {danach['schilder']} Schilder; {len(danach['staedte'])} Staedte, {len(danach['industrien'])} Werke unveraendert")


def main():
    region = sys.argv[1] if len(sys.argv) > 1 else "deutschland"
    if region not in karte.REGIONEN:
        raise SystemExit(f"Unbekannte Region, moeglich sind: {', '.join(karte.REGIONEN)}")
    karte.region_setzen(region)
    karte.quellen_laden()
    wald = bedeckung()
    geschuetzt, schilder, anzahl = schutzgebiete()
    plan = pflanzplan(wald, geschuetzt)
    deutschland = karte.maske(karte.polygone(karte.LAENDER, "ADM0_A3", karte.REGION.get("land", "DEU")))
    print(f"Geplant: {(plan[0] == BAUM)[deutschland].mean():.1%} der Landflaeche mit Baeumen, "
          f"{anzahl} Schutzgebiete auf {geschuetzt[deutschland].mean():.1%} der Flaeche")
    with concurrent.futures.ThreadPoolExecutor(2) as gleichzeitig:
        for zeile in gleichzeitig.map(lambda n: einsetzen(n, plan, schilder), (region, f"{region}_industrie")):
            print(zeile, flush=True)


if __name__ == "__main__":
    main()
