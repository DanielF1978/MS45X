#!/usr/bin/env python3
"""MS45.1 457LO02S - LPG Grundfunktion: Flag, Lernsperre RON/Klopf, getrennte Gemischadaption Benzin/LPG.
Author: Daniel_F.

Das Flag liest ein Portbit statt v_saf (Pin 15 bleibt fuer den Drucksensor).
Portbit von X60004-40 ist UNBESTAETIGT: zuerst ms45_pin40_test_patch.py, dann in der CAL setzen:
0x15600 c_lpg_port_idx (0..22), 0x1560C c_lpg_port_mask (32 Bit), 0x15601 c_lpg_pin_act (1 = 12 V setzt das Bit),
0x15603 c_conf_lpg = 1. Auslieferung: LPG aus. Log: 0x3FF604 = gelesenes Register (4 Byte).

Code im externen Flash ab 0xFFFE0000, RAM 0x3FF600-0x3FF641 (nur frei bei lc_var_bn2000 = 0).
Auf Dateien OHNE LPG-Patch anwenden.

Aufruf: python3 ms45_lpg_adaption_patch.py MPC.bin Flash.bin MPC_neu.bin Flash_neu.bin
Flash = ganzer externer Flash (1 MB, ab 0xFFF00000).
Mit dem Boost-Patch: Boost ZUERST anwenden, der LPG-Patch verkettet sich an 0xFFF84834 mit ihm.
Prueft Originalbytes und leere Zielbereiche, ueberschreibt keine Datei.
Pruefsummen und Signatur werden NICHT korrigiert (Aufgabe des Flashers).
Nur im Emulator geprueft, nicht am Steuergeraet.
"""
import os, sys

b = bytes.fromhex
HOOKS = [  # Datei, Adresse in der Datei, Original, neu
    ("mpc", 0x55CA8, b("4800495d"), b("4bf8aa59")),
    ("mpc", 0x36294, b("8982978f"), b("4bfa9e19")),
    ("mpc", 0x394E8, b("4bf435f5"), b("4bfa6bf9")),
    ("mpc", 0x29A8, b("fffc5cc0"), b("fffe0220")),
    ("mpc", 0x29AC, b("fffc5cf0"), b("fffe019c")),
    ("mpc", 0x29B0, b("fffc5da4"), b("fffe02bc")),
]
BLOCKS = [  # Datei, Adresse in der Datei, Daten (muss leer sein)
    ("ext", 0xE0700, b("9421fff07c0802a69001001448079ef93d80ffe5892c56032c090000418200c0814c560c2c0a0000418200b4892c560028090017408000a83d60fffe616b07fc5528103a7d6b402e280900024080000c816b000048000008a16b0000916dde147d6b5038392000002c0b00004182000839200001896c56012c0b00004082000869290001894dde102c09000041820020892c56027c0a48404080000c394a0001480000187d2a4b78480000102c0a000041820008394affff994dde102c0a000041820024892c56027c0a48404180002039400001994dde114800001439400000994dde1039400000994dde11800100147c0803a6382100104e800020002fc024002fc0280030480600304c060030501400306100003060060030600e003060160030601e003060360030605e003060660030606e003060760030607e003060860030608e003060de003060e6003060ee003060f6003060fe")),
    ("ext", 0x55600, b("ff011e00")),
    ("ext", 0x5560C, b("00000000")),
    ("ext", 0xE00AC, b("3d60ffe5896b5604898dde117d8c58388962978f7d8c5b784e800020")),
    ("ext", 0x55604, b("01")),
    ("ext", 0xE00E0, b("896dde182c0b0001408200a43d60ffe5896b56082c0b000140820094896dde11556b07fe898dde197c0b6000418200607d2802a67d0000a65507045e7ce00124898dde19388dde202c0c000041820008388dde3048000425898dde19698c0001998dde19388dde202c0c000041820008388dde30480004397d0001247d2803a63d60ffe5a18b560ab18dde1ca16dde1c2c0b000041820018396bffffb16dde1c39800000998da600998dab383d80fff7618ccadc7d8903a64e8004209421fff07c0802a69001001493e1000c7c7f1b78896dde182c0b000140820018896dde192c0b00014082000c388dde304800038d7fe3fb783d80fffc618c5cf07d8903a64e80042139800000998dde19388dde2048000369388dde2048000395896dde182c0b0001418200084800027d83e1000c800100147c0803a6382100104e8000209421fff07c0802a69001001493e1000c8bedde183d80fffc618c5cc07d8903a64e80042139800000998dde192c1f000141820014388dde2048000301480002294800004839800000b18dde20b18dde30b18dde22b18dde32b18dde24b18dde34b18dde26b18dde36b18dde28b18dde38b18dde2ab18dde3a48000169818db164618c0001918db16483e1000c800100147c0803a6382100104e8000209421fff07c0802a69001001493e1000c7c7f1b787d0000a65507045e7ce00124910100083d80fffc618c5da47d8903a64e800421896dde182c0b00014082005c3d60ffe5896b56082c0b00014082004c896dde192c0b00014082003c388dde304800023da18dde20b19f0000a18dde22b19f0002a18dde24b19f0004a18dde26b19f0016a18dde28b19f0018a18dde2ab19f001a480000b1810100087d00012483e1000c800100147c0803a6382100104e800020896dde182c0b000140820060896dde1a2c0b000041820054896dde1b2c0b000041820040396bffff996dde1b386dde4038800a0038a000123cc0fffe60c603ec3d800001618c48e47d8903a64e8004213d80fff8618c48407d8903a64e80042039800000998dde1a818db1644bfa445c6000000060000000600000002c0300014082000c39800000998dde1a4e8000207c0802a69421fff0900100143d804c50618c4731918dde40a18dde30b18dde44a18dde32b18dde46a18dde34b18dde48a18dde36b18dde4aa18dde38b18dde4ca18dde3ab18dde4e386dde40388000103d80fffc618c92047d8903a64e800421b06dde5039800001998dde1a39800003998dde1b80010014382100107c0803a64e8000207c0802a69421fff090010014386dde4038800a0038a000123d800001618c4a5c7d8903a64e8004215463063e2c03000140820070816dde403d804c50618c47317c0b60004082005c386dde40388000103d80fffc618c92047d8903a64e800421a16dde507c03580040820038a18dde44b18dde30a18dde46b18dde32a18dde48b18dde34a18dde4ab18dde36a18dde4cb18dde38a18dde4eb18dde3a4800002039800000b18dde30b18dde32b18dde34b18dde36b18dde38b18dde3a39800001998dde1880010014382100107c0803a64e800020a18da5dcb1840000a18da5e8b1840002a18da5eab1840004a18dab14b1840006a18dab20b1840008a18dab22b184000a4e800020a1840000b18da5dca1840002b18da5e8a1840004b18da5eaa1840006b18dab14a1840008b18dab20a184000ab18dab22a1840000b18da5eca1840002b18da5eea1840004b18da5f039807fffb18da5deb18da5f2b18da5f43980ffffb18da5fab18da5fc39800000b18da5e0998da600898da6012c0c00004182000c39800001998da601a1840006b18dab24a1840008b18dab26a184000ab18dab2839807fffb18dab16b18dab2ab18dab2c3980ffffb18dab32b18dab3439800000b18dab18998dab38898dab392c0c00004182000c39800001998dab394e800020")),
    ("ext", 0x55608, b("01ff01f4")),
]
# Schreibstelle 0xFFF84834: entweder unveraendert oder schon vom Boost-Patch belegt
EXTHOOK, EXT_ORIG, EXT_NEW = 0x84834, b("818db164"), b("4805bb3c")
BOOST_HOOK, BOOST_STUB = b("480eb39c"), 0x6FBD0
EXIT_AT, EXIT_BOOST = 0xE03D8, b("4808f7f8")


