"""gdb-Skript fuer industrie_bauen.sh: setzt Industrien im unveraenderten Spiel.

Ruft im Szenario-Editor denselben Befehl auf wie das Industriefenster (CmdBuildIndustry).
Passt der echte Standort nicht (Gelaende, Haeuser, Wasser), wird das naechste freie Feld genommen.

Im ARBEITSORDNER liegen karte.scn und industrie.json; am Ende ist karte.scn das neue Szenario.
"""

import json
import os
import sys

import gdb

ORDNER = os.environ["ARBEITSORDNER"]


def ganzzahl(wert):
    """Entpackt typisierte Ganzzahlen wie TileIndex."""
    while wert.type.strip_typedefs().code == gdb.TYPE_CODE_STRUCT:
        felder = wert.type.strip_typedefs().fields()
        eigene = [f for f in felder if not f.is_base_class and hasattr(f, "bitpos")]
        wert = wert[(eigene or felder)[0]]
    return int(wert)


def industrien():
    """Liefert Zeiger auf alle Industrien, nach ihrer Nummer."""
    p = gdb.parse_and_eval("_industry_pool")
    start = p["data"]["_M_impl"]["_M_start"]
    zeiger = {i: start[i] for i in range(int(p["first_unused"]))}
    return {i: z for i, z in zeiger.items() if int(z.cast(gdb.lookup_type("unsigned long")))}


def suchreihenfolge(x, y, umkreis):
    """Felder rund um den Standort, das naechste zuerst."""
    weite = range(-umkreis, umkreis + 1)
    felder = sorted((a * a + b * b, a, b) for a in weite for b in weite if a * a + b * b <= umkreis ** 2)
    return ((x + a, y + b) for _, a, b in felder)


def foerderung_aendern(werk, speicher, faktor):
    """Halbe Foerderung fuer kleine Quellen, mehr fuer Importhaefen. Werke ohne eigene Foerderung haben die Rate 0."""
    stufe = werk["prod_level"]
    speicher.write_memory(int(stufe.address), bytes([int(int(stufe) * faktor)]))
    waren = werk["produced"]["_M_impl"]
    for n in range(int(waren["_M_finish"] - waren["_M_start"])):
        rate = waren["_M_start"][n]["rate"]
        speicher.write_memory(int(rate.address), bytes([min(255, int(int(rate) * faktor + 0.5))]))


def setzen(standorte, breite, hoehe):
    """Baut jeden Standort und schuetzt ihn vor Schliessung, Oelfelder auch vor dem Schrumpfen."""
    gdb.execute("set var $platz = (char *)malloc(64)")
    gdb.execute("call (void *)memset($platz, 0, 64)")
    platz = int(gdb.parse_and_eval("(unsigned long)$platz"))
    speicher = gdb.selected_inferior()
    speicher.write_memory(platz, (1 << int(gdb.parse_and_eval("(int)DoCommandFlag::Execute"))).to_bytes(8, "little"))
    dauerhaft, stabil = (1 << int(gdb.parse_and_eval(f"(int)IndustryControlFlag::{name}"))
                         for name in ("NoClosure", "NoProductionDecrease"))
    # Echte Werke liegen oft beieinander; nur fuer diesen Schritt mehrere je Stadt erlauben.
    einstellung = "_settings_game.economy.multiple_industry_per_town"
    vorher = int(gdb.parse_and_eval(einstellung))
    gdb.execute(f"set var {einstellung} = 1")
    ergebnis = []
    for nummer, s in enumerate(standorte):
        bekannt = set(industrien())
        gefunden = None
        # Bohrinseln duerfen im Editor nur mit dieser Freigabe weiter als 32 Felder vom Kartenrand stehen.
        gdb.execute(f"set var _ignore_industry_restrictions = {int(s['art'] == 'bohrinsel')}")
        # Das Startfeld ist die obere Ecke; Industrien sind rund vier Felder gross.
        for x, y in s.get("felder") or suchreihenfolge(s["x"] - 2, s["y"] - 2, s["umkreis"]):
            if not (4 <= x < breite - 8 and 4 <= y < hoehe - 8):
                continue
            speicher.write_memory(platz + 16, (y * breite + x).to_bytes(4, "little"))
            gdb.parse_and_eval(f"CmdBuildIndustry(*(DoCommandFlags *)$platz, *(TileIndex *)($platz + 16), "
                               f"{s['typ']}, 0, false, {1000003 * (nummer + 1) % 2**31})")
            neu = set(industrien()) - bekannt
            if neu:
                gefunden = neu.pop()
                break
        if gefunden is not None:
            adresse = int(industrien()[gefunden].dereference()["ctlflags"].address)
            speicher.write_memory(adresse, (dauerhaft if s["schrumpft"] else dauerhaft | stabil).to_bytes(1, "little"))
            faktor = s.get("faktor", 1)
            if faktor != 1:
                foerderung_aendern(industrien()[gefunden].dereference(), speicher, faktor)
            ergebnis.append({**s, "nummer": gefunden, "gebaut": [x + 2, y + 2]})
        else:
            ergebnis.append({**s, "nummer": None, "gebaut": None})
    gdb.execute(f"set var {einstellung} = {vorher}")
    return ergebnis


try:
    for vorbereitung in ("set pagination off", "set confirm off", "set debuginfod enabled off",
                         "break StateGameLoop if (int)_game_mode == 2", "run", "disable 1"):
        gdb.execute(vorbereitung)
    with open(ORDNER + "/industrie.json", encoding="utf-8") as datei:
        liste = json.load(datei)
    ergebnis = setzen(liste, *(ganzzahl(gdb.parse_and_eval(f"Map::size_{a}")) for a in "xy"))
    gdb.execute("set var _switch_mode = SwitchMode::SaveGame")
    gdb.execute("continue")
    with open(ORDNER + "/industrie_ergebnis.json", "w", encoding="utf-8") as ausgabe:
        json.dump(ergebnis, ausgabe, ensure_ascii=False)
except (gdb.error, gdb.MemoryError) as fehler:
    print("FEHLER:", fehler)
    sys.exit(1)
