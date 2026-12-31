#!/usr/bin/env python3
"""Erzeugt Hoehenkarte, Gewaesser und Staedtedatei einer Region fuer OpenTTD.

Aufruf: erzeuge_karte.py [deutschland|niedersachsen|braunschweig]

Alle Dateien verwenden denselben Ausschnitt und dieselbe Projektion
(EPSG:3035, flaechentreu, fuer ganz Europa geeignet).

Quellen (Download nach cache/, falls nicht vorhanden):
  Hoehen: NOAA NCEI, ETOPO 2022 15 Arc-Second Global Relief Model,
          doi:10.25921/fd45-gt74, CC0-1.0
  Kuesten, Grenzen, Fluesse und Seen: Natural Earth 1:10m, gemeinfrei
  Staedte: ../wikidata/staedte.json, Wikidata, CC0
"""

import json
import math
import pathlib
import shutil
import sys
import urllib.request

import numpy as np
import rasterio
import shapefile
from PIL import Image, ImageDraw, ImageFont
from pyproj import Geod, Transformer
from rasterio.features import rasterize
from rasterio.transform import Affine
from rasterio.warp import Resampling, reproject, transform_geom

import gewaesser

ORDNER = pathlib.Path(__file__).resolve().parent
CACHE = ORDNER / "cache"
AUSGABE = ORDNER / "ausgabe"
STAEDTE = ORDNER.parent / "wikidata" / "staedte.json"

ETOPO = "https://www.ngdc.noaa.gov/mgg/global/relief/ETOPO2022/data/15s/15s_surface_elev_gtif/"
NATURAL_EARTH = "https://naciscdn.org/naturalearth/10m/"
HOEHENDATEIEN = ["ETOPO_2022_v1_15s_N60E000_surface.tif", "ETOPO_2022_v1_15s_N60E015_surface.tif"]
LAND = "ne_10m_land.zip"
LAENDER = "ne_10m_admin_0_countries.zip"
BUNDESLAENDER = "ne_10m_admin_1_states_provinces.zip"
FLUESSE = ["ne_10m_rivers_lake_centerlines.zip", "ne_10m_rivers_europe.zip"]
SEEN = ["ne_10m_lakes.zip", "ne_10m_lakes_europe.zip"]
QUELLEN = {**{d: ETOPO + d for d in HOEHENDATEIEN},
           **{d: NATURAL_EARTH + "physical/" + d for d in [LAND, *FLUESSE, *SEEN]},
           **{d: NATURAL_EARTH + "cultural/" + d for d in [LAENDER, BUNDESLAENDER]}}

KRS = "EPSG:3035"

# Bekannte Stadtmitten (Breite, Laenge), unabhaengig von Wikidata angegeben.
STADTMITTEN = {"Hamburg": (53.550, 9.993), "Berlin": (52.520, 13.405), "Köln": (50.938, 6.957),
               "München": (48.137, 11.575), "Dresden": (51.050, 13.739), "Hannover": (52.374, 9.738),
               "Braunschweig": (52.264, 10.527), "Magdeburg": (52.131, 11.640),
               "Bremen": (53.076, 8.807),
               "Bremerhaven": (53.540, 8.581), "Oldenburg": (53.144, 8.214), "Lübeck": (53.866, 10.685),
               "Graz": (47.071, 15.439), "Leoben": (47.382, 15.097), "Liezen": (47.567, 14.242),
               "Hartberg": (47.281, 15.970), "Judenburg": (47.168, 14.661), "Osnabrück": (52.279, 8.047), "Göttingen": (51.534, 9.935)}

