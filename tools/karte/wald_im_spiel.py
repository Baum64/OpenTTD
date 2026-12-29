"""gdb-Skript fuer wald_bauen.py, laeuft im unveraenderten Spiel im Szenario-Editor.

SCHRITT=pflanzen  schreibt die Baeume in den Kartenspeicher, genau so wie MakeTree() (src/tree_map.h), und setzt die
                  Schilder mit CmdPlaceSign. Ein Befehl je Feld wie bei der Industrie wuerde bei ueber einer Million
                  Feldern zu lange dauern. Geaendert werden nur Wiesen, raues Gelaende und schon vorhandene Baeume.
                  Danach bekommt unbebautes Land in Schutzgebieten die Klimazone NatureReserve (src/tile_type.h):
                  Dort verbietet das Spiel das Bauen.
SCHRITT=pruefen   liest nur, was im Szenario steht.
"""

import hashlib
import json
import os
import sys

import gdb

ORDNER = os.environ["ARBEITSORDNER"]
SCHRITT = os.environ["SCHRITT"]
RAU, BAUM = 1, 2  # wie in wald_bauen.py
# Felder Abstand, die um Bestehendes ohne Bauverbot bleiben: Staedte sollen wachsen, Werke und Strassen Anschluss finden.
ABSTAND = {"House": 8, "Industry": 6, "Station": 4, "Railway": 2, "Road": 1, "TunnelBridge": 2, "Object": 1}


def zahl(ausdruck):
    return int(gdb.parse_and_eval(ausdruck))


def ganzzahl(wert):
    """Entpackt typisierte Ganzzahlen wie TileIndex."""
    while wert.type.strip_typedefs().code == gdb.TYPE_CODE_STRUCT:
        felder = wert.type.strip_typedefs().fields()
        eigene = [f for f in felder if not f.is_base_class and hasattr(f, "bitpos")]
        wert = wert[(eigene or felder)[0]]
    return int(wert)


def pool(name):
    """Liefert alle belegten Eintraege eines Objektpools."""
    p = gdb.parse_and_eval(name)
    start = p["data"]["_M_impl"]["_M_start"]
    zeiger = [start[i] for i in range(int(p["first_unused"]))]
    return [z.dereference() for z in zeiger if int(z.cast(gdb.lookup_type("unsigned long")))]


def bestand(daten, lage, breite):
    """Alles, was sich nicht aendern darf. Baeume breiten sich in den wenigen Ticks beim Speichern schon aus,
    auf Wiesen und auf Ufer. Sie gelten deshalb als das, was darunter liegt."""
    wiese, wasser, baeume = (zahl(f"(int)TileType::{n}") for n in ("Clear", "Water", "Trees"))
    ufer = zahl("(int)TreeGround::Shore")
    # Bits 0 und 1 sind die Klimazone, also das Bauverbot; das setzt erst dieses Skript.
    arten = bytes(t & 0xFC if t >> 4 != baeume else t & 0x0C | (wasser if m2 >> 6 == ufer else wiese) << 4
                  for t, m2 in zip(daten[lage["type"]::breite], daten[lage["m2"]::breite]))
    summe = hashlib.sha256(arten + daten[lage["height"]::breite])
    return {"staedte": [[ganzzahl(t["xy"]), int(t["cache"]["population"])] for t in pool("_town_pool")],
            "industrien": [[ganzzahl(i["location"]["tile"]), ganzzahl(i["type"])] for i in pool("_industry_pool")],
            "schilder": len(pool("_sign_pool")), "gelaende": summe.hexdigest()}


def pflanzen(daten, lage, breite):
    """Aendert daten nach dem Plan und liefert, wie viele Felder Baeume tragen und wie viele rau wurden."""
    n = len(daten) // breite
    with open(ORDNER + "/plan.bin", "rb") as datei:
        was, arten, m5_neu = (datei.read(n) for _ in range(3))
    if len(m5_neu) != n:
        raise gdb.error("Plan und Karte sind verschieden gross")
    wiese, baum = zahl("(int)TileType::Clear"), zahl("(int)TileType::Trees")
    gras, rau = zahl("(int)ClearGround::Grass"), zahl("(int)ClearGround::Rough")
    unter_gras, unter_rau = zahl("(int)TreeGround::Grass"), zahl("(int)TreeGround::Rough")
    niemand = 0x10  # OWNER_NONE (src/company_type.h)
    kein_wasser = zahl("(int)WaterClass::Invalid") << 5
    typ, m1, m2, m3, m4, m5 = (lage[k] for k in ("type", "m1", "m2", "m3", "m4", "m5"))
    gepflanzt = raue = 0
    for i in range(n):
        o = i * breite
        art = daten[o + typ] >> 4
        if art == wiese:
            boden = daten[o + m5] >> 2 & 7
            # Felsen und Aecker bleiben, ebenso Felder unter Bruecken (Bits 2 und 3 des Typs).
            if not was[i] or boden not in (gras, rau) or daten[o + typ] & 0x0C:
                continue
            boden_rau = boden == rau
        elif art == baum:
            boden = daten[o + m2] >> 6 | (daten[o + m2 + 1] & 1) << 2
            if boden not in (unter_gras, unter_rau):  # Ufer
                gepflanzt += 1
                continue
            boden_rau = boden == unter_rau
            if not was[i]:
                gepflanzt += 1
                continue
        else:
            continue
        if was[i] == BAUM:
            daten[o + typ] = baum << 4 | daten[o + typ] & 0x0F
            daten[o + m1] = niemand | kein_wasser
            daten[o + m2] = (unter_rau if boden_rau else unter_gras) << 6 | 3 << 4
            daten[o + m2 + 1] = 0
            daten[o + m3], daten[o + m4], daten[o + m5] = arten[i], 0, m5_neu[i]
            gepflanzt += 1
        else:  # RAU
            daten[o + typ] = wiese << 4 | daten[o + typ] & 0x0F
            daten[o + m1] = niemand
            daten[o + m2] = daten[o + m2 + 1] = daten[o + m3] = daten[o + m4] = 0
            daten[o + m5] = rau << 2 | 3
            raue += 1
    return gepflanzt, raue