def patch(mpc, ext):
    data = {"mpc": bytearray(mpc), "ext": bytearray(ext)}
    boost = False
    hooks = list(HOOKS)
    cur = bytes(data["ext"][EXTHOOK:EXTHOOK + 4])
    if cur == BOOST_HOOK and data["mpc"][BOOST_STUB:BOOST_STUB + 4] == b("3d60ffe5"):
        boost = True
    elif cur == EXT_ORIG:
        hooks.append(("ext", EXTHOOK, EXT_ORIG, EXT_NEW))
    else:
        sys.exit("Unbekannter Stand bei 0xFFF84834.")
    for f, a, old, new in hooks:
        if data[f][a:a + 4] != old:
            sys.exit("Originalbytes bei %s 0x%X passen nicht (anderer Stand oder LPG schon drin)." % (f, a))
    for f, a, block in BLOCKS:
        if data[f][a:a + len(block)] != b"\xff" * len(block):
            sys.exit("Zielbereich %s 0x%X ist nicht leer." % (f, a))
    for f, a, old, new in hooks:
        data[f][a:a + 4] = new
    for f, a, block in BLOCKS:
        data[f][a:a + len(block)] = block
    if boost:
        # Boost bleibt an 0xFFF84834; der Ausgang seines Codes muss zuerst LPG durchlaufen:
        # 0xFFF84834 -> LPG -> Boost -> 0xFFF84838
        data["ext"][EXTHOOK:EXTHOOK + 4] = EXT_NEW
        data["ext"][EXIT_AT:EXIT_AT + 4] = EXIT_BOOST
    return data["mpc"], data["ext"], boost

def main():
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    mpc_in, ext_in, mpc_out, ext_out = sys.argv[1:]
    for p in (mpc_out, ext_out):
        if os.path.exists(p):
            sys.exit("Zieldatei existiert schon: " + p)
    if os.path.abspath(mpc_out) == os.path.abspath(ext_out):
        sys.exit("Die beiden Zieldateien muessen verschieden heissen.")
    mpc = open(mpc_in, "rb").read()
    ext = open(ext_in, "rb").read()
    if len(mpc) != 0x70000:
        sys.exit("MPC-Datei hat nicht 448 kB.")
    if len(ext) != 0x100000:
        sys.exit("Zweite Datei muss der ganze externe Flash sein (1 MB).")
    mpc, ext, boost = patch(mpc, ext)
    with open(mpc_out, "xb") as f:
        f.write(mpc)
    with open(ext_out, "xb") as f:
        f.write(ext)
    if boost:
        print("Mit dem Boost-Patch verkettet.")
    print("OK: geschrieben", mpc_out, "und", ext_out)

if __name__ == "__main__":
    main()
