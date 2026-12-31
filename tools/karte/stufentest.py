#!/usr/bin/env python3
"""Prueft im echten Spiel die Ausbaustufen der verarbeitenden Industrie (Industry::HasLimitedThroughput).

Aufruf: stufentest.py [stufen|voll|leer]; Voreinstellung stufen. Nur Karte Braunschweig.

Lkw bringen Erz nach Salzgitter. gdb liest jeden Monat Stufe, Lager und Lieferungen des Stahlwerks.
stufen: Start auf Stufe 1, nach drei Jahren kuenstlich Stufe 4. Geprueft werden Aufstieg, Rueckbau nach zwei schwachen
        Jahren, Lagergrenze und dass aus jeder verarbeiteten Tonne Erz eine Tonne Stahl wird.
voll, leer: Das Lager ist immer voll oder nie voll. Beide nacheinander oder gleichzeitig laufen lassen; "voll" darf nur
        ein Viertel der Einnahmen je Tonne bringen.
"""

import json
import sys

import erzeuge_karte as karte
import liefertest
import schiffstest

LESEN = '''
import gdb, json
def zahl(w):
    while w.type.strip_typedefs().code == gdb.TYPE_CODE_STRUCT:
        f = w.type.strip_typedefs().fields()
        w = w[([x for x in f if not x.is_base_class and hasattr(x, "bitpos")] or f)[0]]
    return int(w)
def eintrag(pool, nummer):
    return gdb.parse_and_eval(pool)["data"]["_M_impl"]["_M_start"][nummer].dereference()
def werk():
    p = gdb.parse_and_eval("_industry_pool")
    for i in range(int(p["first_unused"])):
        if int(p["data"]["_M_impl"]["_M_start"][i].cast(gdb.lookup_type("unsigned long"))):
            w = eintrag("_industry_pool", i)
            ort = zahl(w["location"]["tile"])
            if (ort % BREITE, ort // BREITE) == ORT:
                return w
def setze(wert, zahl_neu, laenge):
    gdb.selected_inferior().write_memory(int(wert.address), int(zahl_neu).to_bytes(laenge, "little"))
W = werk()
MONATE = [0, None]
AUS = open(ORDNER + "/stufen.jsonl", "w")
class Monat(gdb.Breakpoint):
    def stop(self):
        monat = zahl(gdb.parse_and_eval("TimerGameEconomy::month"))
        if monat == MONATE[1]:  # der Haltepunkt hat zwei Orte
            return False
        n = MONATE[0]
        MONATE[:] = n + 1, monat
        a, p = W["accepted"]["_M_impl"]["_M_start"][0], W["produced"]["_M_impl"]["_M_start"][0]
        verlauf = gdb.parse_and_eval("*(unsigned short **)%d" % int(a["history"].address))
        geliefert = [int(verlauf[2 * i]) for i in range(24)] if int(verlauf) else [0] * 24
        firmen = gdb.parse_and_eval("_company_pool")
        firmen = [eintrag("_company_pool", i) for i in range(int(firmen["first_unused"]))
                  if int(firmen["data"]["_M_impl"]["_M_start"][i].cast(gdb.lookup_type("unsigned long")))]
        json.dump(dict(n=n, monat=monat, stand=int(W["prod_level"]), lager=int(a["waiting"]),
                       geliefert=geliefert, erzeugt=int(p["history"]["_M_elems"][0]["production"]), rest=int(p["waiting"]),
                       einnahmen=sum(zahl(f["old_economy"]["_M_elems"][0]["income"]) for f in firmen)), AUS)
        AUS.write("\\n")
        AUS.flush()
        if VERSUCH == "stufen" and n == 40:
            setze(W["prod_level"], 64, 1)
        if VERSUCH == "voll":
            setze(a["waiting"], 60000, 2)
        if VERSUCH == "leer":
            setze(a["waiting"], 0, 2)
        return False
if VERSUCH == "stufen":
    setze(W["prod_level"], 8, 1)
Monat("IndustryBuildData::EconomyMonthlyLoop")
'''


def stufe(stand):
    return next((s for s in range(1, 5) if stand < 8 << s), 5)