def schuetzen(daten, lage, breite, seite):
    """Verbietet das Bauen auf unbebautem Land in Schutzgebieten; liefert die Zahl der Felder."""
    n = len(daten) // breite
    with open(ORDNER + "/plan.bin", "rb") as datei:
        datei.seek(3 * n)
        gebiet = bytearray(datei.read(n))
    typ, m2 = lage["type"], lage["m2"]
    abstand = {zahl(f"(int)TileType::{name}"): weite for name, weite in ABSTAND.items()}
    for i, t in enumerate(daten[typ::breite]):
        weite = abstand.get(t >> 4)
        if weite is None:
            continue
        x, y = i % seite, i // seite
        links, rechts = max(x - weite, 0), min(x + weite + 1, seite)
        for zeile in range(max(y - weite, 0), min(y + weite + 1, seite)):
            gebiet[zeile * seite + links:zeile * seite + rechts] = bytes(rechts - links)
    wiese, baum, nichts = (zahl(f"(int)TileType::{name}") for name in ("Clear", "Trees", "Void"))
    ufer, zone = zahl("(int)TreeGround::Shore"), zahl("(int)TropicZone::NatureReserve")
    anzahl = 0
    for i in range(n):
        o = i * breite
        art = daten[o + typ] >> 4
        if art == nichts:
            continue
        # Ufer bleiben frei, damit Haefen moeglich sind.
        frei = art == wiese or art == baum and daten[o + m2] >> 6 != ufer
        schutz = gebiet[i] and frei
        daten[o + typ] = daten[o + typ] & 0xFC | (zone if schutz else 0)
        anzahl += bool(schutz)
    return anzahl


def schilder_setzen(seite):
    """Setzt die Schilder, die es noch nicht gibt."""
    vorhanden = {s["name"]["_M_dataplus"]["_M_p"].string("utf-8", length=int(s["name"]["_M_string_length"]))
                 for s in pool("_sign_pool")}
    speicher = gdb.selected_inferior()
    gdb.execute("set var $platz = (char *)malloc(512)")
    gdb.execute("call (void *)memset($platz, 0, 512)")
    platz = zahl("(unsigned long)$platz")
    speicher.write_memory(platz, (1 << zahl("(int)DoCommandFlag::Execute")).to_bytes(8, "little"))
    neu = 0
    with open(ORDNER + "/schilder.json", encoding="utf-8") as datei:
        for text, x, y in json.load(datei):
            if text in vorhanden:
                continue
            roh = text.encode()
            speicher.write_memory(platz + 16, (y * seite + x).to_bytes(4, "little"))
            speicher.write_memory(platz + 128, roh + b"\0")
            # std::string: Zeiger, Laenge, Kapazitaet
            speicher.write_memory(platz + 32, b"".join(w.to_bytes(8, "little") for w in (platz + 128, len(roh), len(roh))))
            gdb.parse_and_eval("CmdPlaceSign(*(DoCommandFlags *)$platz, *(TileIndex *)($platz + 16), "
                               "*(std::string *)($platz + 32))")
            neu += 1
    return neu


try:
    for vorbereitung in ("set pagination off", "set confirm off", "set debuginfod enabled off",
                         "break StateGameLoop if (int)_game_mode == 2", "run", "disable 1"):
        gdb.execute(vorbereitung)
    feld = gdb.lookup_type("Tile::TileBase")
    lage = {f.name: f.bitpos // 8 for f in feld.fields()}
    start = zahl("(unsigned long)&Tile::base_tiles[0]")
    daten = bytearray(gdb.selected_inferior().read_memory(start, ganzzahl(gdb.parse_and_eval("Map::size")) * feld.sizeof))
    ergebnis = bestand(daten, lage, feld.sizeof)
    if SCHRITT == "pflanzen":
        ergebnis["gepflanzt"], ergebnis["rau"] = pflanzen(daten, lage, feld.sizeof)
        ergebnis["geschuetzt"] = schuetzen(daten, lage, feld.sizeof, ganzzahl(gdb.parse_and_eval("Map::size_x")))
        gdb.selected_inferior().write_memory(start, bytes(daten))
        ergebnis["neue_schilder"] = schilder_setzen(ganzzahl(gdb.parse_and_eval("Map::size_x")))
        gdb.execute("set var _switch_mode = SwitchMode::SaveGame")
        gdb.execute("continue")
    else:
        baeume = zahl("(int)TileType::Trees")
        ergebnis["baumfelder"] = sum(t >> 4 == baeume for t in daten[lage["type"]::feld.sizeof])
        with open(ORDNER + "/typen.bin", "wb") as ausgabe:
            ausgabe.write(daten[lage["type"]::feld.sizeof])
        gdb.execute("kill")
    with open(f"{ORDNER}/{SCHRITT}.json", "w", encoding="utf-8") as ausgabe:
        json.dump(ergebnis, ausgabe)
except (gdb.error, gdb.MemoryError) as fehler:
    print("FEHLER:", fehler)
    sys.exit(1)