# Neue Regionen (etwa Oesterreich) brauchen nur einen weiteren Eintrag.
#   groesse  Felder von Nord nach Sued und von West nach Ost, zugleich Pixel der Hoehenkarte (Zweierpotenzen bis 4096)
#   seite_m  Ausdehnung des Ausschnitts von Nord nach Sued in Metern
#   mitte    Kartenmitte in EPSG:3035
#   grenze   (Datei, Feld, Wert) der Grenze fuer Vorschau und Pruefung
#   auswahl  welche Staedte aus staedte.json auf die Karte kommen
REGIONEN = {
    "deutschland": {
        "groesse": (2048, 2048), "seite_m": 900_000, "mitte": (4_351_000, 3_118_000),
        "grenze": (LAENDER, "ADM0_A3", "DEU"),
        "auswahl": lambda alle: alle[:150],
        "kontrolle": ["Hamburg", "Berlin", "Köln", "München", "Dresden"],
    },
    "niedersachsen": {
        "groesse": (1024, 1024), "seite_m": 360_000, "mitte": (4_270_000, 3_290_000),
        "grenze": (BUNDESLAENDER, "iso_3166_2", "DE-NI"),
        # Gemeindeschluessel 03 = Niedersachsen; dazu groessere Staedte der Nachbarlaender.
        "auswahl": lambda alle: [s for s in alle if s["einwohner"] >=
                                 (20_000 if s["gemeindeschluessel"].startswith("03") else 75_000)],
        "kontrolle": ["Hannover", "Hamburg", "Bremen", "Osnabrück", "Göttingen"],
    },
    # Gleicher Massstab wie Niedersachsen, halbe Flaeche: 360 km hoch, 180 km breit, Braunschweig in der Mitte.
    "braunschweig": {
        "groesse": (1024, 512), "seite_m": 360_000, "mitte": (4_357_000, 3_239_500),
        "grenze": (BUNDESLAENDER, "iso_3166_2", "DE-NI"),
        # Seelze liegt nur 7 Felder neben Garbsen, das Spiel verlangt 20.
        "auswahl": lambda alle: [s for s in alle if s["einwohner"] >= 20_000 and s["name"] != "Seelze"],
        "kontrolle": ["Braunschweig", "Hannover", "Hamburg", "Magdeburg", "Göttingen"],
    },
    # Massstab wie Braunschweig: 180 km hoch, 360 km breit, Kueste von Ostfriesland bis Luebeck.
    "nordsee": {
        "groesse": (512, 1024), "seite_m": 180_000, "mitte_geo": (53.45, 9.15),
        "grenze": (BUNDESLAENDER, "iso_3166_2", "DE-NI"),
        # Auch Doerfer ab 10.000 Einwohnern und die Inseln, die in staedte.json fehlen. Im Spiel mindestens 150 Einwohner.
        "auswahl": lambda alle: [s for s in alle if s["einwohner"] >= 10_000] + [
            {"name": n, "einwohner": e, "breite": b, "laenge": l}
            for n, e, b, l in (("Norderney", 6_000, 53.707, 7.150), ("Borkum", 5_000, 53.588, 6.690), ("Langeoog", 1_800, 53.747, 7.500))],
        "ausduennen": True, "im_spiel": lambda e: max(round(e / EINWOHNER_TEILER), 150),
        "kontrolle": ["Hamburg", "Bremen", "Bremerhaven", "Oldenburg", "Lübeck"],
    },
    # Gleicher Massstab, 180 x 180 km um die Steiermark.
    "steiermark": {
        "groesse": (512, 512), "seite_m": 180_000, "mitte_geo": (47.22, 14.95), "land": "AUT", "ausduennen": True,
        "grenze": (BUNDESLAENDER, "iso_3166_2", "AT-6"), "staedte": "staedte_at.json",
        "auswahl": lambda alle: [s for s in alle if s["einwohner"] >= 5_000],
        # Durch 100 geteilt waeren die Orte zu klein (Mitte 81 Einwohner). Kleine Orte wachsen deshalb staerker als Graz.
        "im_spiel": lambda e: round(1.2 * e ** 0.65), "grossstadt_ab": 100_000,
        # Flacher als die uebrigen Karten: Mit der normalen Skala erreichten nur 19 von 41 Rohstoffquellen ohne Tunnel ein Werk.
        "hoechste_m": 9000,
        "kontrolle": ["Graz", "Leoben", "Liezen", "Hartberg", "Judenburg"],
    },
}


