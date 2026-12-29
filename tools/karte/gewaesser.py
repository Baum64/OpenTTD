"""Formt Flusstaeler und Seen so ins Gelaende, dass das Spiel dort Wasser setzen kann.

Regeln aus CmdBuildCanal() (src/water_cmd.cpp): Ein Flussfeld muss eben sein oder
genau in eine Richtung abfallen. Die Hoehen gehoeren im Spiel zu den Ecken der
Felder; Feld (z, s) hat die Ecken (z, s) bis (z+1, s+1). Nachbarecken duerfen sich
um hoechstens eine Stufe unterscheiden.

Vorgehen: Die Flusslinien werden zu einem Netz ohne Schleifen, das zum Meer
entwaessert. Die Wasserhoehe steigt flussaufwaerts und nur dort, wo eine Schleuse
passt (DoBuildLock): ein Gefaellefeld, davor und dahinter je zwei ebene Wasserfelder
in gerader Linie. Schiffbare Fluesse werden verbreitert, damit ein Hafen, der selbst
ein Wasserfeld belegt, sie nicht versperrt.
Widersprechen sich zwei Gewaesser an einer Ecke, wird das hoehere abgesenkt.
"""

import heapq
from collections import deque

import numpy as np

RAND = 3             # Felder Abstand zum Kartenrand
MIN_LAENGE = 5       # kuerzere Seitenarme entstehen nur durch die Rasterung
LUECKE = 15          # so weit darf ein Fluss in den Daten vor der Kueste enden
MUENDUNGSLUECKE = 8  # so weit darf eine Muendung vom naechsten Gewaesser entfernt sein
BREITE = 2           # Felder Breite der schiffbaren Fluesse
DURCHSTICH = 80      # so weit darf ein abgetrennter Meeresteil vom offenen Meer entfernt sein
OFFENES_MEER = 5000  # Felder; kleinere Wasserflaechen gelten nur am Kartenrand als offenes Meer
RICHTUNGEN = ((-1, 0), (1, 0), (0, -1), (0, 1))


def im_feld(feld, form, rand=RAND):
    """Liegt das Feld mindestens rand Felder vom Rand eines Gitters mit form = (Zeilen, Spalten)?"""
    return rand <= feld[0] < form[0] - rand and rand <= feld[1] < form[1] - rand


def linie_zu_feldern(zeilen, spalten, form):
    """Rastert eine Linie zu Feldern, die ueber Kanten zusammenhaengen."""
    felder = []
    for i in range(len(zeilen) - 1):
        n = int(max(abs(zeilen[i + 1] - zeilen[i]), abs(spalten[i + 1] - spalten[i])) * 4) + 1
        for z, s in zip(np.linspace(zeilen[i], zeilen[i + 1], n), np.linspace(spalten[i], spalten[i + 1], n)):
            feld = (int(np.floor(z)), int(np.floor(s)))
            if felder and feld == felder[-1]:
                continue
            if felder and feld[0] != felder[-1][0] and feld[1] != felder[-1][1]:
                felder.append((felder[-1][0], feld[1]))
            felder.append(feld)
    return {f for f in felder if im_feld(f, form)}


def nachbarn(feld):
    """Die vier Felder an den Kanten."""
    return [(feld[0] + a, feld[1] + b) for a, b in RICHTUNGEN]


def ecken(feld):
    """Die vier Ecken eines Feldes."""
    z, s = feld
    return ((z, s), (z, s + 1), (z + 1, s), (z + 1, s + 1))


def huelle(werte):
    """Senkt ab, bis Nachbarn hoechstens eine Stufe auseinanderliegen (wie FixSlopes)."""
    w = werte.copy()
    for achse in (w, w.T):
        for i in range(1, len(achse)):
            np.minimum(achse[i], achse[i - 1] + 1, out=achse[i])
        for i in range(len(achse) - 2, -1, -1):
            np.minimum(achse[i], achse[i + 1] + 1, out=achse[i])
    return w


