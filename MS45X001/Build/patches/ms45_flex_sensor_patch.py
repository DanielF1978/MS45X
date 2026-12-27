#!/usr/bin/env python3
"""MS45.1 457LO02S - Flex Fuel: Sensorart umschaltbar. Author: Daniel_F.
CAL 0x15D00 c_conf_ff: 0 = aus (Auslieferung), 1 = Sensor 0-5 V am ADC-Eingang c_ff_ch (wie bisher),
2 = Frequenzsensor 50-150 Hz an X60003-19 (BSD-Pin).
Nur bei 2: Generator- und Oelsensor-BSD aus, TPU-Funktion 11 beim Start im DPTRAM geaendert, die Frequenz
speist die vorhandene Flex-Logik (Fehler: kein Signal = P0178, verschmutzt/ausserhalb = P0179).
Setzt ms45_flex_fuel_patch.py und ms45_flex_ignition_patch.py voraus.
RAM 0x3FF880-0x3FF895 (nur bei lc_var_bn2000 = 0). Pruefsummen/Signatur korrigiert der Flasher.

Aufruf: python3 ms45_flex_sensor_patch.py MPC.bin Flash.bin MPC_neu.bin Flash_neu.bin [--pw-low]
--pw-low: Kraftstofftemperatur (nur Log) aus der Low- statt der High-Zeit.
Nur im Emulator geprueft, nicht am Steuergeraet.
"""
import os, sys
CODE = bytes.fromhex("4800001848000048480000684800007848000090480000a89421ffe07c0802a69001002448055e0b906100089081000c48000215806100088081000c800100247c0803a6382100204e8000209421ffe07c0802a69001002448000341800100247c0803a638210020a09cffea4e800020889cffe42c0400004d820020388000014e8000203d60ffe5896b5d002f8b0002396000014c9e0020396000004e8000203d60ffe5896b5d002f8b0002896295754c9e0020396000004e8000203c60fff588635d002f830002409e00143c60b34c6063feff3c80003090642d643c6000304e800020000000003c600030606445663cc0003fa084000839000001a0a3456660c3f88aa0c3000888e3000ab0830008280700009903000a4d8200207c86205038c4fb1e54c6043e280613884181004c5487043e7c053840408000403d00017d7d25385054a6103a3ca0ffff610a7840890598e47caa3b965529103a280705beb0a3fff6b123fff8b0c3fffa4181001c38800002480000c0a083000438840001b08300044e8000203884ea4c5484043e2804f0994180009c280800004182000c60c4000048000008388900002804032041800080280415e1408000782c053a9838c03a984180000c60c500004800000438c013882c0513881c84101d4181000c60c50000480000043cc068db38840eb860c68bad3c84ffc17c84309654860ffe5484a33e7c84321438a5ec783884fe70b0a3fffcb083fffe3880000198830000a083000238840001b08300024800000c388000039883000038800000988300014e8000207c0802a69421ffe0900100243c60ffe59381001093a1001493c1001888635d0028030002408201143c60003f607ef88b807ea895809ea89d80bea8a180dea8a57c831b787c632b787c6333794182001038600005987effff480000e0887e000a280300004182004c887e0000386300015464063e28040015987e0000418000bc3ba00000386000049bbe000038800000987effffa07e000538630001b07e00053c60ffff38a398e8386000164800002038600001987e000a3c60ffff38a398e838600016388000003ba000004801f1133c600001607cf110387c02387c6903a6386000163880000b38a0000138c000014e8004213c60003038802710b083456460634564b3a3000238800000b3a3000a387c05b47c6903a6386000164e800421638308287c6903a638600016388000019bbe00094e80042183c1001883a100148381001080010024382100207c0803a64e8000203c80ffe588845d00280400024c8200203c60003f6064f88688a4000454a3063c28030002386003ff4d82002028050001386000004c8200203c60ffe560635d00a0a30002a0630004a08400007c6518507c6321d63c80d1b738631388608417597c63201654639b7e7c632a144e800020")
CODE_AT, CFG_AT = 0xE9800, 0xE4     # Dateiposition im 1-MB-Flash; CFG: Byte cfg_pw_low

def br(von, nach, link=True):
    return (0x48000000 | ((nach - von) & 0x03FFFFFC) | int(link)).to_bytes(4, "big")