def region_setzen(name):
    """Legt Ausschnitt und Raster fuer alle folgenden Schritte fest."""
    global NAME, REGION, ZEILEN, SPALTEN, FELD_M, LINKS, OBEN, HOEHE_M, BREITE_M, TRANSFORM
    NAME, REGION = name, REGIONEN[name]
    ZEILEN, SPALTEN = REGION["groesse"]
    HOEHE_M = REGION["seite_m"]
    FELD_M = HOEHE_M / ZEILEN
    BREITE_M = FELD_M * SPALTEN
    if "mitte_geo" in REGION:
        breite, laenge = REGION["mitte_geo"]
        REGION["mitte"] = Transformer.from_crs("EPSG:4326", KRS, always_xy=True).transform(laenge, breite)
    LINKS, OBEN = REGION["mitte"][0] - BREITE_M / 2, REGION["mitte"][1] + HOEHE_M / 2
    TRANSFORM = Affine(FELD_M, 0, LINKS, 0, -FELD_M, OBEN)


region_setzen("deutschland")

# --- Hoehenstufen ---
# Entspricht der Voreinstellung "hoechster Gipfel" (heightmap_height) im Spiel.
STUFEN = 30
HOECHSTE_M = 3000
EXPONENT = 0.7            # < 1 hebt die Mittelgebirge gegenueber den Alpen an

# --- Staedte ---
EINWOHNER_TEILER = 100    # Berlin wird im Spiel rund 37000 Einwohner gross
GROSSSTADT_AB = 200_000   # ab hier "city": waechst im Spiel schneller

NACH_KARTE = Transformer.from_crs("EPSG:4326", KRS, always_xy=True)
NACH_GEO = Transformer.from_crs(KRS, "EPSG:4326", always_xy=True)
GEOD = Geod(ellps="GRS80")


def auf_karte(zeile, spalte):
    """Liegt das Feld weit genug vom Rand fuer Staedte, Werke und Schutzgebiete?"""
    return 12 <= zeile < ZEILEN - 12 and 12 <= spalte < SPALTEN - 12


def quellen_laden():
    """Laedt fehlende Quelldateien in den Zwischenspeicher."""
    CACHE.mkdir(exist_ok=True)
    for name, url in QUELLEN.items():
        ziel = CACHE / name
        if ziel.exists():
            continue
        print("Lade", url)
        anfrage = urllib.request.Request(url, headers={"User-Agent": "map-data-import/1.0 (Python urllib)"})
        teil = ziel.with_suffix(".teil")
        with urllib.request.urlopen(anfrage, timeout=120) as antwort, open(teil, "wb") as datei:
            shutil.copyfileobj(antwort, datei)
        teil.rename(ziel)


def polygone(datei, feld=None, wert=None):
    """Liest Polygone rund um Mitteleuropa in Kartenprojektion, wahlweise nur mit feld == wert."""
    ergebnis = []
    with shapefile.Reader(str(CACHE / datei), encoding="utf-8") as shp:
        for eintrag in shp.iterShapeRecords(bbox=[-3, 44, 24, 58]):
            if feld and eintrag.record[feld] != wert:
                continue
            geo = eintrag.shape.__geo_interface__
            teile = geo["coordinates"] if geo["type"] == "MultiPolygon" else [geo["coordinates"]]
            for teil in teile:
                xs, ys = zip(*(p[:2] for p in teil[0]))
                if max(xs) < -3 or min(xs) > 24 or max(ys) < 44 or min(ys) > 58:
                    continue
                ergebnis.append((teil, max(xs) - min(xs) > 60))
    fertig = []
    for teil, gross in ergebnis:
        if gross:  # Eurasien vorher zuschneiden: weit entfernte Punkte sind in EPSG:3035 ungueltig
            teil = [[(min(max(x, -20), 45), min(max(y, 32), 68)) for x, y, *_ in ring] for ring in teil]
        fertig.append(transform_geom("EPSG:4326", KRS, {"type": "Polygon", "coordinates": teil}))
    return fertig


