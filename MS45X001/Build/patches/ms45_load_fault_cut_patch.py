#!/usr/bin/env python3
"""MS45.1 457LO02S - Schubschnitt bei Ausfall des Lastsensors (HFM oder MAP). Author: Daniel_F.

Voraussetzung: LOAD_SOURCE, LOADEXT, MAP_LOAD. Vertraegt sich mit HFM RS4, Boost, ZAB, LPG, LC/NLS, MAP_MON (Reihenfolge beliebig).
Aufruf: python3 ms45_load_fault_cut_patch.py MPC.bin Flash.bin MPC_neu.bin Flash_neu.bin   (Flash = 1 MB)

Wirkt nur, wenn die Einspritzlast aus dem Messwert kommt (c_hfm_inj_conf bzw. c_map_inj_conf = 1/2)
UND der Lastsensor ausgefallen ist (lv_err_maf, MAP ungueltig bzw. HFM-Signal 0). Ohne Messwert rechnet die DME
dann mit hoechstens Saugmotor-Last, unter Ladedruck viel zu mager.
  CAL 0x15750 c_flt_cut_conf   1 aktiv (Auslieferung), 0 aus
  CAL 0x15752 c_tps_flt_cut    15 Grad Drosselklappe (u16, 137,096 je Grad)
  CAL 0x15754 n_max bei Fehler, Drosselklappe ueber der Schwelle   2000 1/min
  CAL 0x15756 n_max bei Fehler, Drosselklappe darunter             3000 1/min
Ueber der Grenze wird die Momentengrenze des Drehzahlbegrenzers auf 0 gesetzt (wie dessen harter Schnitt).
Unter der Grenze kommt das Moment mit der Serien-Rampe zurueck.
Ein plausibel haengender Sensor wird NICHT erkannt. Kein eigener Fehlerspeichereintrag.
Pruefsummen/Signatur korrigiert der Flasher. NUR IM EMULATOR GEPRUEFT.
"""
import os, struct, sys

HOOK, OLD = 0x52E00, 0xB3EDCAB4
CODE_AT, CAL_AT = 0xE5000, 0x55750          # Dateipositionen im 1-MB-Flash (CPU 0xFFFE5000, CAL 0x15750)
NEW = 0x48000001 | ((0xFFFE5000 - HOOK) & 0x03FFFFFC)
CODE = bytes.fromhex("3d40ffe5896a57502c0b000140820084896a57102c0b0001418100784182000c898a574348000008898a57422c0c0001418000602c0c000241810058898dc2ba2c0c0000408200202c0b00004182000c898ddf1c48000008a18db2c02c0c000040820030a16a5756a18db70aa14a57527c0c50004081000c3d40ffe5a16a5754a18db4147c0c5800408100083be00000b3edcab44e800020")
CAL = bytes.fromhex("01ff080807d00bb8")

def main():
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    mpc_in, ext_in, mpc_out, ext_out = sys.argv[1:]
    for p in (mpc_out, ext_out):
        if os.path.exists(p):
            sys.exit("Zieldatei existiert schon: " + p)
    if os.path.abspath(mpc_out) == os.path.abspath(ext_out):
        sys.exit("Die beiden Zieldateien muessen verschieden heissen.")
    mpc = bytearray(open(mpc_in, "rb").read())
    ext = bytearray(open(ext_in, "rb").read())
    if len(mpc) != 0x70000:
        sys.exit("MPC-Datei hat nicht 448 kB.")
    if len(ext) != 0x100000:
        sys.exit("Zweite Datei muss der ganze externe Flash sein (1 MB).")
    w = lambda a: struct.unpack(">I", mpc[a:a + 4])[0]
    mapload = (0x4804262D, 0x48000001 | ((0xFFFE40C4 - 0x2D13C) & 0x03FFFFFC))      # MAP_LOAD bzw. MAP_MON davor
    if w(0x2D15C) != 0x63FF4000 or w(0x2D13C) not in mapload:
        sys.exit("Voraussetzung fehlt: erst LOAD_SOURCE, LOADEXT und MAP_LOAD anwenden.")
    if w(HOOK) != OLD:
        sys.exit("Originalbytes bei 0x52E00 passen nicht (schon gepatcht?).")
    for at, data in ((CODE_AT, CODE), (CAL_AT, CAL)):
        if ext[at:at + len(data)] != b"\xff" * len(data):
            sys.exit("Zielbereich bei 0x%05X ist nicht leer." % at)
    mpc[HOOK:HOOK + 4] = struct.pack(">I", NEW)
    ext[CODE_AT:CODE_AT + len(CODE)] = CODE
    ext[CAL_AT:CAL_AT + len(CAL)] = CAL
    with open(mpc_out, "xb") as f:
        f.write(mpc)
    with open(ext_out, "xb") as f:
        f.write(ext)
    print("OK: geschrieben", mpc_out, "und", ext_out)

if __name__ == "__main__":
    main()