def stub(n):
    return 0xFFF00000 + CODE_AT + 4 * n

def hooks():
    """(Datei, Position, alt, neu, Zweck)"""
    h = [("mpc", 0x55D30, br(0x55D30, 0x55E08), br(0x55D30, stub(0)), "10-ms-Task"),
         ("ext", 0xE6570, "a09cffea", br(0xFFFE6570, stub(1)), "Flex: ADC-Wert"),
         ("ext", 0xE6310, "889cffe4", br(0xFFFE6310, stub(2)), "Flex: ein/aus"),
         ("ext", 0xB829C, "39600001", br(0xFFFB829C, stub(3)), "Generator-Teilnehmer"),
         ("ext", 0xB827C, "89629575", br(0xFFFB827C, stub(4)), "Oelsensor 1"),
         ("ext", 0xC9DE0, "89629575", br(0xFFFC9DE0, stub(4)), "Oelsensor 2"),
         ("ext", 0x735AC, "3c600030", br(0xFFF735AC, stub(5)), "TPU-Lader"),
         # "== 1" -> "!= 0": Flex ist bei 1 und 2 aktiv
         ("ext", 0xE6170, "2c0c0001", "2c0c0000", "Faktor"), ("ext", 0xE6174, "40820034", "41820034", "Faktor"),
         ("ext", 0xE61B8, "2c0c0001", "2c0c0000", "Fehlermeldung"), ("ext", 0xE61BC, "4d820020", "4c820020", "Fehlermeldung"),
         ("ext", 0xE61E4, "2c0c0001", "2c0c0000", "Zusatzeinspritzung"), ("ext", 0xE61E8, "40820054", "41820054", "Zusatzeinspritzung"),
         ("ext", 0xE624C, "2c0c0001", "2c0c0000", "Wandfilm"), ("ext", 0xE6250, "40820040", "41820040", "Wandfilm"),
         ("ext", 0xE9130, "2c0b0001", "2c0b0000", "Zuendung"), ("ext", 0xE9134, "4c820020", "4d820020", "Zuendung")]
    return [(f, a, bytes.fromhex(o) if isinstance(o, str) else o,
             bytes.fromhex(n) if isinstance(n, str) else n, z) for f, a, o, n, z in h]

def patch(mpc, ext, pw_low=False):
    data = {"mpc": bytearray(mpc), "ext": bytearray(ext)}
    for f, a, old, _, z in hooks():
        if data[f][a:a + 4] != old:
            sys.exit("%s 0x%X passt nicht (%s): Flex-Patches fehlen, anderer Stand oder schon gepatcht." % (f, a, z))
    if data["ext"][0xF9B58:0xF9B5C] != bytes.fromhex("b35cfeff"):
        sys.exit("TPU-Mikrocode 0xF9B58 unerwartet.")
    code = bytearray(CODE)
    code[CFG_AT] = 1 if pw_low else 0
    if data["ext"][CODE_AT:CODE_AT + len(code)] != b"\xff" * len(code):
        sys.exit("Zielbereich 0x%X ist nicht leer." % CODE_AT)
    data["ext"][CODE_AT:CODE_AT + len(code)] = code
    for f, a, _, new, _ in hooks():
        data[f][a:a + 4] = new
    return bytes(data["mpc"]), bytes(data["ext"])

def main():
    a = [x for x in sys.argv[1:] if x != "--pw-low"]
    if len(a) != 4:
        sys.exit(__doc__)
    if os.path.exists(a[2]) or os.path.exists(a[3]) or os.path.abspath(a[2]) == os.path.abspath(a[3]):
        sys.exit("Zieldateien muessen neu und verschieden sein.")
    mpc, ext = open(a[0], "rb").read(), open(a[1], "rb").read()
    if len(mpc) != 0x70000 or len(ext) != 0x100000:
        sys.exit("Erwartet: MPC 448 kB und ganzer externer Flash 1 MB.")
    mpc, ext = patch(mpc, ext, "--pw-low" in sys.argv)
    for p, d in ((a[2], mpc), (a[3], ext)):
        with open(p, "xb") as f:
            f.write(d)
    print("OK")

if __name__ == "__main__":
    main()
