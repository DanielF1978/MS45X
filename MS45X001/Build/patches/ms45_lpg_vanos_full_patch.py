#!/usr/bin/env python3
"""MS45.1 457LO02S - LPG Volllast-VANOS: eigene VANOS-Volllastkurven unter LPG.
Author: Daniel_F.

Zusatz NACH ms45_lpg_ignition_patch.py (LPG-Grundfunktion und Zuendung). Aendert nur den externen Flash.
Unter LPG gelten eigene Kurven statt ip_cam_sp_1/2_in_fl__n und ip_cam_sp_1/2_ex_fl__n.
Startwerte = Kopie der Benzinkurven DERSELBEN Datei.
CAL: 0x16508 Kennung 'LPGV', 0x1650C c_lpg_cam_conf (1 = ein), 0x16710/20 Einlass 1/2,
0x16730/40 Auslass 1/2 (je 16 Byte). Ohne Kennung gelten die Benzinkurven.

Aufruf Vollflash:  python3 ms45_lpg_vanos_full_patch.py MPC.bin Flash.bin Flash_neu.bin     (MPC bleibt)
Aufruf je Tune:    python3 ms45_lpg_vanos_full_patch.py --tune Tune.bin Tune_neu.bin        (116 kB)
Ueberschreibt keine Datei. Pruefsummen/Signatur korrigiert der Flasher.
Nur im Emulator geprueft, nicht am Steuergeraet.
"""
import os, sys

b = bytes.fromhex
CODE_AT, CAL, TUNE = 0xE0A40, 0x40000, 0x1D000
CODE = b("3d80ffe5818c65086d8c4c50280c4756408200303d80ffe5898c650c2c0c0001408200203d800040898cf6012c0c0001408200103c60ffe5606367104e80002038629dd94e8000203d80ffe5818c65086d8c4c50280c4756408200303d80ffe5898c650c2c0c0001408200203d800040898cf6012c0c0001408200103c60ffe5606367204e80002038629e414e8000203d80ffe5818c65086d8c4c50280c4756408200303d80ffe5898c650c2c0c0001408200203d800040898cf6012c0c0001408200103c60ffe5606367304e80002038629da54e8000203d80ffe5818c65086d8c4c50280c4756408200303d80ffe5898c650c2c0c0001408200203d800040898cf6012c0c0001408200103c60ffe5606367404e80002038629e0d4e800020")
HOOKS = [  # externer Flash: Adresse, Original, neu
    (0x75D50, b("38629dd9"), b("4806acf1")),
    (0x75D44, b("38629e41"), b("4806ad45")),
    (0x75F78, b("38629e41"), b("4806ab11")),
    (0x7623C, b("38629da5"), b("4806a895")),
    (0x76230, b("38629e0d"), b("4806a8e9")),
    (0x7647C, b("38629e0d"), b("4806a69d")),
]
CURVES = [(0x16710, 0x1DC9), (0x16720, 0x1E31), (0x16730, 0x1D95), (0x16740, 0x1DFD)]  # LPG, Benzin


def maps(cal):
    """traegt Kennung, Schalter und Kurvenkopien in einen CAL-/Tune-Block ein"""
    if (len(cal) < TUNE or cal[0x16508:0x1650D] != b"\xff" * 5
            or cal[0x16710:0x16750] != b"\xff" * 0x40):
        sys.exit("CAL-Bereich fuer LPG Volllast-VANOS ist nicht leer (schon gepatcht oder anderer Stand).")
    cal[0x16508:0x1650D] = b"LPGV\x01"
    for new, old in CURVES:
        cal[new:new + 16] = cal[old:old + 16]


def patch(mpc, ext):
    ext = bytearray(ext)
    if mpc[0x578F8:0x578FC] != b("4bf89009") or ext[0xE0900:0xE0904] != b("3d60ffe5"):
        sys.exit("LPG-Zuendung fehlt (erst ms45_lpg_ignition_patch.py anwenden).")
    for a, old, new in HOOKS:
        if ext[a:a + 4] != old:
            sys.exit("Originalbytes bei 0x%X passen nicht." % a)
        ext[a:a + 4] = new
    if ext[CODE_AT:CODE_AT + len(CODE)] != b"\xff" * len(CODE):
        sys.exit("Zielbereich 0x%X ist nicht leer." % CODE_AT)
    ext[CODE_AT:CODE_AT + len(CODE)] = CODE
    cal = ext[CAL:CAL + TUNE]
    maps(cal)
    ext[CAL:CAL + TUNE] = cal
    return bytes(ext)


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
    if len(a) != 3:
        sys.exit(__doc__)
    if os.path.exists(a[2]):
        sys.exit("Zieldatei existiert schon: " + a[2])
    mpc, ext = open(a[0], "rb").read(), open(a[1], "rb").read()
    if len(mpc) != 0x70000 or len(ext) != 0x100000:
        sys.exit("Erwartet MPC 448 kB und externen Flash 1 MB.")
    write(a[2], patch(mpc, ext))
    print("OK: geschrieben", a[2])


if __name__ == "__main__":
    main()