def maske(formen):
    """Rastert Polygone auf das Kartengitter."""
    return rasterize(formen, out_shape=(ZEILEN, SPALTEN), transform=TRANSFORM, dtype="uint8").astype(bool)


def flussfelder(dateien=FLUESSE):
    """Liest die Flusslinien und rastert sie auf das Kartengitter."""
    felder = set()
    for datei in dateien:
        with shapefile.Reader(str(CACHE / datei), encoding="utf-8") as shp:
            for form in shp.iterShapes(bbox=[-3, 44, 24, 58]):
                geo = form.__geo_interface__
                for linie in geo["coordinates"] if geo["type"] == "MultiLineString" else [geo["coordinates"]]:
                    # Weit entfernte Punkte wegkuerzen, sie sind in EPSG:3035 ungenau.
                    x, y = NACH_KARTE.transform(*np.clip(np.array([p[:2] for p in linie]), [-20, 32], [45, 68]).T)
                    felder |= gewaesser.linie_zu_feldern((OBEN - y) / FELD_M, (x - LINKS) / FELD_M, (ZEILEN, SPALTEN))
    return felder


def gelaende():
    """Liefert die Hoehe in Metern je Feld."""
    hoehe = np.full((ZEILEN, SPALTEN), np.nan, dtype="float32")
    for name in HOEHENDATEIEN:
        teil = np.full_like(hoehe, np.nan)
        with rasterio.open(CACHE / name) as quelle:
            reproject(rasterio.band(quelle, 1), teil, dst_transform=TRANSFORM, dst_crs=KRS,
                      src_crs="EPSG:4326", dst_nodata=np.nan, resampling=Resampling.bilinear)
        hoehe = np.where(np.isnan(hoehe), teil, hoehe)
    fehlend = int(np.isnan(hoehe).sum())
    if fehlend > ZEILEN * 2:
        raise SystemExit(f"{fehlend} Felder ohne Hoehenwert, Ausschnitt nicht abgedeckt")
    if fehlend:  # schmale Naht zwischen den Kacheln: von links auffuellen
        for spalte in range(1, SPALTEN):
            luecke = np.isnan(hoehe[:, spalte])
            hoehe[luecke, spalte] = hoehe[luecke, spalte - 1]
    return hoehe


def in_stufen(hoehe, land):
    """Rechnet Meter in Spielstufen um: 0 = Meer, Land immer mindestens 1."""
    anteil = np.clip(hoehe / REGION.get("hoechste_m", HOECHSTE_M), 0, 1) ** EXPONENT
    return np.where(land, 1 + np.floor(anteil * (STUFEN - 1) + 0.5), 0).astype(int)


