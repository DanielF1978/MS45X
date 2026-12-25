#!/usr/bin/env python3
"""MS45.1 457LO02S - M3-Tacho: Warmlauf-LEDs und Schaltlicht (Nachbau des MS42-Patches
"M Cluster LED Support").

Die DME setzt in CAN 0x545 Byte 3 das LED-Feld (Bit 4..6). Die Oeltemperatur in Byte 4
(Grad C + 48) sendet die MS45.1 bereits selbst und bleibt unveraendert.

Aufruf: python3 ms45_m3_tacho_patch.py MPC.bin CAL_oder_Flash.bin MPC_neu.bin CAL_oder_Flash_neu.bin
Zweite Datei: CAL-Teil (118784 Byte) oder ganzer externer Flash (1 MB).
Prueft Originalbytes und leere Zielbereiche, ueberschreibt keine Datei.
Pruefsummen und Signatur werden NICHT korrigiert (Aufgabe des Flashers).
Nur im Emulator geprueft.
"""
import os, struct, sys

HOOK, HOOK_ORIG = 0x4BD94, bytes.fromhex("898dc2b6")   # lbz r12, lv_err_toil
CODE_AT = 0x6F800
CAL_AT = 0x15900
# Aufbau CAL ab CAL_AT (Rohwerte): Toil = Grad C + 40, Drehzahl = 1/min / 32, LED = Byte 3
CAL = bytes([3,                                        # +0x00 c_conf_icl_led
             100, 105, 110, 115, 120, 125, 160,        # +0x01 ldp_toil_led (60..85, 120 Grad C)
             0x70, 0x60, 0x50, 0x40, 0x30, 0x20, 0x70, # +0x08 id_icl_toil_led
             0xFF,                                     # +0x0F frei
             0xC0, 0xC2, 0xC3, 0xC5, 0xC6, 0xC8,       # +0x10 ldp_n_led (6144..6400)
             0x00, 0x30, 0x40, 0x50, 0x60, 0x70])      # +0x16 id_icl_n_led

# Maschinencode (PowerPC), aus PowerPC-Assembler erzeugt
CODE = bytes.fromhex(
    "9421fff0906100089081000c3d60ffe5616b5900898b00002c0c0000418200b8"
    "280c0003418100b038a000007180000141820034880dbfda386b000138800006"
    "2c040000418200187d8320ae7c0060004080000c3884ffff4bffffe8386b0008"
    "7ca320ae898b0000718c000241820054880dbf8d386b0010388000052c040000"
    "418200187d8320ae7c0060004080000c3884ffff4bffffe8386b00167d8320ae"
    "5583067654a406767ca563787c032000408000087c83237854a5073e7ca51b78"
    "880dc4f850a0067654a5073e7c002b78980dc4f8806100088081000c38210010"
    "898dc2b64e800020")

HOOK_NEW = struct.pack(">I", (18 << 26) | ((CODE_AT - HOOK) & 0x3FFFFFC) | 1)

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
    if len(cal) == 0x1D000:
        o = CAL_AT
    elif len(cal) == 0x100000:
        o = 0x40000 + CAL_AT
    else:
        sys.exit("Zweite Datei ist weder CAL-Teil noch 1-MB-Flash.")
    if mpc[HOOK:HOOK + 4] != HOOK_ORIG:
        sys.exit("Originalbytes am Hook passen nicht (anderer Stand oder Patch schon drin).")
    if mpc[CODE_AT:CODE_AT + len(CODE)] != b"\xff" * len(CODE) or cal[o:o + len(CAL)] != b"\xff" * len(CAL):
        sys.exit("Zielbereich ist nicht leer.")
    mpc[HOOK:HOOK + 4] = HOOK_NEW
    mpc[CODE_AT:CODE_AT + len(CODE)] = CODE
    cal[o:o + len(CAL)] = CAL
    with open(mpc_out, "xb") as f:
        f.write(mpc)
    with open(cal_out, "xb") as f:
        f.write(cal)
    print("OK: geschrieben", mpc_out, "und", cal_out)

if __name__ == "__main__":
    main()
