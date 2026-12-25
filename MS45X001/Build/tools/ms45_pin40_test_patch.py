#!/usr/bin/env python3
"""MS45.1 457LO02S: Testpatch Portregister -> RAM (Suche nach dem Portbit von X60004-40 E_S_START).
Aufruf: python3 ms45_pin40_test_patch.py MPC.bin MPC_neu.bin
Basis ist der ORIGINALE MPC-Flash (0x00000000-0x0006FFFF). Pruefsummen/Signatur macht der Flasher.
Nur bei lc_var_bn2000 = 0 verwenden (RAM 0x3FF600 sonst belegt)."""
import struct, sys

HOOK, ORIG, CODE, RAM, CNT = 0x55CA8, 0x5A604, 0x6F100, 0x3FF600, 0x3FF640
# (Name, Registeradresse, Breite)  -- nur Adressen, die die Seriensoftware selbst liest
REGS = [("SGPIODT1", 0x2FC024, 4), ("SGPIODT2", 0x2FC028, 4),
        ("QADC_A_PORT", 0x304806, 2), ("QADC_B_PORT", 0x304C06, 2),
        ("PORTQS", 0x305014, 2), ("MPIODR", 0x306100, 2)] + [
        ("MIOS_SCR_%02X" % (a & 0xFF), a, 2) for a in
        (0x306006, 0x30600E, 0x306016, 0x30601E, 0x306036, 0x30605E, 0x306066, 0x30606E,
         0x306076, 0x30607E, 0x306086, 0x30608E, 0x3060DE, 0x3060E6, 0x3060EE, 0x3060F6, 0x3060FE)]

def layout():
    out, p = [], RAM
    for n, a, w in REGS:
        out.append((n, a, w, p)); p += w
    assert p <= CNT
    return out

def d(op, rt, ra, imm): return (op << 26) | (rt << 21) | (ra << 16) | (imm & 0xFFFF)
def ha(a): return ((a + 0x8000) >> 16) & 0xFFFF
def bl(src, dst): return (18 << 26) | ((dst - src) & 0x03FFFFFC) | 1

def build():
    c = [d(37, 1, 1, -16), 0x7C0802A6, d(36, 0, 1, 20)]        # stwu, mflr r0, stw r0
    c.append(bl(CODE + 4 * len(c), ORIG))                      # Originalfunktion
    for _, src, w, dst in layout():
        load, store = (32, 36) if w == 4 else (40, 44)         # lwz/stw, lhz/sth
        c += [d(15, 12, 0, ha(src)), d(load, 11, 12, src), d(15, 12, 0, ha(dst)), d(store, 11, 12, dst)]
    c += [d(15, 12, 0, ha(CNT)), d(40, 11, 12, CNT), d(14, 11, 11, 1), d(44, 11, 12, CNT)]
    c += [d(32, 0, 1, 20), 0x7C0803A6, d(14, 1, 1, 16), 0x4E800020]
    return struct.pack(">%dI" % len(c), *c)

def patch(data):
    b = bytearray(data)
    if len(b) != 0x70000: sys.exit("MPC-Datei muss 458752 Byte haben")
    if struct.unpack_from(">I", b, HOOK)[0] != bl(HOOK, ORIG): sys.exit("Hook-Stelle passt nicht (kein Original)")
    code = build()
    if set(b[CODE:CODE + len(code)]) != {0xFF}: sys.exit("Codebereich nicht frei")
    b[CODE:CODE + len(code)] = code
    struct.pack_into(">I", b, HOOK, bl(HOOK, CODE))
    return bytes(b)

if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    open(sys.argv[2], "wb").write(patch(open(sys.argv[1], "rb").read()))
    print("geschrieben:", sys.argv[2], "Code", len(build()), "Byte ab", hex(CODE))