class Netz:
    """Flussnetz; ein Knoten ist ein Flussfeld oder ein ganzer See."""

    def __init__(self, stufen, fluesse, seen):
        self.stufen = stufen
        eck = np.stack([stufen[:-1, :-1], stufen[:-1, 1:], stufen[1:, :-1], stufen[1:, 1:]])
        self.meer = meeresfelder(stufen)
        self.tief = np.maximum(eck.min(axis=0), 1)
        self.see_von = {}
        self.felder = {}
        self._seen_trennen({f for f in seen if im_feld(f, stufen.shape)
                            and not self.meer[f]})
        for f in fluesse:
            if not self.meer[f] and f not in self.see_von:
                self.felder[f] = [f]
        self._zum_meer_verlaengern()
        self._muendungen_schliessen()
        self.eltern, self.abstand = {}, {}
        self._entwaessern()
        self._netz_bilden()

    def _seen_trennen(self, offen):
        while offen:
            teil, rand = [], [offen.pop()]
            while rand:
                f = rand.pop()
                teil.append(f)
                for n in nachbarn(f):
                    if n in offen:
                        offen.remove(n)
                        rand.append(n)
            kennung = ("see", *min(teil))
            self.felder[kennung] = teil
            self.see_von.update(dict.fromkeys(teil, kennung))

    def knoten(self, feld):
        """Knoten, zu dem ein Feld gehoert, sonst None."""
        k = self.see_von.get(feld, feld)
        return k if k in self.felder else None

    def anlieger(self, knoten):
        """Benachbarte Knoten samt den beiden Feldern an der Beruehrungsstelle."""
        for f in self.felder[knoten]:
            for n in nachbarn(f):
                k = self.knoten(n)
                if k is not None and k != knoten:
                    yield k, f, n

    def _hoehe(self, knoten):
        return int(min(self.tief[f] for f in self.felder[knoten]))

    def _gruppen(self):
        """Zusammenhaengende Gewaessernetze."""
        gesehen = set()
        for k in sorted(self.felder, key=str):
            if k in gesehen:
                continue
            gruppe, offen = {k}, [k]
            while offen:
                for n, _, _ in self.anlieger(offen.pop()):
                    if n not in gruppe:
                        gruppe.add(n)
                        offen.append(n)
            gesehen |= gruppe
            yield gruppe

    def _zum_meer_verlaengern(self):
        """Schliesst kurze Luecken zwischen Flussende und Kueste, etwa am Rhein."""
        self.meerweg = huelle(np.where(self.meer, 0, 9999))
        neu = set()
        for gruppe in self._gruppen():
            if sum(k[0] != "see" for k in gruppe) < 2 * LUECKE:
                continue
            f = min((f for k in gruppe for f in self.felder[k]), key=lambda f: (self.meerweg[f], f))
            if 1 < self.meerweg[f] <= LUECKE:
                while self.meerweg[f] > 1:
                    f = min(nachbarn(f), key=lambda n: (self.meerweg[n], n))
                    neu.add(f)
        self.felder.update({f: [f] for f in neu if self.knoten(f) is None})

    def _muendungen_schliessen(self):
        """Verbindet abgetrennte Nebenfluesse an ihrer Muendung mit dem Hauptnetz.

        Nur vom tiefsten Punkt aus: Quellen benachbarter Fluesse wie Donau und
        Neckar liegen ebenfalls dicht beieinander, gehoeren aber nicht zusammen.
        """
        neu = set()
        for gruppe in self._gruppen():
            if any(self.meerweg[f] <= 1 for k in gruppe for f in self.felder[k]) or len(gruppe) < 2 * LUECKE:
                continue
            tief = min(self._hoehe(k) for k in gruppe)
            wege = []
            for z, s in (f for k in gruppe if self._hoehe(k) == tief for f in self.felder[k]):
                for a in range(-MUENDUNGSLUECKE, MUENDUNGSLUECKE + 1):
                    for b in range(abs(a) - MUENDUNGSLUECKE, MUENDUNGSLUECKE - abs(a) + 1):
                        k = self.knoten((z + a, s + b))
                        if k is not None and k not in gruppe and self._hoehe(k) <= tief:
                            wege.append((abs(a) + abs(b), (z, s), (z + a, s + b)))
            if wege:
                _, (z, s), (z2, s2) = min(wege)
                neu |= {(i, s) for i in range(min(z, z2), max(z, z2) + 1)}
                neu |= {(z2, i) for i in range(min(s, s2), max(s, s2) + 1)}
        self.felder.update({f: [f] for f in neu if self.knoten(f) is None})

    def _entwaessern(self):
        """Breitensuche vom Meer aus legt fest, wohin jedes Gewaesser fliesst."""
        self.muendung = {}
        for k, felder in self.felder.items():
            for f in felder:
                meer = [n for n in nachbarn(f) if self.meer[n]]
                if meer:
                    self.muendung[k] = (f, meer[0])
                    break
        self._ausbreiten(sorted(self.muendung, key=str))
        # Ohne Weg zum Meer fliesst ein Netz zu seinem tiefsten Punkt, bevorzugt am Kartenrand.
        grenze = len(self.stufen) - RAND - 1
        self.ohne_meer = 0
        for gruppe in list(self._gruppen()):
            if next(iter(gruppe)) in self.abstand:
                continue
            am_rand = {k for k in gruppe if any(w in (RAND, grenze) for f in self.felder[k] for w in f)}
            ende = min(gruppe, key=lambda k: (self._hoehe(k), k not in am_rand,
                                              min(self.meerweg[f] for f in self.felder[k]), str(k)))
            self.ohne_meer += ende not in am_rand
            self._ausbreiten([ende])

    def _ausbreiten(self, start):
        reihe = deque(start)
        for k in start:
            self.abstand[k], self.eltern[k] = 0, None
        while reihe:
            k = reihe.popleft()
            for n, hier, dort in self.anlieger(k):
                if n not in self.abstand:
                    self.abstand[n] = self.abstand[k] + 1
                    self.eltern[n] = (k, dort, hier)  # Knoten, eigenes Feld, Feld flussabwaerts
                    reihe.append(n)

    def _netz_bilden(self):
        """Behaelt Wege von den Quellen abwaerts; laesst parallele Felder weg."""
        netz = {}
        reihenfolge = sorted(self.felder, key=lambda k: (-self.abstand[k], str(k)))
        for start in reihenfolge:
            weg, k, anschluss = [], start, None
            while k is not None and k not in netz:
                treffer = [(self.abstand[n], str(n), n, f, g) for n, f, g in self.anlieger(k) if n in netz]
                weg.append(k)
                if treffer:
                    _, _, n, f, g = min(treffer)
                    anschluss = (n, f, g)
                    break
                k = self.eltern[k][0] if self.eltern[k] else None
            if len(weg) < MIN_LAENGE and not any(k[0] == "see" for k in weg):
                continue
            for i, k in enumerate(weg):
                netz[k] = self.eltern[k] if i + 1 < len(weg) or not anschluss else anschluss
        self.eltern = netz
        self.kinder = {k: [] for k in netz}
        for k, e in netz.items():
            if e:
                self.kinder[e[0]].append(k)
        self.ordnung = [k for k, e in netz.items() if not e]
        for k in self.ordnung:
            self.ordnung.extend(self.kinder[k])
        assert len(self.ordnung) == len(netz)

    def _gerade_zufahrt(self, k, ab):
        """Prueft, ob um das Feld k eine Schleuse mit gerader Zufahrt passt.

        ab ist das Feld flussabwaerts. Liefert die Knoten, die eben bleiben muessen.
        """
        dz, ds = k[0] - ab[0], k[1] - ab[1]
        kinder = self.kinder[k]
        if len(kinder) != 1 or self.eltern[kinder[0]][1] != (k[0] + dz, k[1] + ds):
            return None
        unten, zufahrt_unten = ab, (ab[0] - dz, ab[1] - ds)
        oben, zufahrt_oben = (k[0] + dz, k[1] + ds), (k[0] + 2 * dz, k[1] + 2 * ds)
        eben = []
        for feld, aussen in ((unten, zufahrt_unten), (oben, zufahrt_oben)):
            knoten, weiter = self.knoten(feld), self.knoten(aussen)
            if knoten is None or knoten[0] == "see":
                # Im See oder Meer genuegt es, dass beide Felder Wasser sind.
                if not all(self.meer[f] or self.knoten(f) == knoten for f in (feld, aussen)):
                    return None
                continue
            verbunden = (weiter is not None and knoten in self.kinder and weiter in self.kinder
                         and ((self.eltern[knoten] or (None,))[0] == weiter or (self.eltern[weiter] or (None,))[0] == knoten))
            if len(self.kinder[knoten]) != 1 or not (verbunden or self.meer[aussen]):
                return None
            eben += [knoten] + ([weiter] if weiter is not None else [])
        return eben

    def hoehen_festlegen(self):
        """Bestimmt die Hoehe jeder Gewaesserecke; liefert {ecke: stufe}."""
        ziel = {k: self._hoehe(k) for k in self.ordnung}
        for self.runden in range(1, 400):
            for k in reversed(self.ordnung):  # flussabwaerts nie hoeher als flussaufwaerts
                e = self.eltern[k]
                if e:
                    ziel[e[0]] = min(ziel[e[0]], ziel[k])
            fest, besitzer, senken = {}, {}, {}

            def setzen(k, werte):
                for ecke, wert in werte.items():
                    alt = fest.get(ecke)
                    if alt is None:
                        fest[ecke], besitzer[ecke] = wert, k
                    elif alt != wert:
                        hoeher, tiefer = (k, alt) if wert > alt else (besitzer[ecke], wert)
                        senken[hoeher] = min(senken.get(hoeher, 99), tiefer)

            oben, geneigt = {}, set()
            for k in self.ordnung:
                e = self.eltern[k]
                if e:
                    unten, eigenes, ab = oben[e[0]], e[1], e[2]
                elif k in self.muendung:
                    unten, (eigenes, ab) = 0, self.muendung[k]
                else:
                    unten, eigenes, ab = ziel[k], None, None
                oben[k] = unten
                werte = {ecke: unten for f in self.felder[k] for ecke in ecken(f)}
                zufahrt = self._gerade_zufahrt(k, ab) if k[0] != "see" and ziel[k] > unten and eigenes else None
                if zufahrt is not None and not geneigt.intersection(zufahrt):
                    untere = set(ecken(ab))
                    schraeg = {ecke: unten if ecke in untere else unten + 1 for ecke in ecken(k)}
                    if all(fest.get(ecke, wert) == wert for ecke, wert in schraeg.items()):
                        werte, oben[k] = schraeg, unten + 1
                        geneigt.add(k)
                setzen(k, werte)
            if not senken:
                gitter = np.full(self.stufen.shape, 99)
                for ecke, wert in fest.items():
                    gitter[ecke] = wert
                grenze = huelle(gitter)
                for ecke, wert in fest.items():
                    if grenze[ecke] < wert:
                        k = besitzer[ecke]
                        senken[k] = min(senken.get(k, 99), int(grenze[ecke]))
            if not senken:
                self.oben, self.geneigt = oben, geneigt
                return fest
            for k, wert in senken.items():
                ziel[k] = min(ziel[k], wert)
        raise SystemExit("Gewaesserhoehen lassen sich nicht widerspruchsfrei festlegen")


