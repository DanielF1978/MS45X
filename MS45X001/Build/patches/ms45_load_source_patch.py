#!/usr/bin/env python3
"""MS45.1 457LO02S - Lastquelle per CAL-Byte c_conf_load (nur Saugbetrieb, NICHT fuer Aufladung).

0 = HFM (Auslieferung, Verhalten wie Serie)
1 = MAP-Sensor an X60004-15, HFM wird nicht ausgewertet; Fehler: P0108/P0107, Rueckfall Alpha/N
2 = Alpha/N, weder HFM noch MAP; TPS-Widerspruch fuehrt in den ETC-Notlauf

Auf die ORIGINAL-Dateien anwenden.
Aufruf: python3 ms45_load_source_patch.py MPC.bin CAL_oder_Flash.bin MPC_neu.bin CAL_oder_Flash_neu.bin
Zweite Datei: CAL-Teil (118784 Byte) oder ganzer externer Flash (1 MB).
RAM 0x3FF700-0x3FF723: nur frei bei lc_var_bn2000 = 0.
Pruefsummen und Signatur werden NICHT korrigiert (Aufgabe des Flashers).
Nur im Emulator geprueft.
"""
import os, struct, sys
HOOKS = [  # Adresse, Original, neu
    (0x11470, 0x3BE00000, 0x4805DF91),
    (0x11028, 0x5463F4BE, 0x4805E469),
    (0x2C71C, 0xB06DB2BE, 0x48042E55),
    (0x500C8, 0x988DBF16, 0x4801F599),
    (0x3D9F8, 0x898DC2BA, 0x48031CC9),
    (0x3DA54, 0x898DC2BA, 0x48031C6D),
    (0x3DAE8, 0x898DC2BA, 0x48031BD9),
    (0x4FCE0, 0x3C600000, 0x4801FA21),
    (0x04674, 0xFFE48F9A, 0x003FF710),
]
CODE = {
    0x6F400: "39800000918ddf10918ddf14918ddf18918ddf1c3d60ffe5898b5710396b57202c0c00014182000c3d60ffe4616b8f9a3d200040a18b0000b189f710a18b0002b189f712a18b0004b189f714a18b0006b189f716a18b0008b189f718a18b000ab189f71aa18b000cb189f71ca18b000eb189f71ea18b0010b189f7203be000004e800020",
    0x6F490: "b06ddf10a18ddf12558bd97e7d8b60507d8c1a14b18ddf12380000003d60ffe5a18b57127c0360404180003ca18b57147c03604041810030380000017d4000a67c1113a6818ddf14558b463e280b00ff418200107d8c1a143d8c0100918ddf147d400124980ddf1c3d60ffe5898b5710396b57202c0c00014182000c3d60ffe4616b8f9a3d200040a18b0000b189f710a18b0002b189f712a18b0004b189f714a18b0006b189f716a18b0008b189f718a18b000ab189f71aa18b000cb189f71ca18b000eb189f71ea18b0010b189f7205463f0be4e800020",
    0x6F570: "7d4000a67c1113a6818ddf1439600000916ddf147d400124558b463e2c0b000041820048558c023e3d20ffe5558c20367d8c5b96a00957167d8c01d6558ca33ea80957187d8c02142c0c00004080000839800000280cffff4081000c39800000618cffffb18ddf18a18ddf18a00db3567d8c01d6558caafe280cffff4081000c39800000618cffffa00db3547d8060502c0c00004080000839800000b18ddf1a3d20ffe5880957102c000002418200382c00000140820034880ddf1c2c00000041820024880dc2ba2c00000040820018a00ddf182c0000004182000c7d83637848000008a06db31eb06db2be4e800020",
    0x6F660: "3d80ffe5898c57102c0c0002418200442c0c000140820040898ddf1c2c0c000041820030898dc2ba2c0c000040820024898dbf0a2c0c00004182001c898dc3752c0c000040820010388000014800000838800000988dbf164e800020",
    0x6F6C0: "898dc2ba2c0c0000408200343d80ffe5898c57102c0c0002418200202c0c000140820010898ddf1c2c0c00004182000c398000004e800020398000014e800020",
    0x6F700: "3d60ffe5898b57102c0c0002418200502c0c00014082004c898dc0872c0c00004082003c898dc0632c0c000041820030a14ddf103be00011a18b57147c0a6040418100203be00012a18b57127c0a6040418000103be00010480000083be000003c6000004e800020",
}
CAL_DATA = [  # c_conf_load, -, c_map_v_min, c_map_v_max, c_map_gain, c_map_ofs; DTC-Datensatz MAP
    (0x15710, "0000003303cd26ccfd02"),
    (0x15720, "0108010700000000000027831126a74f4400"),
]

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
        base = 0
    elif len(cal) == 0x100000:
        base = 0x40000
    else:
        sys.exit("Zweite Datei ist weder CAL-Teil noch 1-MB-Flash.")
    for a, old, new in HOOKS:
        if mpc[a:a + 4] != struct.pack(">I", old):
            sys.exit("Originalbytes bei 0x%05X passen nicht (anderer Stand oder schon gepatcht)." % a)
        mpc[a:a + 4] = struct.pack(">I", new)
    for a, h in CODE.items():
        c = bytes.fromhex(h)
        if mpc[a:a + len(c)] != b"\xff" * len(c):
            sys.exit("Code-Zielbereich ist nicht leer.")
        mpc[a:a + len(c)] = c
    for a, h in CAL_DATA:
        d = bytes.fromhex(h)
        o = base + a
        if cal[o:o + len(d)] != b"\xff" * len(d):
            sys.exit("CAL-Zielbereich ist nicht leer.")
        cal[o:o + len(d)] = d
    with open(mpc_out, "xb") as f:
        f.write(mpc)
    with open(cal_out, "xb") as f:
        f.write(cal)
    print("OK: geschrieben", mpc_out, "und", cal_out)

if __name__ == "__main__":
    main()
