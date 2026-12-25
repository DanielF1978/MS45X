#!/usr/bin/env python3
"""MS45.1 457LO02S - Flex Fuel Zuendung: Zuendwinkel nach Ethanolanteil. Author: Daniel_F.

Zusatz AUF den Flex-Fuel-Patch (Serie+Flex Fuel oder Paket MS45X001, Standard und Extended).
Zuendwinkel = Serienkarte (E0) + (E100-Karte - Serienkarte) * Ethanolanteil, fuer
RON98, RON91 (beide gegen EINE E100-Karte) und den optimalen Zuendwinkel ip_iga_ref.
Kein Blend bei: c_conf_ff = 0, LPG aktiv, Sensorfehler/ausserhalb der Spannungsgrenzen,
noch kein gueltiger Wert, c_ff_iga_conf = 0, fehlende Kennung (ungepatchter Tune).
Verwendet wird der kleinere von aktuellem und rampenbegrenztem Ethanolwert:
weniger Ethanol nimmt die Fruehverstellung sofort zurueck, mehr nur mit der Rampe.
E100-Startwerte: aus der RON98-Karte DERSELBEN Datei, konservativ bis +3,0 Grad im
Hochlastbereich, nie ueber ip_iga_ref. GESCHAETZT, am Pruefstand mit Klopfdaten abstimmen.

CAL: 0x16800 Kennung 'FFIG', 0x16804 c_ff_iga_conf, 0x16810 E100-Basis 20x16,
0x16950 E100-Referenz 16x12.

Aufruf Vollflash:  python3 ms45_flex_ignition_patch.py MPC.bin Flash.bin MPC_neu.bin Flash_neu.bin
Aufruf je Tune:    python3 ms45_flex_ignition_patch.py --tune Tune.bin Tune_neu.bin     (116 kB)
Ueberschreibt keine Datei. Pruefsummen/Signatur korrigiert der Flasher.
Nur im Emulator geprueft, nicht am Steuergeraet.
"""
import os, struct, sys

CODE = bytes.fromhex("3d80ffe5816c68003c004646600049477c0b000040820060896c68042c0b0001408200547c0802a6480001017c0803a6408200449421ffe07c0802a6900100249081000890a1000c93c1001093e100147d9e63784800e7ff547f063e3c60fffe606391c08081000880a1000c4800e7ff480000784800e7fe3d80ffe5816c68003c004646600049477c0b000040820098896c68042c0b00014082008c7c0802a6480000897c0803a64082007c9421ffe07c0802a6900100249081000890a1000c93c1001093e100147d9e63784800e2df547f063e3c60fffe606391cc8081000880a1000c4800e2df5463063e7c7f18507c63f1d62c030000408000083863d8f1388027107c6323d67c63fa1483c1001083e10014800100247c0803a6382100204e8000204800e2de3d80ffe5896c5d002c0b00014c8200203d800040896cf6012c0b000141820060a16cf7d0a0ccf7d27d6b3278280bffff4c820020a16cf7c82c0b00004c820020896cf7ca2c0b00024c820020a16cf7c4a18cf7c67c0b6040408000087d6c5b78280c271040810008398027102c0c00004182000c7c0c60004e8000204c4211824e800020")
CODE_AT, DESC_AT, CAL, TUNE = 0xE9000, 0xE91C0, 0x40000, 0x1D000
W_BAS, W_REF = 0xFFFE9000, 0xFFFE9078
HOOKS = [(0x57904, 0xE7FC, W_BAS),   # RON98
         (0x5791C, 0xE7FC, W_BAS),   # RON91
         (0x584D0, 0xE2DC, W_REF)]   # ip_iga_ref
RON98, REF, E100, E100_REF = 0xB24C, 0xB38C, 0x16810, 0x16950


def bl(von, nach):
    return struct.pack(">I", 0x48000001 | ((nach - von) & 0x03FFFFFC))


def interp(x, ax, val):
    if x <= ax[0]:
        return val[0]
    for i in range(1, len(ax)):
        if x <= ax[i]:
            return val[i - 1] + (val[i] - val[i - 1]) * (x - ax[i - 1]) / (ax[i] - ax[i - 1])
    return val[-1]


