#!/usr/bin/env python3
"""MS45.1 457LO02S - LPG Teillast-VANOS: eigene VANOS-Teillastkennfelder unter LPG.
Author: Daniel_F.

Zusatz NACH LPG Volllast-VANOS (z. B. auf die Dateien des Pakets MS45X001, Standard und Extended).
Aendert nur den externen Flash. Unter LPG gelten eigene Kennfelder (16 Drehzahl x 12 Last) statt
ip_cam_sp_1/2_in_pl und ip_cam_sp_1/2_ex_pl. Startwerte = Kopie der Benzinkennfelder DERSELBEN Datei.
CAL: 0x16750 Kennung 'LPGP', 0x16C00/0x16CC0 Einlass 1/2, 0x16D80/0x16E40 Auslass 1/2
(je 192 Byte). Schalter: c_lpg_cam_conf (0x1650C) aus dem Volllast-VANOS-Patch. Ohne Kennung Benzinkennfelder.

Aufruf Vollflash:  python3 ms45_lpg_vanos_part_patch.py MPC.bin Flash.bin Flash_neu.bin     (MPC bleibt)
Aufruf je Tune:    python3 ms45_lpg_vanos_part_patch.py --tune Tune.bin Tune_neu.bin        (116 kB)
Ueberschreibt keine Datei. Pruefsummen/Signatur korrigiert der Flasher.
Nur im Emulator geprueft, nicht am Steuergeraet.
"""
import os, sys

b = bytes.fromhex
CODE_AT, CAL, TUNE, N = 0xE0B60, 0x40000, 0x1D000, 192
CODE = b("3d80ffe5818c67506d8c4c50280c4750408200303d80ffe5898c650c2c0c0001408200203d800040898cf6012c0c0001408200103c60ffe560636c004e8000203c60ffe53863a98c4e8000203d80ffe5818c67506d8c4c50280c4750408200303d80ffe5898c650c2c0c0001408200203d800040898cf6012c0c0001408200103c60ffe560636cc04e8000203c60ffe53863ab0c4e8000203d80ffe5818c67506d8c4c50280c4750408200303d80ffe5898c650c2c0c0001408200203d800040898cf6012c0c0001408200103c60ffe560636d804e8000203c60ffe53863a8cc4e8000203d80ffe5818c67506d8c4c50280c4750408200303d80ffe5898c650c2c0c0001408200203d800040898cf6012c0c0001408200103c60ffe560636e404e8000203c60ffe53863aa4c4e800020")
HOOKS = [  # externer Flash: Adresse, Original, neu
    (0x75DA4, b("3863ab0c"), b("4806ae09")),
    (0x75DB4, b("3863a98c"), b("4806adad")),
    (0x75DFC, b("3863ab0c"), b("4806adb1")),
    (0x75E28, b("3863a98c"), b("4806ad39")),
    (0x75FA0, b("3863ab0c"), b("4806ac0d")),
    (0x76294, b("3863aa4c"), b("4806a9b1")),
    (0x762A4, b("3863a8cc"), b("4806a955")),
    (0x762F0, b("3863aa4c"), b("4806a955")),
    (0x7631C, b("3863a8cc"), b("4806a8dd")),
    (0x764A8, b("3863aa4c"), b("4806a79d")),
]
MAPS = [(0x16C00, 0xA98C), (0x16CC0, 0xAB0C), (0x16D80, 0xA8CC), (0x16E40, 0xAA4C)]  # LPG, Benzin


def copy_maps(cal):
    """traegt Kennung und Kennfeldkopien in einen CAL-/Tune-Block ein"""
    if len(cal) < TUNE or cal[0x16508:0x1650C] != b"LPGV":
        sys.exit("LPG Volllast-VANOS fehlt in CAL/Tune.")
    if cal[0x16750:0x16756] != b"\xff" * 6 or cal[0x16C00:0x16F00] != b"\xff" * 0x300:
        sys.exit("CAL-Bereich fuer LPG Teillast-VANOS ist nicht leer (schon gepatcht oder anderer Stand).")
    cal[0x16750:0x16754] = b"LPGP"
    for new, old in MAPS:
        cal[new:new + N] = cal[old:old + N]


def patch(mpc, ext):
    ext = bytearray(ext)
    if mpc[0x578F8:0x578FC] != b("4bf89009") or ext[0xE0A40:0xE0A44] != b("3d80ffe5"):
        sys.exit("LPG-Zuendung/Volllast-VANOS fehlt (erst diese anwenden).")
    for a, old, new in HOOKS:
        if ext[a:a + 4] != old:
            sys.exit("Originalbytes bei 0x%X passen nicht." % a)
        ext[a:a + 4] = new
    if ext[CODE_AT:CODE_AT + len(CODE)] != b"\xff" * len(CODE):
        sys.exit("Zielbereich 0x%X ist nicht leer." % CODE_AT)
    ext[CODE_AT:CODE_AT + len(CODE)] = CODE
    cal = ext[CAL:CAL + TUNE]
    copy_maps(cal)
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
        copy_maps(cal)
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
