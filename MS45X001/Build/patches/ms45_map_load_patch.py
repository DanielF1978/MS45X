#!/usr/bin/env python3
"""MS45.1 457LO02S - Einspritzlast aus dem GEMESSENEN Saugrohrdruck (fuer MAP-Betrieb mit Ueberdruck).

Voraussetzung (in dieser Reihenfolge): ms45_load_source_patch.py, ms45_loadext_patch.py (ms45_axis_ext.py empfohlen).
Die Einspritzlast aendert sich nur bei c_conf_load = 1 UND c_map_inj_conf > 0 (Auslieferung 0 = aus):
  c_map_inj_conf (CAL 0x15742): 0 aus | 1 Messwert | 2 Messwert + Vorausrechnung des Modells
  c_map_ref_max  (CAL 0x15740, LSB 1/12,06 hPa): Obergrenze des Drucks, auf den das Saugrohrmodell regelt
Bei ungueltigem Sensor oder Fehler rechnet die DME wie ohne Patch mit dem Modelldruck (bei Aufladung ZU MAGER -
ein Ladedruckschutz ist noetig).
Bei c_map_inj_conf > 0 ist auch die MAP-Vergleichsluftmasse (maf_kgh_mes, maf_mes) auf c_map_ref_max begrenzt.
Luftmasse ueber 2048 kg/h (immer aktiv, auch bei c_map_inj_conf = 0): darunter bitgenau wie ohne Patch,
darueber wird maf in halbem Massstab gerechnet (bis ca. 4000 kg/h; maf selbst bis 2778 mg/Hub).
maf_kgh_clc (Log, Lambdaadaption) bleibt dann bei 2048 kg/h stehen.

Aufruf: python3 ms45_map_load_patch.py MPC.bin CAL_oder_Flash.bin MPC_neu.bin CAL_oder_Flash_neu.bin
Pruefsummen/Signatur korrigiert der Flasher. NUR IM EMULATOR GEPRUEFT.
"""
import os, struct, sys
CODE_AT = 0x6F768
CODE = bytes.fromhex("a08dc9883d60ffe5898b57102c0c00014c820020898b57422c0c00004d820020880ddf1c2c0000004d820020880dc2ba2c0000004c820020a00ddf182c0000004d8200202c0c000240820018a18db2ec7c0022147c0c005140800008380000007c0403784e800020a18ddf183d60ffe5892b57422c09000041820014a12b57407c0c4840408100087d2c4b784bfffde8")
CODE2_AT = 0x6E980
CODE2 = bytes.fromhex("7d8321d6558caafea16db3547d8b605140800008398000003fe0000063ff4000a14db414554a103a5545043e280cffff41810014b18db2ca7d8363787fe4fb784bfbe7b43960ffffb16db2ca5583f87e2803ffff4081000c386000006063ffff38800000608480004bfbe78c")
HOOKS = [(0x2D13C, 0xA08DC988, 0x4804262D), (0x6F5D8, 0xA18DDF18, 0x480001F8), (0x2D144, 0x4BFDFADD, 0x4804183C)]
NEED = [(0x6F5D8 - 4, 0xB18DDF18), (0x4213C, 0x547FF0BE), (0x2D15C, 0x63FF4000)]      # Lastquelle und LOADEXT vorhanden
CAL_AT, CAL = 0x15740, struct.pack(">HB", round(1000 * 12.06017666543982), 0)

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
            sys.exit("Voraussetzung fehlt bei 0x%05X: erst LOAD_SOURCE, dann LOADEXT anwenden." % a)
    for a, old, new in HOOKS:
        if w(a) != old:
            sys.exit("Originalbytes bei 0x%05X passen nicht (schon gepatcht?)." % a)
    for at, code in ((CODE_AT, CODE), (CODE2_AT, CODE2)):
        if mpc[at:at + len(code)] != b"\xff" * len(code):
            sys.exit("Code-Zielbereich bei 0x%05X ist nicht leer." % at)
    o = base + CAL_AT
    if cal[o:o + len(CAL)] != b"\xff" * len(CAL):
        sys.exit("CAL-Zielbereich ist nicht leer.")
    mpc[CODE_AT:CODE_AT + len(CODE)] = CODE
    mpc[CODE2_AT:CODE2_AT + len(CODE2)] = CODE2
    for a, old, new in HOOKS:
        mpc[a:a + 4] = struct.pack(">I", new)
    cal[o:o + len(CAL)] = CAL
    with open(mpc_out, "xb") as f:
        f.write(mpc)
    with open(cal_out, "xb") as f:
        f.write(cal)
    print("OK: geschrieben", mpc_out, "und", cal_out)

if __name__ == "__main__":
    main()
