#!/usr/bin/env python3
"""Leitet die Grafik der Autobahn aus den Strassen von ModernGFX ab (GPL v2, wie dieses Projekt).

Aufruf: grafik.py <52564d01-ModernGFX-0.1.0.tar> <Zielordner>    aufgerufen von bauen.sh
Uebernommen wird nur der Asphalt, dunkler und blaeulich, mit durchgehender Mittellinie und Randstreifen. Gras und Schnee
daneben bleiben durchsichtig, denn die zeichnet das Spiel. Schreibt PNG-Dateien und bilder.pnml fuer autobahn.nml.
"""

import pathlib
import struct
import sys
import tarfile

import numpy as np
from nml.palette import palette_data
from PIL import Image, ImageDraw

PALETTE = np.frombuffer(palette_data[0], np.uint8).reshape(256, 3).astype(int)
ERSTE_STRASSE = 1332                       # 19 Formen in der Reihenfolge von GetRoadSpriteOffset()
TUNNEL = (2389, 2391, 2393, 2395)          # Einfahrten nach NE, SE, SW, NW
TOENUNG = np.array([0.66, 0.78, 1.02])     # Faktoren fuer Rot, Gruen, Blau
LINIE, RAND = (238, 238, 225), (190, 195, 200)
HALBE_BREITE = 0.225                       # Randstreifen, gemessen ab der Mitte des Feldes
# Mitten der Feldkanten in Feldkoordinaten; x waechst im Bild nach links unten, y nach rechts unten.
NW, SW, SE, NE = (0.5, 0), (1, 0.5), (0.5, 1), (0, 0.5)
MITTE = (0.5, 0.5)
GERADE = {0: (NW, SE), 1: (NE, SW), 11: (NE, SW), 12: (NW, SE), 13: (NE, SW), 14: (NW, SE),
          15: (NE, MITTE), 16: (SE, MITTE), 17: (SW, MITTE), 18: (NW, MITTE)}
KURVEN = {7: (1, 0), 8: (0, 0), 9: (0, 1), 10: (1, 1)}  # Ecke, um die die Kurve fuehrt
HOEHE = {11: lambda x, y: 1 - x, 12: lambda x, y: y, 13: lambda x, y: x, 14: lambda x, y: 1 - y}


class Grf:
    """Sprites einer GRF-Datei im Container-Format 2."""

    def __init__(self, daten):
        self.d = daten
        if self.d[:10] != b"\0\0GRF\x82\r\n\x1a\n":
            raise SystemExit("Keine GRF-Datei mit Container-Format 2")
        ende = 14 + struct.unpack("<I", self.d[10:14])[0]
        # Action A ersetzt Sprites des Grundspiels: Anzahl der Bloecke, je Block Laenge und erste Nummer, danach die Bilder.
        p, self.nummern, offen = 15, {}, []
        while (n := struct.unpack("<I", self.d[p:p + 4])[0]):
            inhalt = self.d[p + 5:p + 5 + n]
            if self.d[p + 4] == 0xFD:
                if offen:
                    self.nummern.setdefault(offen.pop(0), struct.unpack("<I", inhalt)[0])
            else:
                offen = []
                if self.d[p + 4] == 0xFF and inhalt[:1] == b"\x0A":
                    for i in range(inhalt[1]):
                        laenge, erste = struct.unpack("<BH", inhalt[2 + 3 * i:5 + 3 * i])
                        offen += range(erste, erste + laenge)
            p += 5 + n
        p, self.bilder = ende, {}
        while (nummer := struct.unpack("<I", self.d[p:p + 4])[0]):
            n = struct.unpack("<I", self.d[p + 4:p + 8])[0]
            self.bilder.setdefault(nummer, []).append((p + 8, n))
            p += 8 + n

    def bild(self, sprite, zoom):
        """Liefert (Pixel mit RGBA und meist Palettenfarbe, x, y). zoom: 0 = normal, 1 = vierfach."""
        for ort, n in self.bilder[self.nummern[sprite]]:
            art, z, h, b, x, y = struct.unpack("<BBHHhh", self.d[ort:ort + 10])
            if art & 3 == 3 and z == zoom:
                return self._lesen(self.d[ort + 10:ort + n], art, h, b), x, y
        raise SystemExit(f"Sprite {sprite} fehlt mit 32 Bit, Zoom {zoom}")

    @staticmethod
    def _lesen(roh, art, h, b):
        tiefe = (3 if art & 1 else 0) + (art >> 1 & 1) + (art >> 2 & 1)
        groesse, i, aus = h * b * tiefe, 0, bytearray()
        if art & 8:
            groesse, i = struct.unpack("<I", roh[:4])[0], 4
        while len(aus) < groesse:
            c = roh[i]
            i += 1
            if c < 128:
                n = c or 128
                aus += roh[i:i + n]
                i += n
            else:
                zurueck = (c & 7) << 8 | roh[i]
                i += 1
                for _ in range(32 - (c >> 3)):
                    aus.append(aus[-zurueck])
        if not art & 8:
            return np.frombuffer(bytes(aus), np.uint8).reshape(h, b, tiefe)
        pixel = np.zeros((h, b, tiefe), np.uint8)
        breit = 4 if groesse > 65536 else 2
        for zeile in range(h):
            p, letztes = int.from_bytes(aus[zeile * breit:(zeile + 1) * breit], "little"), False
            while not letztes:
                if b > 256:
                    n, links = struct.unpack("<HH", aus[p:p + 4])
                    letztes, n, p = bool(n >> 15), n & 0x7FFF, p + 4
                else:
                    letztes, n, links, p = bool(aus[p] >> 7), aus[p] & 0x7F, aus[p + 1], p + 2
                pixel[zeile, links:links + n] = np.frombuffer(bytes(aus[p:p + n * tiefe]), np.uint8).reshape(n, tiefe)
                p += n * tiefe
        return pixel


