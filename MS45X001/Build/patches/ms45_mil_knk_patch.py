#!/usr/bin/env python3
"""MS45.1 457LO02S - MIL-Klopfleuchte (Nachbau des MS43-Patches "MIL Light").

Die Motorkontrollleuchte blinkt fuer c_t_knk_mil, wenn die Serien-Klopferkennung Klopfen meldet.
Nur das Lampenbit in CAN 0x545 wird uebersteuert; lv_mil und Fehlerspeicher bleiben unveraendert.

Aufruf: python3 ms45_mil_knk_patch.py MPC.bin CAL_oder_Flash.bin MPC_neu.bin CAL_oder_Flash_neu.bin
Zweite Datei: CAL-Teil (118784 Byte) oder ganzer externer Flash (1 MB).
Prueft Originalbytes und leere Zielbereiche, ueberschreibt keine Datei.
Pruefsummen und Signatur werden NICHT korrigiert (Aufgabe des Flashers).
Nur im Emulator geprueft.
"""
import os, struct, sys

HOOK, HOOK_ORIG = 0x4BB2C, bytes.fromhex("898da040")   # lbz r12, lv_mil
CODE_AT = 0x6F000
CAL_AT = 0x15700
CAL = bytes([3, 150])      # c_conf_knk_mil = 3 (leicht + stark), c_t_knk_mil = 1,50 s

R13 = 0x4017F0
LV_MIL, KNK, CTR = 0x3FB830, 0x3FE3FC, 0x3FE8F3

def build():
    d = lambda op, rt, ra, imm: (op << 26) | (rt << 21) | (ra << 16) | (imm & 0xFFFF)
    r13 = lambda a: (a - R13) & 0xFFFF
    BLR = 0x4E800020
    li = lambda r, v: d(14, r, 0, v)
    cmpwi = lambda r, v: d(11, 0, r, v)
    cmplwi = lambda r, v: d(10, 0, r, v)
    BC = {"beq": (12, 2), "bne": (4, 2), "bgt": (12, 1)}
    prog = [
        d(15, 11, 0, 0xFFE5),            # lis r11, CAL
        d(34, 0, 11, CAL_AT & 0xFFFF),   # lbz r0, c_conf_knk_mil
        cmpwi(0, 0), ("beq", "orig"),
        cmplwi(0, 3), ("bgt", "orig"),
        li(12, 0x555), cmpwi(0, 1), ("beq", "mask"),   # 1: nur leichtes Klopfen
        li(12, 0xAAA), cmpwi(0, 2), ("beq", "mask"),   # 2: nur starkes Klopfen
        li(12, 0xFFF),                                 # 3: beides
        "mask",
        d(40, 0, 13, r13(KNK)),          # lhz r0, Klopfstaerke je Zylinder
        (31 << 26) | (0 << 21) | (0 << 16) | (12 << 11) | (28 << 1),  # and r0, r0, r12
        li(12, 0), d(44, 12, 13, r13(KNK)),            # Ereignis verbrauchen
        d(34, 12, 13, r13(CTR)), cmpwi(12, 0), ("bne", "run"),
        cmpwi(0, 0), ("beq", "orig"),
        d(34, 12, 11, (CAL_AT + 1) & 0xFFFF),          # lbz r12, c_t_knk_mil
        cmpwi(12, 0), ("beq", "orig"),
        d(38, 12, 13, r13(CTR)), li(12, 1), BLR,       # Start: Lampe an
        "run",
        d(14, 12, 12, -1), d(38, 12, 13, r13(CTR)),
        (21 << 26) | (12 << 21) | (12 << 16) | (29 << 11) | (31 << 6) | (31 << 1),  # r12 = Bit 3
        BLR,
        "orig",
        d(34, 12, 13, r13(LV_MIL)), BLR,
    ]
    labels, n = {}, 0
    for p in prog:
        if isinstance(p, str):
            labels[p] = n
        else:
            n += 4
    out, pc = [], 0
    for p in prog:
        if isinstance(p, str):
            continue
        if isinstance(p, tuple):
            bo, bi = BC[p[0]]
            p = (16 << 26) | (bo << 21) | (bi << 16) | ((labels[p[1]] - pc) & 0xFFFC)
        out.append(struct.pack(">I", p))
        pc += 4
    return b"".join(out)

CODE = build()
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
