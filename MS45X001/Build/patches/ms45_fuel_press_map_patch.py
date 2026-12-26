#!/usr/bin/env python3
"""MS45.1 457LO02S - Kraftstoff-Druckkorrektur mit GEMESSENEM Saugrohrdruck (fuer Aufladung). Author: Daniel_F.

Serie: Die Druckkorrektur ip_fac_ti_prs rechnet mit dem Modelldruck map_mes und beginnt bei 3500 hPa
Differenzdruck. Bei Ladedruck und NICHT ladedruckgefuehrtem Benzindruckregler wird zu wenig eingespritzt.

Patch:
  1. c_prs_map_conf (CAL 0x15760): 0 aus (Auslieferung) | 1 Korrektur rechnet mit max(Modelldruck, MAP-Messwert)
     (nur bei gueltigem Sensorsignal, sonst Modelldruck)
  2. ip_fac_ti_prs: Achse bis 1500 hPa verlaengert (Wurzelgesetz, gerechnet). Ab 3500 hPa wie Serie (< 0,05 %).

Bei ladedruckgefuehrtem Benzindruckregler NICHT einschalten.
Voraussetzung: ms45_load_source_patch.py (MAP-Sensor). lc_var_bn2000 muss 0 sein.
RAM: nur lesend (0x3FF708, 0x3FF70C).
Aufruf: python3 ms45_fuel_press_map_patch.py MPC.bin CAL_oder_Flash.bin MPC_neu.bin CAL_oder_Flash_neu.bin
Pruefsummen/Signatur korrigiert der Flasher. NUR IM EMULATOR GEPRUEFT.
"""
import os, struct, sys

CODE_AT = 0x6FF00          # 0x6FE80 ist ab Boost v2 (bis 0x6FED3) belegt
CODE = bytes.fromhex("a06db3623d60ffe5898b57602c0c00014c820020898ddf1c2c0c00004d820020"
                     "a18ddf187c0c18404c8100207d8363784e800020")
HOOK, OLD, NEW = 0x425B0, 0xA06DB362, 0x48000001 | (CODE_AT - 0x425B0)   # bl CODE_AT
NEED = [(0x2C71C, 0x48042E55)]                                             # Lastquellen-Patch vorhanden
CONF_AT, AXIS_AT, FAC_AT = 0x15760, 0x8BE8, 0x6AE6                          # Offsets im CAL-Teil

OLD_AXIS = bytes.fromhex("000c0527054d0572059805be05e40609062f0655067a068d06a0")
OLD_FAC = bytes.fromhex("080007e307c807ad0794077b0764074e073807230718070e")
AXIS = struct.pack(">13H", 12, 565, 678, 791, 905, 1018, 1112, 1206, 1319, 1357, 1432, 1545, 1696)
FAC = struct.pack(">12H", 3129, 2857, 2645, 2472, 2331, 2230, 2142, 2048, 2019, 1965, 1892, 1806)

# zweiter Seriendatensatz (7562344/346, 7577218/220): Kennlinie 5000..6000 hPa, gleiche Regel (Wurzelgesetz darunter)
SETS = ((OLD_AXIS, OLD_FAC, AXIS, FAC),
        (bytes.fromhex("000c075c078207a807cd07f30819083f0864088a08b008c208d5"), bytes.fromhex("080007ec07d807c507b307a1078f077e076e075d0755074e"),
         bytes.fromhex("000c031703ae044504dc0572060906a0075c07a80819086408d5"), bytes.fromhex("0c580b500a8109d9094d08d6086f080007d807a1077e074e")))

def main():
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    mpc_in, cal_in, mpc_out, cal_out = sys.argv[1:]
    for p in (mpc_out, cal_out):
        if os.path.exists(p):
            sys.exit("Zieldatei existiert schon: " + p)
    if os.path.abspath(mpc_out) == os.path.abspath(cal_out):
        sys.exit("Die beiden Zieldateien muessen verschieden heissen.")
    mpc = bytearray(open(mpc_in, "rb").read())
    cal = bytearray(open(cal_in, "rb").read())
    if len(mpc) != 0x70000:
        sys.exit("MPC-Datei hat nicht 448 kB.")
    base = {0x1D000: 0, 0x100000: 0x40000}.get(len(cal))
    if base is None:
        sys.exit("Zweite Datei ist weder CAL-Teil noch 1-MB-Flash.")
    w = lambda a: struct.unpack(">I", mpc[a:a + 4])[0]
    for a, v in NEED:
        if w(a) != v:
            sys.exit("Voraussetzung fehlt: erst den Lastquellen-Patch anwenden.")
    if w(HOOK) != OLD:
        sys.exit("Originalbytes bei 0x%05X passen nicht (schon gepatcht?)." % HOOK)
    if mpc[CODE_AT:CODE_AT + len(CODE)] != b"\xff" * len(CODE):
        sys.exit("Code-Zielbereich ist nicht leer.")
    if cal[base + 0x4A25] != 0:
        sys.exit("lc_var_bn2000 ist nicht 0: RAM 0x3FF700 ist dann belegt, Patch nicht anwendbar.")
    old_axis, old_fac, axis, fac = next((x for x in SETS if cal[base + AXIS_AT:base + AXIS_AT + len(x[0])] == x[0]), SETS[0])
    for at, old, what in ((CONF_AT, b"\xff", "c_prs_map_conf"), (AXIS_AT, old_axis, "Achse ip_fac_ti_prs"),
                          (FAC_AT, old_fac, "ip_fac_ti_prs")):
        if cal[base + at:base + at + len(old)] != old:
            sys.exit("CAL: %s entspricht nicht dem erwarteten Stand." % what)
    mpc[CODE_AT:CODE_AT + len(CODE)] = CODE
    mpc[HOOK:HOOK + 4] = struct.pack(">I", NEW)
    cal[base + CONF_AT] = 0
    cal[base + AXIS_AT:base + AXIS_AT + len(axis)] = axis
    cal[base + FAC_AT:base + FAC_AT + len(fac)] = fac
    with open(mpc_out, "xb") as f:
        f.write(mpc)
    with open(cal_out, "xb") as f:
        f.write(cal)
    print("OK: geschrieben", mpc_out, "und", cal_out)

if __name__ == "__main__":
    main()