def e100_map(cal):
    """E100-Startkarte: RON98 + Zugabe nach Last und Drehzahl, begrenzt auf ip_iga_ref"""
    u16 = lambda a: list(struct.unpack_from(">%dH" % struct.unpack_from(">H", cal, a)[0], cal, a + 2))
    u8 = lambda a: list(cal[a + 1:a + 1 + cal[a]])
    rpm, load = u16(0x8990), u16(0x8810)
    ref_rpm, ref_load = [v * 32 for v in u8(0x53A5)], u16(0x87D2)
    if (len(rpm), len(load), len(ref_rpm), len(ref_load)) != (20, 16, 16, 12):
        sys.exit("Achsen der Zuendkennfelder passen nicht (anderer Datenstand).")
    scale = 2.0 if load[0] < 1800 else 1.0          # erweitertes Load Limit: halbe Aufloesung
    out = bytearray(320)
    for i, n in enumerate(rpm):
        fn = interp(n, [900, 1400, 1600, 4500, 5000], [0.0, 0.5, 1.0, 1.0, 0.75])
        for j, m in enumerate(load):
            add = interp(m * scale / 47.181, [250, 300, 350, 380, 420], [0.0, 0.75, 1.5, 2.25, 3.0]) * fn
            row = [interp(m, ref_load, list(cal[REF + k * 12:REF + k * 12 + 12])) for k in range(16)]
            mbt = interp(n, ref_rpm, row)
            s = cal[RON98 + i * 16 + j]
            out[i * 16 + j] = max(s, min(s + round(add / 0.375), int(mbt)))
    return bytes(out)


def maps(cal):
    """traegt Kennung, Schalter und E100-Karten in einen CAL-/Tune-Block ein"""
    if len(cal) < TUNE or cal[0x16800:0x16A10] != b"\xff" * 0x210:
        sys.exit("CAL-Bereich 0x16800-0x16A0F ist nicht leer (schon gepatcht oder anderer Stand).")
    cal[E100:E100 + 320] = e100_map(cal)
    cal[E100_REF:E100_REF + 192] = cal[REF:REF + 192]
    cal[0x16800:0x16805] = b"FFIG\x01"


def patch(mpc, ext):
    mpc, ext = bytearray(mpc), bytearray(ext)
    if ext[0xE6000:0xE6008] != bytes.fromhex("9421ffc07c0802a6"):
        sys.exit("Flex-Fuel-Patch fehlt im externen Flash.")
    for a, old, new in HOOKS:
        if mpc[a:a + 4] != bl(a, old):
            sys.exit("Originalbytes bei 0x%X passen nicht (anderer Stand oder schon gepatcht)." % a)
    desc = b""
    for at, mapadr in ((0x1D20, 0xFFE40000 + E100), (0x1DF4, 0xFFE40000 + E100_REF)):
        desc += struct.pack(">I", mapadr) + bytes(mpc[at + 4:at + 12])
    for a, d in ((CODE_AT, CODE), (DESC_AT, desc)):
        if ext[a:a + len(d)] != b"\xff" * len(d):
            sys.exit("Zielbereich 0x%X ist nicht leer." % a)
        ext[a:a + len(d)] = d
    for a, old, new in HOOKS:
        mpc[a:a + 4] = bl(a, new)
    cal = ext[CAL:CAL + TUNE]
    maps(cal)
    ext[CAL:CAL + TUNE] = cal
    return bytes(mpc), bytes(ext)


def write(path, data):
    with open(path, "xb") as f:
        f.write(data)


def main():
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == "--tune":
        cal = bytearray(open(a[1], "rb").read())
        if len(cal) != TUNE:
            sys.exit("Tune hat nicht 116 kB.")
        maps(cal)
        write(a[2], cal)
        print("OK:", a[2])
        return
    if len(a) != 4:
        sys.exit(__doc__)
    for p in a[2:]:
        if os.path.exists(p):
            sys.exit("Zieldatei existiert schon: " + p)
    mpc, ext = open(a[0], "rb").read(), open(a[1], "rb").read()
    if len(mpc) != 0x70000 or len(ext) != 0x100000:
        sys.exit("Erwartet MPC 448 kB und externen Flash 1 MB.")
    mpc, ext = patch(mpc, ext)
    write(a[2], mpc)
    write(a[3], ext)
    print("OK: geschrieben", a[2], "und", a[3])


if __name__ == "__main__":
    main()