def umgebung(maske, r):
    """Mittelwert (bei Masken: Anteil gesetzter Pixel) im Quadrat mit Radius r."""
    s = np.pad(maske.astype(float), ((r + 1, r), (r + 1, r))).cumsum(0).cumsum(1)
    k = 2 * r + 1
    return (s[k:, k:] - s[:-k, k:] - s[k:, :-k] + s[:-k, :-k]) / k ** 2


def linien(form, zoom, y_oben):
    """Linienzuege in Bildkoordinaten: Liste aus (Punkte, Farbe, Breite)."""
    gross = 4 if zoom else 1

    def ort(x, y):
        hoch = 8 * HOEHE[form](x, y) if form in HOEHE else 0
        return (32 + (y - x) * 32) * gross - 0.5, ((x + y) * 16 - hoch) * gross - y_oben - 0.5

    if form in GERADE:
        (ax, ay), (bx, by) = GERADE[form]
        quer = (0, 1) if ay == by else (1, 0)
        zuege = [[(ax + v * quer[0], ay + v * quer[1]), (bx + v * quer[0], by + v * quer[1])] for v in (0, -HALBE_BREITE, HALBE_BREITE)]
    elif form in KURVEN:
        ex, ey = KURVEN[form]
        winkel = np.linspace(0, np.pi / 2, 25)
        zuege = [[(ex + (1 - 2 * ex) * r * np.cos(w), ey + (1 - 2 * ey) * r * np.sin(w)) for w in winkel]
                 for r in (0.5, 0.5 - HALBE_BREITE, 0.5 + HALBE_BREITE)]
    else:
        return []  # Kreuzungen behalten die gestrichelten Linien
    mitte, *raender = [[ort(*p) for p in z] for z in zuege]
    if not zoom:
        return [(mitte, LINIE, 1)]
    return [(mitte, LINIE, 4), *((r, RAND, 2) for r in raender)]


