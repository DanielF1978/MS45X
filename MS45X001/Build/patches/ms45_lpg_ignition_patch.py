#!/usr/bin/env python3
"""MS45.1 457LO02S - LPG Zuendung: eigene Zuendkennfelder unter LPG.
Author: Daniel_F.

Zusatz AUF die LPG-Grundfunktion (wie im Paket MS45X001, Standard und Extended).
Unter LPG: beide Basiskarten (RON98 und RON91) zeigen auf EINE LPG-Karte, der optimale
Zuendwinkel (Momentenmodell) auf eine zweite LPG-Karte. Startwerte = Kopie der Benzinkarten
RON98 bzw. ip_iga_ref aus DERSELBEN Datei.
CAL: 0x16500 Kennung 'LPGI', 0x16504 c_lpg_iga_conf (1 = ein), 0x16510 LPG-Basis 20x16,
0x16650 LPG-Referenz 16x12. Ohne Kennung (z. B. unveraenderter Tune) gelten die Benzinkarten.

Aufruf Vollflash:  python3 ms45_lpg_ignition_patch.py MPC.bin Flash.bin MPC_neu.bin Flash_neu.bin
Aufruf je Tune:    python3 ms45_lpg_ignition_patch.py --tune Tune.bin Tune_neu.bin     (116 kB)
Ueberschreibt keine Datei. Pruefsummen/Signatur korrigiert der Flasher.
Nur im Emulator geprueft, nicht am Steuergeraet.
"""
import os, sys

b = bytes.fromhex
CODE_AT, DESC_AT, CAL, TUNE = 0xE0900, 0xE0A00, 0x40000, 0x1D000
CODE = b("3d60ffe5818b65003c604c50606347497c0c18004082002c898b65042c0c0001408200203d600040898bf6012c0c0001408200103c60fffe60630a004e80002038601d204e8000203d60ffe5818b65003c604c50606347497c0c18004082002c898b65042c0c0001408200203d600040898bf6012c0c0001408200103c60fffe60630a004e80002038601d2c4e8000203d60ffe5818b65003c604c50606347497c0c18004082002c898b65042c0c0001408200203d600040898bf6012c0c0001408200103c60fffe60630a0c4e80002038601df44e800020")
DESC = b("ffe56510ffe48990ffe48810ffe56650ffe453a5ffe487d2")
HOOKS = [  # MPC: Adresse, Original, neu
    (0x578F8, b("38601d20"), b("4bf89009")),
    (0x57910, b("38601d2c"), b("4bf89039")),
    (0x584C4, b("38601df4"), b("4bf884cd")),
]
NEED = [(0x55CA8, b("4bf8aa59")), (0x36294, b("4bfa9e19"))]  # LPG-Grundfunktion


def maps(cal):
    """traegt Kennung, Schalter und Kartenkopien in einen CAL-/Tune-Block ein"""
    if len(cal) < TUNE or cal[0x16500:0x16710] != b"\xff" * 0x210:
        sys.exit("CAL-Bereich 0x16500-0x1670F ist nicht leer (schon gepatcht oder anderer Stand).")
    cal[0x16500:0x16505] = b"LPGI\x01"
    cal[0x16510:0x16650] = cal[0xB24C:0xB38C]   # ip_iga_bas_ron_98
    cal[0x16650:0x16710] = cal[0xB38C:0xB44C]   # ip_iga_ref


def patch(mpc, ext):
    mpc, ext = bytearray(mpc), bytearray(ext)
    for a, v in NEED:
        if mpc[a:a + 4] != v:
            sys.exit("LPG-Grundfunktion fehlt in der MPC-Datei.")
    for a, old, new in HOOKS:
        if mpc[a:a + 4] != old:
            sys.exit("Originalbytes bei 0x%X passen nicht." % a)
    if ext[0xE0700:0xE0704] != b("9421fff0"):
        sys.exit("LPG-Flag-Code bei 0xFFFE0700 fehlt im externen Flash.")
    for a, d in ((CODE_AT, CODE), (DESC_AT, DESC)):
        if ext[a:a + len(d)] != b"\xff" * len(d):
            sys.exit("Zielbereich 0x%X ist nicht leer." % a)
        ext[a:a + len(d)] = d
    for a, old, new in HOOKS:
        mpc[a:a + 4] = new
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