def in_grauwerte(stufen):
    """Kehrt die Formel aus GreyscaleToMapHeights() (src/heightmap.cpp) um."""
    grau = np.where(stufen > 0, 1 + np.ceil((stufen - 1) * 255 / STUFEN), 0).astype(int)
    zurueck = np.where(grau > 0, 1 + (grau - 1) * STUFEN // 255, 0)
    assert (zurueck == stufen).all() and grau.max() <= 255
    return grau.astype("uint8")


def main():
    if len(sys.argv) > 1:
        if sys.argv[1] not in REGIONEN:
            raise SystemExit(f"Unbekannte Region, moeglich sind: {', '.join(REGIONEN)}")
        region_setzen(sys.argv[1])
    quellen_laden()
    AUSGABE.mkdir(exist_ok=True)
    land = maske(polygone(LAND))
    grenze = polygone(*REGION["grenze"])
    gebiet = maske(grenze)
    deutschland = maske(polygone(LAENDER, "ADM0_A3", REGION.get("land", "DEU")))
    kontrolle = {n: STADTMITTEN[n] for n in REGION["kontrolle"]}
    hoehe = gelaende()
    stufen = in_stufen(hoehe, land)
    seen = maske([form for datei in SEEN for form in polygone(datei)])
    # Die erste Datei enthaelt nur die grossen Stroeme; sie gelten als schiffbar.
    stufen, wasser, wasserbericht, _ = gewaesser.einpassen(
        stufen, flussfelder(), {(int(z), int(s)) for z, s in np.argwhere(seen)}, flussfelder(FLUESSE[:1]))
    (AUSGABE / f"{NAME}_gewaesser.json").write_text(
        json.dumps(gewaesser.rechtecke(wasser), separators=(",", ":")) + "\n", encoding="utf-8")

    bericht = [f"Ausschnitt: {KRS}, Rechtswert {LINKS:.0f} bis {LINKS + BREITE_M:.0f}, "
               f"Hochwert {OBEN - HOEHE_M:.0f} bis {OBEN:.0f}",
               f"{ZEILEN} x {SPALTEN} Felder, {FELD_M:.1f} m je Feld, Landanteil {land.mean():.1%}", wasserbericht, ""]

    # Staedte. Im Spiel ist x die Bildzeile und y die Bildspalte (Drehung im Uhrzeigersinn).
    # TranslateCoordinates() rechnet x * MaxX() und schneidet ab; MaxX() ist ZEILEN - 1, MaxY() ist SPALTEN - 1.
    liste, punkte = [], []
    staedte = STAEDTE.with_name(REGION["staedte"]) if "staedte" in REGION else STAEDTE
    for s in REGION["auswahl"](json.loads(staedte.read_text(encoding="utf-8"))):
        rechts, hoch = NACH_KARTE.transform(s["laenge"], s["breite"])
        spalte, zeile = int((rechts - LINKS) / FELD_M), int((OBEN - hoch) / FELD_M)
        if not auf_karte(zeile, spalte):
            continue  # Stadt eines Nachbarlandes ausserhalb des Ausschnitts
        # Die Liste ist nach Einwohnern sortiert: Von zwei Orten unter dem Mindestabstand bleibt der groessere.
        if REGION.get("ausduennen") and any(abs(zeile - z) + abs(spalte - sp) < 20 for _, z, sp in punkte):
            continue
        liste.append({"name": s["name"], "population": REGION.get("im_spiel", lambda e: round(e / EINWOHNER_TEILER))(s["einwohner"]),
                      "city": s["einwohner"] >= REGION.get("grossstadt_ab", GROSSSTADT_AB),
                      "x": round((zeile + 0.5) / (ZEILEN - 1), 7), "y": round((spalte + 0.5) / (SPALTEN - 1), 7)})
        punkte.append((s["name"], zeile, spalte))
        if not deutschland[zeile, spalte]:
            bericht.append(f"HINWEIS {s['name']}: Feld liegt laut Natural Earth nicht auf dem Land der Region")
    (AUSGABE / f"{NAME}_staedte.json").write_text(
        json.dumps(liste, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    Image.fromarray(in_grauwerte(stufen)).save(AUSGABE / f"{NAME}.png", optimize=True)

    bericht.append(f"{len(liste)} Staedte, kleinste: {liste[-1]['name']}")
    # Kontrolle: Importdatei wie das Spiel lesen und zurueck in Breite/Laenge rechnen.
    bericht.append("Kontrollstaedte (Feld im Spiel, Abweichung zur bekannten Stadtmitte, Gelaende):")
    felder, fehler = {}, []
    for s in json.loads((AUSGABE / f"{NAME}_staedte.json").read_text(encoding="utf-8")):
        if s["name"] not in kontrolle:
            continue
        x, y = (int(np.float32(s[k]) * np.float32(n - 1)) for k, n in (("x", ZEILEN), ("y", SPALTEN)))
        laenge, breite = NACH_GEO.transform(LINKS + (y + 0.5) * FELD_M, OBEN - (x + 0.5) * FELD_M)
        soll = kontrolle[s["name"]]
        abweichung = GEOD.inv(laenge, breite, soll[1], soll[0])[2] / 1000
        felder[s["name"]] = (x, y)
        if abweichung > 3 or not land[x, y]:
            fehler.append(s["name"])
        bericht.append(f"  {s['name']:8} X={x:4} Y={y:4}  {breite:.3f} N {laenge:.3f} O  "
                       f"{abweichung:.2f} km  {hoehe[x, y]:.0f} m = Stufe {stufen[x, y]}")
    bericht.append("Entfernungen (Karte gegen Erdoberflaeche):")
    namen = list(kontrolle)
    for i, a in enumerate(namen):
        for b in namen[i + 1:]:
            karte = math.dist(felder[a], felder[b]) * FELD_M / 1000
            erde = GEOD.inv(*kontrolle[a][::-1], *kontrolle[b][::-1])[2] / 1000
            if abs(karte - erde) > 5:
                fehler.append(f"{a}-{b}")
            bericht.append(f"  {a}-{b}: {karte:.1f} km / {erde:.1f} km")
    spitze = np.where(gebiet, hoehe, -np.inf)
    z, s = np.unravel_index(spitze.argmax(), spitze.shape)
    laenge, breite = NACH_GEO.transform(LINKS + (s + 0.5) * FELD_M, OBEN - (z + 0.5) * FELD_M)
    bericht.append(f"Hoechster Punkt der Region: {hoehe[z, s]:.0f} m bei {breite:.3f} N {laenge:.3f} O")
    nah = sorted((abs(a[1] - b[1]) + abs(a[2] - b[2]), a[0], b[0])
                 for i, a in enumerate(punkte) for b in punkte[i + 1:])
    bericht.append("Stadtpaare unter dem Mindestabstand von 20 Feldern: "
                   + (", ".join(f"{a}-{b} ({d})" for d, a, b in nah if d < 20) or "keine"))
    bericht.append("ERGEBNIS: " + ("FEHLER bei " + ", ".join(fehler) if fehler else "alle Kontrollen bestanden"))
    (AUSGABE / f"{NAME}_pruefung.txt").write_text("\n".join(bericht) + "\n", encoding="utf-8")
    print("\n".join(bericht))

    vorschau(np.where(wasser, 0, stufen), grenze, liste, punkte, kontrolle)
    if fehler:
        raise SystemExit(1)


def schriftart(groesse):
    """Sucht eine Schrift mit Umlauten; Pillows eingebaute Schrift hat keine."""
    for name in ("DejaVuSans.ttf", "LiberationSans-Regular.ttf", "NotoSans-Regular.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, groesse)
        except OSError:
            continue
    return ImageFont.load_default(groesse)


def vorschau(stufen, grenze, liste, punkte, kontrolle):
    """Zeichnet Gelaende, Landesgrenze und Staedte; Norden ist oben."""
    farben = np.array([(70, 120, 170)] + [tuple(int(a + (b - a) * i / (STUFEN - 1)) for a, b in
                                                 zip((95, 150, 80), (250, 245, 235))) for i in range(STUFEN)], dtype="uint8")
    bild = Image.fromarray(farben[stufen]).resize((1400 * SPALTEN // ZEILEN, 1400), Image.LANCZOS)
    f = 1400 / ZEILEN
    stift = ImageDraw.Draw(bild)
    schrift, gross = schriftart(11), schriftart(20)
    for form in grenze:
        ring = [((x - LINKS) / FELD_M * f, (OBEN - y) / FELD_M * f) for x, y in form["coordinates"][0]]
        stift.line(ring, fill=(60, 60, 60), width=2)
    for s, (name, zeile, spalte) in zip(liste, punkte):
        x, y, r = (spalte + 0.5) * f, (zeile + 0.5) * f, 2 + math.sqrt(s["population"]) / 25
        wichtig = name in kontrolle
        stift.ellipse((x - r, y - r, x + r, y + r), fill=(200, 30, 30) if wichtig else (30, 30, 30))
        if wichtig or s["city"]:
            stift.text((x + r + 2, y - 8), name, font=gross if wichtig else schrift,
                       fill=(150, 0, 0) if wichtig else (0, 0, 0), stroke_width=2, stroke_fill=(255, 255, 255))
    bild.save(AUSGABE / f"{NAME}_vorschau.png", optimize=True)


if __name__ == "__main__":
    main()