def faerben(grf, sprite, zoom, form=None):
    """Asphalt eines Sprites als RGBA-Bild."""
    pixel, x, y = grf.bild(sprite, zoom)
    deckend = pixel[:, :, 3] > 0
    index = pixel[:, :, 4].astype(int) if pixel.shape[2] == 5 else np.zeros(deckend.shape, int)  # 0 = steht in RGB
    rgb = pixel[:, :, :3].astype(float)
    farbig = PALETTE[index] * rgb.max(2, keepdims=True) / 128
    rgb = np.where(index[:, :, None] > 0, farbig, rgb)
    # Asphalt ist grau, einzelne graue Halme im Gras und gruene Pixel am Rand gleicht die Umgebung aus.
    grau = deckend & (rgb.max(2) - rgb.min(2) < 25)
    r = 3 if zoom else 1
    asphalt = deckend & (umgebung(grau, r) > 0.5 * umgebung(deckend, r))
    hell = rgb.max(2)
    if form is None:  # Tunnel: Portal (warmes Grau) und Oeffnung (fast schwarz) bleiben, wie sie sind
        kalt = grau & (rgb[:, :, 2] > rgb[:, :, 0] + 3) & (hell > 45) & (hell < 125)
        asphalt &= kalt | (hell > 125) & (umgebung(kalt, 4 if zoom else 1) > 0.6)
    grundton = np.where(grau, hell, np.median(hell[asphalt & grau]))  # gruene Pixel im Asphalt
    markierung = asphalt & (grundton > 190)
    if linien(form, zoom, y):  # alte Striche entfernen, sonst laegen sie in Kurven neben der neuen Linie
        weg = umgebung(markierung, 2 if zoom else 1) > 1e-6
        for _ in range(2):  # vom Rand her auffuellen
            anteil = umgebung(asphalt & ~weg, 4 if zoom else 2)
            grundton = np.where(weg & (anteil > 1e-6), umgebung(np.where(asphalt & ~weg, grundton, 0), 4 if zoom else 2) / np.maximum(anteil, 1e-9), grundton)
            weg &= anteil <= 1e-6
        markierung[:] = False
    ton = np.repeat(grundton[:, :, None], 3, 2)
    ton = np.where(markierung[:, :, None], ton, ton * TOENUNG)
    bild = Image.fromarray(ton.clip(0, 255).astype(np.uint8), "RGB")
    if form is not None:
        stift = ImageDraw.Draw(bild)
        for punkte, farbe, breite in linien(form, zoom, y):
            stift.line(punkte, fill=farbe, width=breite)
    bild.putalpha(Image.fromarray((asphalt * 255).astype(np.uint8), "L"))
    return bild, x, y


def mit_palette(bild):
    """Bild mit 8 Bit aus dem festen Teil der DOS-Palette; 0 ist durchsichtig."""
    a = np.asarray(bild).astype(int)
    fest = np.arange(1, 24)  # Grau- und Blaugrautoene, ohne Firmenfarben
    abstand = ((a[:, :, None, :3] - PALETTE[fest][None, None]) ** 2).sum(3)
    index = np.where(a[:, :, 3] > 0, fest[abstand.argmin(2)], 0).astype(np.uint8)
    aus = Image.fromarray(index, "P")
    aus.putpalette(PALETTE.astype(np.uint8).tobytes())
    return aus


def bogen(ordner, name, bilder):
    """Legt Bilder nebeneinander ab; liefert die Ausschnitte."""
    blatt = Image.new("RGBA", (sum(b.width + 1 for b, _, _ in bilder), max(b.height for b, _, _ in bilder)))
    ausschnitte, links = [], 0
    for b, x, y in bilder:
        blatt.paste(b, (links, 0))
        ausschnitte.append(f"[{links}, 0, {b.width}, {b.height}, {x}, {y}]")
        links += b.width + 1
    blatt.save(ordner / f"{name}_32.png")
    return blatt, ausschnitte


def main():
    archiv, ziel = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    ziel.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archiv) as t:
        grf = Grf(t.extractfile(next(m for m in t if m.name.endswith("moderngfx.grf"))).read())
    formen = [(ERSTE_STRASSE + i, i) for i in range(19)]
    text = []
    for name, liste in (("strasse", formen), ("bruecke", [formen[i] for i in (0, 1, 11, 12, 13, 14)]), ("tunnel", [(s, None) for s in TUNNEL])):
        klein, stellen = bogen(ziel, f"{name}_1x", [faerben(grf, s, 0, f) for s, f in liste])
        mit_palette(klein).save(ziel / f"{name}_1x_8.png")
        _, gross = bogen(ziel, f"{name}_4x", [faerben(grf, s, 1, f) for s, f in liste])
        text.append(f'spriteset(bilder_{name}, "{name}_1x_8.png") {{ {" ".join(stellen)} }}\n'
                    f'alternative_sprites(bilder_{name}, ZOOM_LEVEL_NORMAL, BIT_DEPTH_32BPP, "{name}_1x_32.png") {{ {" ".join(stellen)} }}\n'
                    f'alternative_sprites(bilder_{name}, ZOOM_LEVEL_IN_4X, BIT_DEPTH_32BPP, "{name}_4x_32.png") {{ {" ".join(gross)} }}\n')
    (ziel / "bilder.pnml").write_text("".join(text), encoding="utf-8")


if __name__ == "__main__":
    main()