def meeresfelder(stufen):
    """Felder, die das Spiel selbst als Meer flutet: alle vier Ecken auf Stufe 0."""
    eck = np.stack([stufen[:-1, :-1], stufen[:-1, 1:], stufen[1:, :-1], stufen[1:, 1:]])
    return eck.max(axis=0) == 0


def _naechstes_meer(meer, schiffbar):
    """Meeresfelder, an denen schiffbare Fluesse ankommen, auch wenn ihre Linie kurz davor endet."""
    weg = huelle(np.where(meer, 0, 9999))
    ziele, offen = set(), {f for f in schiffbar if im_feld(f, meer.shape, 0)}
    while offen:
        gruppe = [offen.pop()]
        for f in gruppe:
            for n in nachbarn(f):
                if n in offen:
                    offen.remove(n)
                    gruppe.append(n)
        f = min(gruppe, key=lambda f: (weg[f], f))
        if weg[f] <= LUECKE:
            while weg[f]:
                f = min(nachbarn(f), key=lambda n: (weg[n], n))
            ziele.add(f)
    return ziele


def muendungen_oeffnen(stufen, schiffbar):
    """Verbindet Flussmuendungen auf Meereshoehe mit dem offenen Meer.

    Im Hoehenmodell haengen Trichtermuendungen wie an Elbe und Weser stellenweise nur
    ueber eine Feldecke mit der Nordsee zusammen. Dort kommt kein Schiff durch.
    """
    meer = meeresfelder(stufen)
    innen = meer.shape  # ein Feld weniger als Ecken
    anschluss = _naechstes_meer(meer, schiffbar)
    offen, teile = np.zeros_like(meer), []
    gesehen = np.zeros_like(meer)
    for start in map(tuple, np.argwhere(meer).tolist()):  # Python-Zahlen sind hier schneller
        if gesehen[start]:
            continue
        teil, reihe, am_rand = [start], [start], False
        gesehen[start] = True
        while reihe:
            for n in nachbarn(reihe.pop()):
                if not im_feld(n, innen):
                    am_rand = True
                elif meer[n] and not gesehen[n]:
                    gesehen[n] = True
                    teil.append(n)
                    reihe.append(n)
        if am_rand or len(teil) >= OFFENES_MEER:
            offen[tuple(np.transpose(teil))] = True
        else:
            start = [f for f in teil if f in anschluss] \
                or [f for f in teil if f in schiffbar or any(n in schiffbar for n in nachbarn(f))]
            if start:
                teile.append((teil, start[:1]))

    neu, durchstiche, zugeschuettet = stufen.copy(), 0, 0
    graben = set()
    for teil, start in sorted(teile, key=lambda t: len(t[0]), reverse=True):
        # Kuerzester Weg zum offenen Meer, bevorzugt im Flusslauf und im Wasser.
        kosten, vor = dict.fromkeys(start, 0), {}
        reihe = [(0, f) for f in start]
        ziel = None
        while reihe:
            k, f = heapq.heappop(reihe)
            if offen[f]:
                ziel = f
                break
            if k > kosten[f] or k > DURCHSTICH:
                continue
            for n in nachbarn(f):
                if not im_feld(n, innen):
                    continue
                kn = k + (0.01 if meer[n] else 1 if n in schiffbar else 3)
                if kn < kosten.get(n, 9999):
                    kosten[n], vor[n] = kn, f
                    heapq.heappush(reihe, (kn, n))
        if ziel is None:
            # Kein Meer in der Naehe: sonst hielte das Flussnetz die Senke fuer seine Muendung.
            for f in teil:
                for ecke in ecken(f):
                    neu[ecke] = max(neu[ecke], 1)
            zugeschuettet += 1
            continue
        durchstiche += 1
        offen[tuple(np.transpose(teil))] = True
        while ziel in vor:
            graben.add(ziel)
            offen[ziel] = True
            ziel = vor[ziel]
        graben.add(ziel)
    graben |= {f for f in schiffbar if im_feld(f, innen) and offen[f]}
    for z, s in graben:
        neu[z:z + BREITE + 1, s:s + BREITE + 1] = 0
    return huelle(neu), f"{durchstiche} Muendungen zum Meer geoeffnet, {zugeschuettet} Senken geschlossen"