def stufen_pruefen(z):
    """Rechnet die Regel aus den gemeldeten Lieferungen nach und vergleicht mit dem Spiel."""
    fehler, gesehen = [], set()
    for vor, nach in zip(z, z[1:]):
        kapazitaet = 1000 << stufe(vor["stand"]) - 1
        if vor["lager"] > kapazitaet / 2 and vor["n"] > 0:
            fehler.append(f"Monat {vor['n']}: Lager {vor['lager']} bei Stufe {stufe(vor['stand'])}")
        if vor["n"] == 40:
            continue
        soll = vor["stand"]
        if vor["monat"] == 0:  # die Liste beginnt mit dem gerade beendeten Dezember
            jahr, davor = sum(vor["geliefert"][:12]), sum(vor["geliefert"][12:24])
            basis, schwach = 8 << stufe(vor["stand"]) - 1, vor["stand"] & 1
            if jahr >= 0.75 * kapazitaet:
                soll = min(basis * 2, 128)
                gesehen.add("Aufstieg")
            elif jahr < 0.25 * kapazitaet and jahr + davor > 0 and (davor or schwach):
                soll = basis if basis == 8 else basis // 2 if schwach else basis + 1
                gesehen.add("Rueckbau" if schwach else "schwaches Jahr")
            elif jahr >= 0.25 * kapazitaet:
                soll = basis
            print(f"  Januar, Monat {vor['n']}: geliefert {jahr} von {kapazitaet} t, Stufe {stufe(vor['stand'])} -> {stufe(nach['stand'])}"
                  + (" (schwaches Jahr vermerkt)" if nach["stand"] & 1 else ""))
        if nach["stand"] != soll:
            fehler.append(f"Monat {vor['n']}: {vor['stand']} -> {nach['stand']}, erwartet {soll}")
    if fehlt := {"Aufstieg", "schwaches Jahr", "Rueckbau"} - gesehen:
        fehler.append(f"kam nicht vor: {', '.join(sorted(fehlt))}")
    # Erz: geliefert = Lager + Stahl (solange nichts ueberlief)
    geliefert, stahl = sum(e["geliefert"][0] for e in z), sum(e["erzeugt"] for e in z) + z[-1]["rest"]
    print(f"  geliefert {geliefert} t Erz, erzeugt {stahl} t Stahl, auf Lager {z[-1]['lager']} t")
    voll = any(e["lager"] > 0.9 * (500 << stufe(e["stand"]) - 1) for e in z)
    if not voll and geliefert != stahl + z[-1]["lager"]:
        fehler.append("Erz und Stahl passen nicht zusammen")
    return fehler


def main():
    versuch = sys.argv[1] if len(sys.argv) > 1 else "stufen"
    jahre = 9 if versuch == "stufen" else 4
    karte.region_setzen("braunschweig")
    arbeit, ki = schiffstest.ordner_anlegen(f"stufentest_{versuch}", "braunschweig_industrie", "Liefertest")
    (arbeit / "lesen.cfg").write_text("[network]\nparticipate_survey = no\n")
    k = liefertest.karte_lesen(arbeit)
    kette = liefertest.KETTEN_REGION["braunschweig"][0]
    werke = liefertest.werke_finden(k, [kette])
    tabelle = liefertest.kette_planen(k, werke, *kette)
    (ki / "daten.nut").write_text(f"JAHRE <- {jahre};\nAUTOBAHN <- false;\nKETTEN <- [\n{tabelle}\n];\n", encoding="utf-8")
    (ki / "info.nut").write_text(liefertest.INFO)
    (ki / "main.nut").write_text(liefertest.HAUPT + liefertest.BEOBACHTEN)
    ort = tuple(werke[kette[3]][1:3])
    (arbeit / "stufen.py").write_text(f"ORDNER, BREITE, ORT, VERSUCH = {str(arbeit)!r}, {k.breite}, {ort}, {versuch!r}\n{LESEN}", encoding="utf-8")
    schiffstest.spiel_starten(arbeit, 74 * 366 * (jahre + 1), skript=arbeit / "stufen.py")

    z = [json.loads(e) for e in (arbeit / "stufen.jsonl").read_text().splitlines()]
    if len(z) < 12 * jahre - 2:
        raise SystemExit(f"Lauf nicht vollstaendig: {len(z)} Monate")
    if versuch == "stufen":
        fehler = stufen_pruefen(z)
    else:
        # Einnahmen stehen am Quartalsanfang fuer das vergangene Quartal bereit, vor dem ersten gab es keines
        einnahmen = abs(sum(e["einnahmen"] for e in z if e["monat"] % 3 == 0))
        menge = sum(e["geliefert"][0] for e in z)
        je_tonne = {versuch: einnahmen / menge}
        print(f"  {versuch}: {menge} t geliefert, Einnahmen {einnahmen}, je Tonne {je_tonne[versuch]:.2f}")
        (arbeit / "je_tonne.json").write_text(json.dumps(je_tonne))
        andere = karte.CACHE / ("stufentest_leer" if versuch == "voll" else "stufentest_voll") / "je_tonne.json"
        fehler = []
        if andere.exists():
            je_tonne |= json.loads(andere.read_text())
            anteil = je_tonne["voll"] / je_tonne["leer"]
            print(f"  volles Lager zahlt {anteil:.1%}, erwartet 25 %")
            if abs(anteil - 0.25) > 0.02:
                fehler.append("falsche Bezahlung")
    for f in fehler:
        print("  FEHLER", f)
    print("NICHT bestanden" if fehler else "bestanden")
    sys.exit(bool(fehler))


if __name__ == "__main__":
    main()
