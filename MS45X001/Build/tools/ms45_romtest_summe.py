#!/usr/bin/env python3
"""MS45.1 (457LO02S): die beiden Summen der Ueberwachung pruefen/korrigieren.

Programm + CAL im Flash:  python ms45_romtest_summe.py FLASH.bin MPC.bin [FLASH_neu.bin]
Tune (118784 Byte):       python ms45_romtest_summe.py TUNE.bin [TUNE_neu.bin]

Ohne *_neu wird nur geprueft. Vorhandene Dateien werden nicht ueberschrieben.

Codesumme:  Sollwert 0xFFF60600, Bereiche ab 0xFFF60608 (Flash + MPC)
CAL-Summe:  Sollwert CAL 0x57DC, Bereiche ab 0xFFF60620 (Bereiche aus dem Serienprogramm)
Beide: 64-Bit-Summe der 32-Bit-Worte, Startwert 0x0123456789ABCDEF.
CRC und Signatur werden NICHT angefasst (macht der Flasher, danach).
Nicht am Fahrzeug getestet.
"""
import os
import struct
import sys

SEED = 0x0123456789ABCDEF
CAL_RANGES = ((0x240, 0x7C8),)      # CAL-Offsets, aus 0xFFF60620 von 457LO02S
CAL_SUM = 0x57DC


def add(total, data):
    for (w,) in struct.iter_unpack(">I", data):
        total = (total + w) & 0xFFFFFFFFFFFFFFFF
    return total


def code_sum(flash, mpc):
    total = SEED
    for i in range(3):
        start, end = struct.unpack_from(">II", flash, 0x60608 + 8 * i)
        data = flash[start - 0xFFF00000:end - 0xFFF00000] if start >= 0xFFF00000 else mpc[start:end]
        if end <= start or len(data) != end - start or len(data) % 4:
            sys.exit(f"Unplausibler Bereich 0x{start:X}-0x{end:X}: falsche Datei?")
        total = add(total, data)
    return total


def cal_sum(buf, base):
    total = SEED
    for start, end in CAL_RANGES:
        total = add(total, buf[base + start:base + end])
    return total


def check(buf, at, ist, name):
    soll = struct.unpack_from(">Q", buf, at)[0]
    print(f"{name}: gespeichert {soll:016X}  berechnet {ist:016X}  ->  {'OK' if soll == ist else 'FALSCH'}")
    ok = soll == ist
    struct.pack_into(">Q", buf, at, ist)
    return ok


def main(args):
    if not args:
        sys.exit(__doc__)
    buf = bytearray(open(args[0], "rb").read())
    if len(buf) == 118784 and len(args) <= 2:
        out = args[1] if len(args) == 2 else None
        ok = check(buf, CAL_SUM, cal_sum(buf, 0), "CAL-Summe ")
    elif len(buf) == 0x100000 and len(args) in (2, 3):
        mpc = open(args[1], "rb").read()
        if len(mpc) != 0x70000:
            sys.exit("MPC muss 458752 Byte haben")
        if struct.unpack_from(">II", buf, 0x60620) != (0xFFE40240, 0xFFE407C8):
            sys.exit("Anderer Programmstand: CAL-Bereiche unbekannt")
        out = args[2] if len(args) == 3 else None
        a = check(buf, 0x60600, code_sum(buf, mpc), "Codesumme ")
        b = check(buf, 0x40000 + CAL_SUM, cal_sum(buf, 0x40000), "CAL-Summe ")
        ok = a and b
    else:
        sys.exit(__doc__)
    if out is None:
        sys.exit(0 if ok else 1)
    if os.path.exists(out):
        sys.exit(f"{out} existiert bereits, nichts geschrieben")
    open(out, "wb").write(buf)
    print(f"geschrieben: {out}")


if __name__ == "__main__":
    main(sys.argv[1:])
