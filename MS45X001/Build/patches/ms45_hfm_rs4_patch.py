#!/usr/bin/env python3
"""MS45.1 457LO02S - groesserer HFM (Audi RS4, Bosch 0280218067) fuer Aufladung. Author: Daniel_F.

Voraussetzung: ms45_load_source_patch.py, ms45_loadext_patch.py, (ms45_axis_ext.py), ms45_map_load_patch.py.
Aufruf: python3 ms45_hfm_rs4_patch.py MPC.bin CAL_oder_Flash.bin MPC_neu.bin CAL_oder_Flash_neu.bin

IMMER aktiv nach dem Patchen (MPC und CAL nur GEMEINSAM flashen, sonst Last um Faktor 2 falsch):
  - HFM-Kennlinie (CAL 0xB7F0) mit 1/32 statt 1/64 kg/h, Messbereich bis 2048 kg/h, RS4-Kennlinie 0280218067
  - c_maf_max_diag (CAL 0x5AE8) auf 1800 kg/h (Serie 750: sonst HFM-Fehler unter Ladedruck)
Zuschaltbar, c_hfm_inj_conf (CAL 0x15743), nur bei c_conf_load = 0:
  0 aus (Auslieferung; OHNE diese Funktion ist der Betrieb ueber ca. 1,3 bar absolut ZU MAGER)
  1 Einspritzlast aus dem HFM-Messwert   2 Messwert + Vorausrechnung des Modells
  In 1/2 wird die Modellreferenz auf c_map_ref_max (CAL 0x15740) begrenzt.
  Bei HFM-Fehler (lv_err_maf) rechnet die DME mit dem Modelldruck (bei Aufladung ZU MAGER): Ladedruckschutz noetig.
  Bei erkannter Pulsation gilt das Groessere aus Messwert und Modell.
Schubumluftventil (kein Abblasventil ins Freie). Pruefsummen/Signatur korrigiert der Flasher. NUR IM EMULATOR GEPRUEFT.
"""
import hashlib, os, struct, sys
CODE_AT = 0x6F2A0
CODE = bytes.fromhex("3d40ffe5892a57432c0900014182000c2c090002408200a0896a57102c0b000040820094896dc2ba2c0b000040820088a18db2be2c0c00004182007c896dbf0a2c0b0000418200247d6321d6556baafea14db3547d6a58507c0c58004080004c7d6c5b78480000442c0900024082003ca16dc988a14db2ec7d6359d6556baafe7d4351d6554aaafe7d6a58507d8c5a154080000839800000280cffff4081000c39800000618cffff2c0c0000418200084bfff6484bfff62ca18db2f23d40ffe5892a57432c0900014182000c2c0900024082003c896a57102c0b000040820030a16a5740a12db3567d6b49d6556baafea12db3547d69585140800008396000007c0c5840408100087d6c5b78280c7fff4081000839807fff4e800020")
HOOKS = [  # (Adresse, alt, neu)
    (0x2D144, 0x4804183C, 0x4804215C),   # Einspritzlast (haengt vor MAP_LOAD)
    (0x2D398, 0xA98DB2F2, 0x48041FC1),   # Modellreferenz begrenzen
    (0x2C6C8, 0x556B0BFC, 0x556B043E),   # Mittelwert: durch ctr statt 2*ctr
    (0x2C6F0, 0x556B0BFC, 0x556B043E),
]
CURVE = bytes.fromhex("000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000320064009800c700ed010e013001530173019601b801db01ff02220246026b029002b702df0304032b0352037b03a603d003fe04290457048804b704e80519054d058205b505e8061a064e068506ba06f50730076b07ac07e7082b086d08b108f6093a098509d30a1e0a6d0aba0b0f0b640bb50c0b0c5f0cba0d160d6d0dc80e270e850ee40f410fa61009106a10d21136119f1211127e12f7136a13e7146714e0156615e6167317001789181918a9194019da1a6f1b101bb41c4f1cf71d991e441ef11f9d2051210021bb227a233523f924b825862656272027f628c429a22a822b5c2c422d322e162f092ff630f231f332ea33f134f136023716382639483a603b8d3cbe3de73f234054419942e64426457d46ca482d49974af44c694de54f5350db525253e3557a570258a45a385bef5daf5f5e612b62ec64c966ad68806a736c516e50705772497460768a789e7ad37cf67f3f819383d1863588808af48d7b8feb9287950a97bc9a799d1e9ff1a2aca596a88bab65ae71b161b483b7b2bac2be08c158c48bc7f2cb3aceb5d240d5a8d947dcc4e07a")
STOCK_CURVE_SHA = "f5ecdbfd0f9bfe7414c3e6d5d3d098ef7bc80eae1ce2dbd37ab4a49ed83c73b5"
NEED = [(0x2D15C, 0x63FF4000)]                                  # LOADEXT; MAP_LOAD wird ueber 0x2D144 geprueft
CURVE_AT, DIAG_AT, CONF_AT = 0xB7F0, 0x5AE8, 0x15743
DIAG_STOCK, DIAG_NEW = 24000, 1800 * 32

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
    base = {0x1D000: 0, 0x100000: 0x40000}.get(len(cal))
    if base is None:
        sys.exit("Zweite Datei ist weder CAL-Teil noch 1-MB-Flash.")
    w = lambda a: struct.unpack(">I", mpc[a:a + 4])[0]
    for a, v in NEED:
        if w(a) != v:
            sys.exit("Voraussetzung fehlt bei 0x%05X: erst LOAD_SOURCE, LOADEXT und MAP_LOAD anwenden." % a)
    for a, old, new in HOOKS:
        if w(a) != old:
            sys.exit("Originalbytes bei 0x%05X passen nicht (schon gepatcht?)." % a)
    if mpc[CODE_AT:CODE_AT + len(CODE)] != b"\xff" * len(CODE):
        sys.exit("Code-Zielbereich ist nicht leer.")
    if cal[base + CONF_AT] != 0xFF:
        sys.exit("CAL-Zielbereich 0x15743 ist nicht leer.")
    mpc[CODE_AT:CODE_AT + len(CODE)] = CODE
    for a, old, new in HOOKS:
        mpc[a:a + 4] = struct.pack(">I", new)
    cal[base + CURVE_AT:base + CURVE_AT + 512] = CURVE
    cal[base + DIAG_AT:base + DIAG_AT + 2] = struct.pack(">H", DIAG_NEW)
    cal[base + CONF_AT] = 0
    with open(mpc_out, "xb") as f:
        f.write(mpc)
    with open(cal_out, "xb") as f:
        f.write(cal)
    print("OK: geschrieben", mpc_out, "und", cal_out)

if __name__ == "__main__":
    main()
