#!/usr/bin/env python3
"""Plant zweigleisige Strecken fuer netztest.py: ein Gleis je Richtung, mit Einbahnsignalen.

Das zweite Gleis ist das erste, um einen festen Schritt schraeg verschoben. Damit sich beide nie schneiden,
benutzt eine Strecke nur zwei Fahrtrichtungen, zum Beispiel Nordwest und Suedwest.
"""

import functools
import heapq
import math

import erzeuge_karte as karte
import zugtest
from liefertest import BAEUME, FREI, RICHTUNGEN, STRASSE, WASSER


def plus(a, b, n=1):
    return a[0] + n * b[0], a[1] + n * b[1]


def mal(a, b):
    return a[0] * b[0] + a[1] * b[1]


def abstand(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


class Bahnhof(zugtest.Bahnhof):
    """Zwei oder vier Bahnsteige an zwei Streckengleisen (Reihen 0 und 1), verbunden durch ein Gleiskreuz.

    Bei vier Bahnsteigen liegen die aeusseren in den Reihen -1 und 2 und muenden vor dem Gleiskreuz ein.
    """

    def __init__(self, x, y, r, p, laenge, anzahl=2):
        super().__init__(x, y, r, p, laenge)
        self.p = p
        self.aussen = [] if anzahl == 2 else [(-1, 0), (2, 1)]  # (Reihe, Reihe der Einmuendung)
        self.reihen = [0, 1, *(j for j, _ in self.aussen)]
        self.kreuz = laenge + (1 if anzahl == 2 else 2)
        self.steige = [self.feld(i, j) for i in range(laenge) for j in self.reihen]
        self.ecke = min(f[0] for f in self.steige), min(f[1] for f in self.steige)
        self.anschluss = self.feld(self.kreuz + 2)
        self.felder = {self.depot, *(self.feld(i, j) for i in range(self.kreuz + 3) for j in (0, 1)),
                       *(self.feld(i, j) for i in range(laenge + 2) for j, _ in self.aussen)} - {self.anschluss}

    def schritte(self, mit_depot):
        f, n, m = self.feld, self.laenge, self.kreuz
        gleise = [(f(i - 1, j), f(i, j), f(i + 1, j)) for i in range(n, m + 2) for j in (0, 1)]
        for j, innen in self.aussen:
            gleise += [(f(n - 1, j), f(n, j), f(n + 1, j)), (f(n, j), f(n + 1, j), f(n + 1, innen)),
                       (f(n + 1, j), f(n + 1, innen), f(n + 2, innen))]
        gleise += [(f(m - 1, j), f(m, j), f(m, 1 - j)) for j in (0, 1)]
        gleise += [(f(m, 1 - j), f(m, j), f(m + 1, j)) for j in (0, 1)]
        return [[2, *self.ecke, int(self.r[0] != 0), n, len(self.reihen)], *([0, *a, *b, *c] for a, b, c in gleise),
                *([3, *f(n, j), *f(n + zugtest.SIGNAL, j)] for j in self.reihen), *([[4, *self.depot, *f(0)]] if mit_depot else [])]

    def rechteck(self):
        masse = (self.laenge, len(self.reihen)) if self.r[0] else (len(self.reihen), self.laenge)
        return f"[{self.ecke[0]}, {self.ecke[1]}, {masse[0]}, {masse[1]}]"


class Durchgang(Bahnhof):
    """Zielbahnhof zum Durchfahren mit anzahl Bahnsteigen in den Reihen 0, -1, ...

    Die Zuege fahren auf Reihe 0 ein und faechern sich auf, verlassen den Bahnsteig am anderen Ende und kehren
    ueber eine Wendeschleife auf Reihe 2 am Bahnhof vorbei zurueck.
    """

    def __init__(self, x, y, r, p, laenge, anzahl=2):
        super().__init__(x, y, r, p, laenge)
        self.reihen = [-j for j in range(anzahl)]
        self.kreuz = laenge + anzahl + 1
        self.anschluss = self.feld(self.kreuz + 2)
        self.steige = [self.feld(i, j) for i in range(laenge) for j in self.reihen]
        self.ecke = min(f[0] for f in self.steige), min(f[1] for f in self.steige)
        self.felder = {self.feld(*f) for weg in self.wege() for f in weg[1:-1]} | set(self.steige) \
            | {self.feld(self.kreuz + 2, 1)}

    def wege(self):
        """Die Gleise als Feldfolgen in Bahnhofskoordinaten (laengs, Reihe); Anfang und Ende sind nur Anschluss."""
        n, anzahl, m = self.laenge, len(self.reihen), self.kreuz
        wege = []
        for j in range(anzahl):
            ein = [(i, 0) for i in range(m + 2, n + anzahl - 1, -1)]
            for s in range(j):
                ein += [(n + anzahl - s, -s - 1), (n + anzahl - s - 1, -s - 1)]
            ein += [(i, -j) for i in range(n + anzahl - j - 1, n - 2, -1)]
            wege.append(ein)
            # Die Ausfahrt ist das Spiegelbild der Einfahrt.
            wege.append([(n - 1 - i, z) for i, z in reversed(ein)])
        wende = -anzahl - 3
        schleife = [(wende + 2, 0), (wende + 1, 0), (wende, 0), (wende, 1), (wende, 2),
                    *((i, 2) for i in range(wende + 1, m + 1)), (m, 1), (m + 1, 1), (m + 2, 1)]
        return [*wege, schleife]

    def schritte(self, mit_depot):
        f = self.feld
        stuecke = {}
        for weg in self.wege():
            for a, b, c in zip(weg, weg[1:], weg[2:]):
                if not (0 <= b[0] < self.laenge and b[1] in self.reihen):  # Bahnsteige sind schon Gleis
                    stuecke[b, frozenset((a, c))] = [0, *f(*a), *f(*b), *f(*c)]
        return [[2, *self.ecke, int(self.r[0] != 0), self.laenge, len(self.reihen)], *stuecke.values(),
                *([5, *f(-1, j), *f(0, j)] for j in self.reihen), [5, *f(1, 2), *f(0, 2)]]


def passt(k, f, hinein, hinaus):
    """Passt das Gleis auf das Gelaende? Auf schraegen Feldern baut das Spiel ein Fundament.

    Die Kante eines Feldes liegt dann so hoch wie ihre hoehere Ecke. Gerade Gleise duerfen um eine Stufe
    steigen, Kurven nicht.
    """
    nord, west, ost, sued = k.ecken(*f)
    if max(nord, west, ost, sued) - min(nord, west, ost, sued) > 1:
        return False
    kante = {(1, 0): max(west, sued), (0, 1): max(ost, sued), (-1, 0): max(nord, ost), (0, -1): max(nord, west)}
    return hinein == hinaus or kante[-hinein[0], -hinein[1]] == kante[hinaus]


def bruecke(k, f, n, s):
    """Kuerzeste Bruecke, die fuer beide Gleise passt, sonst 0."""
    for weite in range(2, 15):
        gut = True
        for a in (f, plus(f, s)):
            hoehe, b = k.ecken(*a)[0], plus(a, n, weite)
            if not (4 <= b[0] < k.breite - 4 and 4 <= b[1] < k.breite - 4):
                return 0
            for i in range(1, weite):
                m = plus(a, n, i)
                if m in k.belegt or k.art(*m) not in (WASSER, FREI, BAEUME) or max(k.ecken(*m)) > hoehe \
                        or k.roh[m[1] * k.breite + m[0]] & 0x0C:
                    return 0
            gut = gut and k.bauplatz(*b) and k.ecken(*b)[0] == hoehe
        if gut:
            return weite
    return 0


def suchen(k, quelle, laenge, steige, richtungen, s, ziele, mitte, grenze, rand=2):
    """Guenstigster Weg des ersten Gleises; das zweite liegt um s daneben.

    ziele {Feld: [(Richtung, Daten, Sperrfelder)]}: Das Feld muss nach zwei geraden Schritten erreicht werden.
    Liefert Kosten, Bahnhof, Felder und Daten oder None.
    """
    starts = {}
    for b in zugtest.bahnhoefe(k, quelle, laenge, functools.partial(Bahnhof, anzahl=steige), rand):
        if b.r in richtungen and mal(b.p, s) == 1:
            starts.setdefault((b.anschluss, b.r, b.r), b)

    def rest(f):
        return max(abs(f[0] - mitte[0]) + abs(f[1] - mitte[1]) - 24, 0) if mitte else 0

    def begehbar(f, n):
        if not k.befahrbar(*f):
            return False
        return zugtest.uebergang(k, f, n) if k.art(*f) == STRASSE else passt(k, f, n, n)

    kosten, vor = dict.fromkeys(starts, 0), {}
    reihe = [(rest(z[0]), 0, z) for z in starts]
    heapq.heapify(reihe)
    while reihe:
        summe, c, z = heapq.heappop(reihe)
        f, r, q = z
        if summe >= grenze:
            return None
        if c > kosten[z]:
            continue
        for d, daten, sperre in ziele.get(f, ()) if r == q and z in vor and abstand(f, vor[z][0]) == 1 else ():
            if d != r or not passt(k, f, r, r):
                continue
            weg = [z]
            while weg[-1] in vor:
                weg.append(vor[weg[-1]])
            a, felder = starts[weg[-1]], [w[0] for w in reversed(weg)]
            beide = {*felder, *(plus(w, s) for w in felder[2:-2])}
            if not beide & (a.felder | sperre) and not a.felder & sperre:
                return c, a, felder, daten
        rampe = z in vor and abstand(f, vor[z][0]) > 1
        gerade = rampe or z not in vor or STRASSE in (k.art(*f), k.art(*plus(f, s)))
        for n in richtungen:
            if (n != r and gerade) or not passt(k, f, r, n) or not passt(k, plus(f, s), r, n):
                continue
            g = plus(f, n)
            folge = []
            if begehbar(g, n) and begehbar(plus(g, s), n):
                folge.append((g, sum(5 if k.art(*t) == STRASSE else 1.3 if k.art(*t) == BAEUME else 1 for t in (g, plus(g, s))) / 2))
            if n == r and not gerade and all(k.eben(*t) and k.art(*t) in (FREI, BAEUME) for t in (f, plus(f, s))) \
                    and (weite := bruecke(k, f, n, s)):
                folge.append((plus(f, n, weite), 8 + 2 * weite))
            for g, preis in folge:
                neu, ns = c + preis + (0.5 if n != r else 0) + (0 if k.eben(*g) else 1), (g, n, r)
                if neu < kosten.get(ns, math.inf):
                    kosten[ns], vor[ns] = neu, z
                    heapq.heappush(reihe, (neu + rest(g), neu, ns))
    return None


def zweites_gleis(felder, s, anfang, ende):
    """Verschiebt das erste Gleis um s und passt beide Enden an die festen Felder anfang und ende an."""
    weg = [plus(f, s) for f in felder]
    if weg[0] == anfang:
        weg.pop(0)
    elif abstand(weg[0], anfang) == 2:
        weg.insert(0, ((weg[0][0] + anfang[0]) // 2, (weg[0][1] + anfang[1]) // 2))
    if weg[-1] == ende:
        weg.pop()
    elif abstand(weg[-1], ende) == 2:
        weg.append(((weg[-1][0] + ende[0]) // 2, (weg[-1][1] + ende[1]) // 2))
    assert abstand(weg[0], anfang) == 1 and abstand(weg[-1], ende) == 1, "zweites Gleis schliesst nicht an"
    return [anfang, *weg, ende]


def gleise(weg):
    """Baubefehle fuer alle Felder zwischen dem ersten und dem letzten."""
    schritte = []
    for i in range(1, len(weg) - 1):
        if abstand(weg[i], weg[i + 1]) > 1:
            schritte.append([1, *weg[i], *weg[i + 1]])
        elif abstand(weg[i - 1], weg[i]) == 1:
            schritte.append([0, *weg[i - 1], *weg[i], *weg[i + 1]])
    return schritte


def signale(k, weg, zuglaenge, knoten=frozenset(), halt=None):
    """Einbahnsignale entlang der Fahrtrichtung.

    Der Abstand reicht fuer einen ganzen Zug. Vor Weichen und vor dem Bahnhof (halt) steht immer eines, dahinter
    erst wieder nach einer Zuglaenge, damit kein wartender Zug die Weiche versperrt.
    """
    ort = [0]
    for a, b in zip(weg, weg[1:]):
        ort.append(ort[-1] + abstand(a, b))

    def geeignet(i):
        a, f, b = weg[i - 1:i + 2]
        return abstand(a, f) == abstand(f, b) == 1 and abstand(a, b) == 2 and (a[0] == b[0] or a[1] == b[1]) \
            and f not in knoten and k.art(*f) != STRASSE

    weichen = [i for i, f in enumerate(weg) if f in knoten]
    pflicht = {weg.index(halt)} if halt else set()
    for nummer, w in enumerate(weichen):
        if nummer == 0 or ort[w] - ort[weichen[nummer - 1]] > zuglaenge:  # Beginn einer Weichengruppe
            davor = [i for i in range(1, w) if geeignet(i)]
            pflicht |= {davor[-1]} if davor else set()
    ergebnis, letztes = [], 0
    for i in range(1, len(weg) - 1):
        gesperrt = any(0 <= ort[i] - ort[w] <= zuglaenge for w in weichen)
        weit = ort[i] - letztes > zuglaenge and all(i > j or ort[j] - ort[i] > zuglaenge for j in pflicht)
        if i in pflicht or (weit and not gesperrt and geeignet(i)):
            ergebnis.append([5, *weg[i], *weg[i - 1]])
            letztes = ort[i]
    return ergebnis


def stamm_planen(k, quelle, ziel, laenge, steige, durchgang):
    """Zweigleisige Strecke von Werk zu Werk."""
    ende = list(zugtest.bahnhoefe(k, ziel, laenge, functools.partial(Durchgang if durchgang else Bahnhof, anzahl=steige[1])))
    if not ende:
        raise SystemExit("Kein Platz fuer den Zielbahnhof")
    mitte = [sum(b.anschluss[i] for b in ende) / len(ende) for i in (0, 1)]
    d1 = (1 if mitte[0] > quelle[1] else -1, 0)
    d2 = (0, 1 if mitte[1] > quelle[2] else -1)
    bestes, bester_s = None, None
    for s in ((d1[0] - d2[0], d1[1] - d2[1]), (d2[0] - d1[0], d2[1] - d1[1])):
        ziele = {}
        for b in ende:
            if mal(b.p, s) == 1:
                ziele.setdefault(b.anschluss, []).append(((-b.r[0], -b.r[1]), b, b.felder))
        fund = suchen(k, quelle, laenge, steige[0], (d1, d2), s, ziele, mitte, bestes[0] if bestes else math.inf)
        if fund:
            bestes, bester_s = fund, s
    if not bestes:
        raise SystemExit("Keine zweigleisige Strecke gefunden")
    _, a, felder, b = bestes
    hin = [a.feld(a.kreuz + 1), *felder, b.feld(b.kreuz + 1)]
    return a, b, hin, zweites_gleis(felder, bester_s, a.feld(a.kreuz + 1, 1), b.feld(b.kreuz + 1, 1))


def abzweig_planen(k, quelle, laenge, steige, hin, rueck, erlaubt=None, rand=2, grenze=math.inf):
    """Zweigleisige Strecke vom Werk zu einer Einmuendung in die Stammstrecke (hin, rueck).

    Das Hingleis biegt in das Hingleis des Stamms ein, das Rueckgleis zweigt vom Rueckgleis ab. Das naehere
    Stammgleis wird dabei von einem der beiden eben gekreuzt. erlaubt(Stelle in hin) schraenkt den Ort ein.
    """
    rueckfelder = set(rueck)

    def frei(f):
        return k.eben(*f) and k.art(*f) in (FREI, BAEUME)

    stellen = []
    for i in range(4, len(hin) - laenge - 6):
        if erlaubt and not erlaubt(i):
            continue
        teil = hin[i - 3:i + 5]
        d = (teil[1][0] - teil[0][0], teil[1][1] - teil[0][1])
        if d not in RICHTUNGEN or any(plus(teil[0], d, j) != f for j, f in enumerate(teil)):
            continue
        for w in ((d[1], d[0]), (-d[1], -d[0])):
            nachbarn = [plus(f, w) for f in teil]
            if set(nachbarn) <= rueckfelder and all(frei(f) for f in (*teil, *nachbarn)):
                stellen.append((hin[i], d, w))
    bestes, bester_s = None, None
    for d1 in ((1, 0), (-1, 0)):
        for d2 in ((0, 1), (0, -1)):
            for s in ((d1[0] - d2[0], d1[1] - d2[1]), (d2[0] - d1[0], d2[1] - d1[1])):
                ziele = {}
                for t, d, w in stellen:
                    for n in (w, (-w[0], -w[1])):
                        davor = plus(t, n, -1 if n == w else -2)
                        neben = plus(davor, d, mal(s, d))
                        if k.bauplatz(*davor) and k.bauplatz(*neben) and n in (d1, d2):
                            ziele.setdefault(davor, []).append((n, (t, d, w, n), {neben}))
                fund = suchen(k, quelle, laenge, steige[0], (d1, d2), s, ziele, None, bestes[0] if bestes else grenze, rand)
                if fund:
                    bestes, bester_s = fund, s
    if not bestes:
        raise SystemExit("Keine zweigleisige Einmuendung gefunden")
    _, a, felder, (t, d, w, n) = bestes
    seite = mal(bester_s, d)
    tb = plus(plus(t, d, seite), w)
    neben = plus(felder[-1], d, seite)
    hin2 = [a.feld(a.kreuz + 1), *felder, *([] if n == w else [plus(t, w)]), t, plus(t, d)]
    rueck2 = zweites_gleis(felder, bester_s, a.feld(a.kreuz + 1, 1), plus(neben, n))
    if n == w:
        rueck2.append(tb)
    assert rueck2[-1] == tb, "Rueckgleis erreicht die Weiche nicht"
    rueck2.append(plus(tb, d))
    # Alle Stammfelder, die der Abzweig beruehrt; dort duerfen keine Signale stehen.
    knoten = {f for f in (*hin2[:-1], *rueck2[:-1]) if f in rueckfelder or f in set(hin)}
    return a, hin2, rueck2, knoten


def tabelle(k, werke, kette, a, b, weg, schritte, uebergaenge, zuege, voll):
    name, fracht, von, nach = kette
    felder = sum(abstand(p, q) for p, q in zip(weg, weg[1:]))
    quelle, ziel = (f"[{werke[w][1]}, {werke[w][2]}]" for w in (von, nach))
    print(f"  {name}: {von} -> {nach}, {felder} Felder zweigleisig ({felder * karte.FELD_M / 1000:.0f} km), "
          f"{sum(s[0] == 1 for s in schritte)} Bruecken, {len(uebergaenge)} Bahnuebergaenge, {sum(s[0] == 5 for s in schritte)} Einbahnsignale")
    return (f'{{ art = "Zug", name = "{name}", fracht = "{fracht}", felder = {felder}, bahnsteig = {a.laenge}, zuege = {zuege}, '
            f"voll = {str(voll).lower()}, uebergaenge = {uebergaenge}, schritte = {schritte}, "
            f"von = {a.rechteck()}, nach = {b.rechteck()}, depot = {list(a.depot)}, quelle = {quelle}, ziel = {ziel} }}")


def netz_planen(k, werke, stamm, zweig, laenge, zuege, voll=True, steige=(2, 2), durchgang=False, zweiter=False):
    """Stammstrecke und einmuendende Strecke mit gemeinsamem Zielbahnhof.

    steige: Bahnsteige an den Quellen und am Ziel, je 2 oder 4. durchgang: Der Zielbahnhof wird durchfahren.
    zweiter: Die einmuendende Linie zweigt vor dem Ziel wieder ab und bekommt einen eigenen Zielbahnhof.
    """
    a, b, hin, rueck = stamm_planen(k, werke[stamm[2]], werke[stamm[3]], laenge, steige, durchgang)
    k.belegt |= a.felder | b.felder | set(hin) | set(rueck)
    a2, hin2, rueck2, knoten = abzweig_planen(k, werke[zweig[2]], laenge, steige, hin, rueck)
    k.belegt |= a2.felder | set(hin2) | set(rueck2)
    b2, signal3, gleise3 = b, [], []
    if zweiter:
        # Dasselbe wie beim Abzweig an der Quelle, nur von der anderen Seite gesehen: hin und rueck tauschen.
        zurueck, vor = rueck[::-1], hin[::-1]
        einmuendung = min(i for i, f in enumerate(zurueck) if f in knoten)
        b2, aus, ein, neu = abzweig_planen(k, werke[zweig[3]], laenge, (2, 2), zurueck, vor,
                                           lambda i: i < einmuendung - laenge - 6,
                                           # Am Werk ist neben dem ersten Bahnhof wenig Platz; die Grenze beendet aussichtslose Suchen.
                                           rand=4, grenze=150)
        k.belegt |= b2.felder | set(aus) | set(ein)
        knoten |= neu
        gleise3 = b2.schritte(False) + gleise(aus) + gleise(ein)

    def strassen(*wege):
        return [list(f) for weg in wege for f in weg if k.art(*f) == STRASSE]

    # Fuer die Signale jeweils in Fahrtrichtung und bis in das Gleiskreuz am Bahnhof.
    def kreuz(bahnhof, j):
        return bahnhof.feld(bahnhof.kreuz, j)

    signal1 = signale(k, [kreuz(a, 0), *hin, kreuz(b, 0)], laenge, knoten, hin[-1]) \
        + signale(k, [kreuz(b, 1), *reversed(rueck), kreuz(a, 1)], laenge, knoten, rueck[0])
    if zweiter:
        signal3 = signale(k, [kreuz(b2, 0), *aus], laenge, knoten) \
            + signale(k, [*reversed(ein), kreuz(b2, 1)], laenge, knoten, ein[0])
    signal2 = signale(k, [kreuz(a2, 0), *hin2], laenge, knoten) \
        + signale(k, [*reversed(rueck2), kreuz(a2, 1)], laenge, knoten, rueck2[0])
    return [tabelle(k, werke, stamm, a, b, hin, a.schritte(True) + b.schritte(False) + gleise(hin) + gleise(rueck) + signal1,
                    strassen(hin, rueck), zuege, voll),
            tabelle(k, werke, zweig, a2, b2, hin2, a2.schritte(True) + gleise(hin2) + gleise(rueck2) + gleise3 + signal2 + signal3,
                    strassen(hin2, rueck2), zuege, voll)]


def ausweichen(k, stamm, weiche, laenge, anzahl):
    """Ausweichgleise an einer eingleisigen Strecke, gleichmaessig zwischen Einmuendung und Ziel verteilt.

    Zum Ziel fahren Zuege auf dem Stammgleis, zurueck auf dem Nebengleis; Einbahnsignale halten sie dort an,
    bis der naechste eingleisige Abschnitt frei ist. Liefert die Bauschritte.
    """
    # Zuege halten ein Feld vor dem Signal. Dahinter muss der ganze Zug Platz haben, ohne eine Weiche zu versperren.
    m = laenge + 3
    stellen = {}
    anfang = stamm.index(weiche) + 2
    for i in range(anfang, len(stamm) - m - 3):
        # Zwei gerade Felder vor und hinter den Weichen, sonst entsteht mit einer Kurve ein 90-Grad-Knick.
        teil = stamm[i - 2:i + m + 3]
        d = (teil[1][0] - teil[0][0], teil[1][1] - teil[0][1])
        if d not in RICHTUNGEN or any(plus(teil[0], d, j) != f for j, f in enumerate(teil)):
            continue
        haupt = teil[2:-2]
        if not all(k.eben(*f) and k.art(*f) != STRASSE for f in (haupt[0], haupt[-1], haupt[1], haupt[-2])):
            continue
        for w in ((d[1], d[0]), (-d[1], -d[0])):
            neben = [plus(f, w) for f in haupt]
            if all(k.befahrbar(*f) and k.art(*f) in (FREI, BAEUME) and passt(k, f, d, d) for f in neben) \
                    and passt(k, neben[0], w, d) and passt(k, neben[-1], d, (-w[0], -w[1])):
                stellen.setdefault(i, (haupt, neben, d))
    schritte, letzte, orte = [], -m, []
    for nummer in range(anzahl):
        wunsch = anfang + (len(stamm) - anfang) * nummer / anzahl
        frei = [i for i in stellen if i > letzte + m + 1]
        if not frei:
            raise SystemExit("Kein Platz fuer die Ausweichgleise")
        letzte = min(frei, key=lambda i, wunsch=wunsch: abs(i - wunsch))
        orte.append(letzte)
        haupt, neben, d = stellen[letzte]
        davor, dahinter = plus(haupt[0], d, -1), plus(haupt[-1], d)
        schritte += gleise([davor, haupt[0], *neben, haupt[-1], dahinter])
        schritte += [[5, *haupt[-2], *haupt[-3]], [5, *neben[1], *neben[2]]]
        k.belegt |= set(neben)
    print(f"    {anzahl} Ausweichgleise bei Feld {', '.join(map(str, orte))} von {len(stamm)}, Einmuendung bei {anfang - 2}")
    return schritte
