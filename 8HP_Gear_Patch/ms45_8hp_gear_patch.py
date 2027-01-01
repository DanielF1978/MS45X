#!/usr/bin/env python3
"""8HP gear detection patch for MS45.1 457LO02S (MPC flash).

Port of github.com/MagicOnioNn/ms45.1-4570LN00S-8hp-patch (MIT, written for 4570LN00S).
0x0BA raw code 11 = 7th gear, 12 = 8th gear; reverse moves from 7 to 10 internally.
Requires BN2000 operation (CAL lc_var_bn2000 = 1). Do not combine with MS45X001.
Checksums/signature are not corrected here (the MS45 flasher does that).

Usage:  python3 ms45_8hp_gear_patch.py MPC_in.bin MPC_out.bin [--remove]
"""
import os, struct, sys

CAVE = 0x6FF80


def branch(src, dst):
    return 0x48000000 | ((dst - src) & 0x03FFFFFC)


CODE = struct.pack(">4I", 0x38600007, branch(CAVE + 4, 0x45F44),
                   0x38600008, branch(CAVE + 12, 0x45F44))
# address, original, patched, description
SITES = [
    (0x45EF0, "00045f40", "%08x" % CAVE,       "jump table, raw code 11"),
    (0x45EF4, "00045f40", "%08x" % (CAVE + 8), "jump table, raw code 12"),
    (0x45F38, "38600007", "3860000a",          "reverse: gear_info = 10"),
    (0x55FB4, "2c050007", "2c05000a",          "reverse check"),
    (0x560B4, "2c050007", "2c05000a",          "reverse check"),
    (0x6AD7C, "2c1e0007", "2c1e000a",          "reverse check (cruise control)"),
    (CAVE,    "ff" * 16,  CODE.hex(),          "new code: gear 7 / gear 8"),
]


def patch(data, remove=False):
    if len(data) != 0x70000:
        raise ValueError("expected the 448 kB MPC flash file")
    if data[0x3210:0x3214] != bytes.fromhex("00045c20"):
        raise ValueError("CAN callback at 0x3210 is not stock (hybrid patch?): not compatible")
    buf = bytearray(data)
    for addr, stock, new, why in SITES:
        old, repl = (new, stock) if remove else (stock, new)
        old, repl = bytes.fromhex(old), bytes.fromhex(repl)
        have = bytes(buf[addr:addr + len(old)])
        if have != old:
            raise ValueError("0x%X (%s): expected %s, found %s" % (addr, why, old.hex(), have.hex()))
        buf[addr:addr + len(old)] = repl
    return bytes(buf)


def main(argv):
    remove = "--remove" in argv
    args = [a for a in argv if a != "--remove"]
    if len(args) != 2:
        sys.exit(__doc__)
    if os.path.exists(args[1]):
        sys.exit("output file already exists: " + args[1])
    try:
        with open(args[0], "rb") as f:
            out = patch(f.read(), remove)
    except ValueError as e:
        sys.exit("ABORT: %s. Nothing written." % e)
    with open(args[1], "wb") as f:
        f.write(out)
    print("removed" if remove else "patched", "->", args[1])


if __name__ == "__main__":
    main(sys.argv[1:])