def verbreitern(netz, fest, schiffbar):
    """Ergaenzt neben schiffbaren Fluessen Wasserfelder gleicher Hoehe, wo es passt."""
    neu = set()
    for k in netz.ordnung:
        if k not in schiffbar or k in netz.geneigt:
            continue
        wert = netz.oben[k]
        for a in range(BREITE):
            for b in range(BREITE):
                feld = (k[0] + a, k[1] + b)
                if feld in neu or feld in netz.eltern or feld in netz.see_von or netz.meer[feld]:
                    continue
                nah = ((abs(i) + abs(j), fest.get((z + i, s + j))) for z, s in ecken(feld)
                       for i in range(-3, 4) for j in range(abs(i) - 3, 4 - abs(i)))
                if all(andere is None or abs(andere - wert) <= weite for weite, andere in nah):
                    fest.update(dict.fromkeys(ecken(feld), wert))
                    neu.add(feld)
    return neu


def einpassen(stufen, fluesse, seen, schiffbar=frozenset()):
    """Liefert (neue Stufen, Maske der Wasserfelder oberhalb des Meeres, Bericht, Netz)."""
    vorher = stufen
    stufen, oeffnungen = muendungen_oeffnen(stufen, schiffbar)
    netz = Netz(stufen, fluesse, seen)
    fest = netz.hoehen_festlegen()
    breiter = verbreitern(netz, fest, schiffbar)

    gitter = np.full(stufen.shape, -99)
    for ecke, wert in fest.items():
        gitter[ecke] = wert
    neu = np.maximum(stufen, -huelle(-gitter))  # Ufer anheben, wo das Gelaende zu tief liegt
    for ecke, wert in fest.items():
        neu[ecke] = wert
    neu = huelle(neu)
    assert all(neu[ecke] == wert for ecke, wert in fest.items())

    wasser = np.zeros(stufen.shape, dtype=bool)
    schraege = 0
    for felder in [netz.felder[k] for k in netz.ordnung] + [breiter]:
        for z, s in felder:
            a, b, c, d = neu[z, s], neu[z, s + 1], neu[z + 1, s], neu[z + 1, s + 1]
            eben = a == b == c == d
            geneigt = (a == b and c == d and abs(a - c) == 1) or (a == c and b == d and abs(a - b) == 1)
            assert eben or geneigt, (z, s)
            schraege += not eben
            wasser[z, s] = max(a, b, c, d) > 0  # Stufe 0 flutet das Spiel selbst als Meer
    seefelder = sum(len(netz.felder[k]) for k in netz.ordnung if k[0] == "see")
    bericht = (f"Gewaesser: {int(wasser.sum())} Felder, davon {seefelder} in {sum(k[0] == 'see' for k in netz.ordnung)} Seen "
               f"und {schraege} mit Gefaelle (alle schleusentauglich); {len(breiter)} zur Verbreiterung; {netz.ohne_meer} Gewaesser ohne Abfluss; "
               f"{netz.runden} Rechendurchgaenge; groesste Gelaendeaenderung {int(np.abs(neu - vorher).max())} Stufen; {oeffnungen}")
    return neu, wasser, bericht, netz


def rechtecke(wasser):
    """Fasst Wasserfelder zu Streifen [z1, s1, z2, s2] zusammen."""
    offen, streifen = wasser.copy(), []
    for z, s in np.argwhere(wasser):
        if not offen[z, s]:
            continue
        ende_s, ende_z = s, z
        while offen[z, ende_s + 1]:
            ende_s += 1
        while offen[ende_z + 1, s]:
            ende_z += 1
        if ende_s - s >= ende_z - z:
            ende_z = z
        else:
            ende_s = s
        offen[z:ende_z + 1, s:ende_s + 1] = False
        streifen.append([int(z), int(s), int(ende_z), int(ende_s)])
    return streifen
