#!/usr/bin/env python3
"""MS45X001 - baut die flashbaren Dateien Standard und Extended. Author: Daniel_F.
Aufruf: python3 ms45x001_build.py MPC.bin FLASH.bin AUSGABEORDNER [TUNE1.bin TUNE2.bin ...]
MPC.bin   448 kB Serie (457LO02S)
FLASH.bin 1 MB externer Flash Serie
TUNEn.bin optionale Serien-Tunes (116 kB) weiterer Motorvarianten mit DEMSELBEN Programmstand
Die Patch-Skripte ms45_*_patch.py muessen im Ordner 'patches' neben diesem Skript liegen.
Die Pruefsummen der Ueberwachung setzt dieses Skript; CRC/Signatur korrigiert der Flasher. NUR IM EMULATOR GEPRUEFT."""
import hashlib, os, shutil, struct, subprocess, sys, tempfile
CORE = {'S': bytes.fromhex("9421ffa0900100089061000c9081001090a1001490c1001890e1001c9101002091210024914100289161002c918100307c0802a6900100347c000026900100387c0902a69001003c7c0102a690010040480002192c030000418200083be00000800100407c0103a68001003c7c0903a6800100387c0ff120800100347c0803a68061000c8081001080a1001480c1001880e1001c8101002081210024814100288161002c81810030800100083821006048000004b3edcab44e8000203d60ffe5896b61002f8b00018962c9c8409e0008396000004bfdae583d20ffe5892961002f8900018922c9c8409e000839200000480690e03d80ffe5898c61002f8c0001409e000c3c60ffe538636080480265543d80ffe5898c61002f8c0001409e000c3c60ffe538636000480265383d80ffe5898c61002f8c000138601fd04c9e00203c60fffe386376344e8000203d80ffe5898c61002f8c000138601fe44c9e00203c60fffe3863763c4e8000203d80ffe5898c61002f8c0001386031284c9e00203c60fffe386376444e80002041810014898dbf1a2f8c0000419e000848068b0048068ad83d60ffe5896b61012f8b0001898dbe2b409e000c896dbe567d8c5b78480650503d60ffe5896b61012f8b0001409e000c39600000996dbe2b38adc53448065c9c3d60ffe5896b61022f8b0001394a37f8409e000c3d40ffe5394a620048029d743d40ffe5894a61022f8a0001419e000c556b0bfc480454b4556b043e480454ac3d40ffe5894a61022f8a0001419e000c556b0bfc480454bc556b043e480454b43d40ffe5894a61022f8a0001419e000ca142daf848068a603d40ffe5a14a610448068a543d20ffe461294a2589290000386000012c0900004c8200203d40fffe3900000838600000394a762c7d0903a63d09ffe588e864007d0950ae7c0740004182000838600001392900014200ffe42c030000408203449421ffb03d20ffe5be2100143c80ffe53ca0ffe5612957006084552060a55a008ac900003cc0ffe5894902008a2900108b09fe00892400008a45000060c65a013d00ffe58a66000061085a085652063e8a880000225200025631063e8aa800017e5291108b280012223100028b48fbfb3ce0ffe58ae802f85673063e3d00ffe460e761007e31891061081561227300025694063e890800007e7399108b670000229400028b8700017e5200d038e7f9217e3100d056b5063e7d29c37888e700007e94a1103c60ffe522b500027e528b787e7300d056f7063e7d29cb7860635a247eb5a9107e73937822f700027e9400d05508063e7d29d3788ba300007ef7b9107e949b78210800057eb500d054e7063e7d29db788bc300027d0841107eb5a37820e700027ef700d07d29e3788be300057ce739107ef7ab787d0800d07d29eb78898300067d08bb787ce700d07d29f37888030ae07ce743787d29fb783d00ffe589630ae861086b0038630de07d296378886300007d290378890800007d4ab3787d295b78210800027d291b78554a063e7d0841105529063e214a00037d4a511021290001892400007d0800d07d083b787d4a00d07c6319102c0900017d4a43787c6300d07c635378546315ba40a20070892500002c09000041820010892600002c090000418200543d20ffe561295a08892900002c090000418200183d20ffe561295a09892900002c0900004182002c3d20ffe561295a1a892900002c0900004182001c3d20ffe561295a21892900002c09000040820008606300403d20ffe561296b00892900002c0900004182001c3d20ffe561296101892900002c09000140a20008606300803d20ffe561295603892900002c09000140a200303d20ffe5612956008929000028090016418100183d20ffe56129560c812900002c09000040820008606301003d20ffe561295a2a892900002c09000140a200503d20ffe561295d00892900002c0900004082003c3d20ffe53d40ffe5614a5a0861295a0089290000394a0012890affee894a00007d2943787d2953785529063e2c09000041820008606308003d20003f6129f780b0690000706300ff4182001c3d20003f6129cc04a1290000212905dc7c6319107c6300d0ba210014382100504e8000203d20003f6129f780b0690000706300ff4d8200203d20003f6129cc04a1290000212905dc7c6319107c6300d04e8000204d53343558315332ffe56108ffe44e1affe4227fffe489ccfffe764cffe450c48080808080800000"),
        'E': bytes.fromhex("9421ffa0900100089061000c9081001090a1001490c1001890e1001c9101002091210024914100289161002c918100307c0802a6900100347c000026900100387c0902a69001003c7c0102a690010040480002112c030000418200083be00000800100407c0103a68001003c7c0903a6800100387c0ff120800100347c0803a68061000c8081001080a1001480c1001880e1001c8101002081210024814100288161002c8181003080010008382100604bffdf503d60ffe5896b61002f8b00018962c9c8409e0008396000004bfdae603d20ffe5892961002f8900018922c9c8409e000839200000480690e83d80ffe5898c61002f8c0001409e000c3c60ffe5386360804802655c3d80ffe5898c61002f8c0001409e000c3c60ffe538636000480265403d80ffe5898c61002f8c000138601fd04c9e00203c60fffe3863780c4e8000203d80ffe5898c61002f8c000138601fe44c9e00203c60fffe386378144e8000203d80ffe5898c61002f8c0001386031284c9e00203c60fffe3863781c4e80002041810014898dbf1a2f8c0000419e000848068b0848068ae03d60ffe5896b61012f8b0001898dbe2b409e000c896dbe567d8c5b78480650583d60ffe5896b61012f8b0001409e000c39600000996dbe2b38adc53448065ca43d60ffe5896b61022f8b0001394a37f8409e000c3d40ffe5394a620048029d7c3d40ffe5894a61022f8a0001419e000c556b0bfc480454bc556b043e480454b43d40ffe5894a61022f8a0001419e000c556b0bfc480454c4556b043e480454bc3d40ffe5894a61022f8a0001419e000ca142daf848068a683d40ffe5a14a610448068a5c3d20ffe461294a2589290000386000012c0900004c8200203d00fffe38e0000839400000390878047ce903a63ceaffe588c764007cea40ae7c0638004182000839200001394a00014200ffe42c0900004082050c9421ffb03d20ffe5be2100143c80ffe53ca0ffe5612957006084552060a55a008ac900003cc0ffe5894902003d00ffe58a2900108b09fe00892400008a45000061085a0860c65a018a6600005652063e8a8800008aa800018b2800128b48fbfb8ae802f83d00ffe461081561225200025631063e88e800007e5291103d00ffe5223100025673063e610861007e3189105694063e227300028b6800007e7399108b880001229400023908f9217e5200d07e3100d056b5063e890800007e94a1107e528b7822b500027e7300d056f7063e7d29c3787eb5a9103c60ffe522f700027e7393787e9400d054e7063e7d29cb7860635a247ef7b9107e949b7820e700057eb500d05508063e7d29d3788ba300007ce739107eb5a378210800027ef700d07d29db788bc300027d0841107ef7ab787ce700d07d29e378898300057ce7bb787d0800d07d29eb788be300067d083b787d29f3783ce0ffe588030ae060e76b0089630ae87d29637838630de0886300007d29fb7888e700007d29037820e700027d4ab3787d295b787ce73910554a063e7d291b78214a00037ce700d05529063e7ce743787d08411021290001892400007d0800d07d4a51102c0900017d083b787d4a00d07d4a4378554a15ba40a20070892500002c09000041820010892600002c090000418200543d20ffe561295a08892900002c090000418200183d20ffe561295a09892900002c0900004182002c3d20ffe561295a1a892900002c0900004182001c3d20ffe561295a21892900002c09000040820008614a00403d20ffe561296b00892900002c0900004182001c3d20ffe561296101892900002c09000140a20008614a00803d20ffe561295603892900002c09000140a200303d20ffe5612956008929000028090016418100183d20ffe56129560c812900002c09000040820008614a01003d20ffe561295a2a892900002c09000140a200503d20ffe561295d00892900002c0900004082003c3d20ffe53d00ffe561085a0861295a00892900003908001288e8ffee890800007d293b787d2943785529063e2c09000041820008614a08003d20ffe53ce0ffe53d00ffe5612957106108574360e75742888900008807000088680000896900f08987000088a800008be8000d54a5063e88c900f020a5000288e90150558c063e890904f0392909f2892900007ca5291054c6063e218c00027fdef11054e7063e20c600027cc631107ca500d020e700027fde00d05508063e7d29fb787ce739107ca5f378210800027cc600d05529063e7d0841107cc62b787ce700d0212900017ce733787d0800d07d2949107d083b787d2900d07d2943787d2900d05529077a7d2953783d40ffe5614a5760890a00002808000140810014894a00002c0a00ff41820008612900042f8000002c0b0000419e001c2a84000140b600242e8300004096001c4082002c480000602e830000419600102e84000041b600d861290200418200482804000140a2009041be00943d40ffe5614a5750894a00002c0a00014182000861290010280b000240a2001c3d40ffe5614a5c00894a00002c0a00004082000861290400712300ff3d40003f614af780b12a000041820034712900bd418200143d20003f6129f6603940ffa5994900003d20003f6129cc04a1290000212905dc7c6319107c6300d0ba210014382100504e8000202c04000041a2000c612900084bffff6c2c03000040820008612900083d40ffe5614a6102894a00002c0a000141a2ff4c612900204bffff4440a2ffe44bffff74712300ff3d40003f614af780b12a00004d820020712900bd418200143d20003f6129f6603940ffa5994900003d20003f6129cc04a1290000212905dc7c6319107c6300d04e8000204d53343558314532ffe56108ffe44e1affe4227fffe489ccfffe7824ffe450c48080808080800000")}
SYM = {'S': {'amt_at': 4294865316, 'amt_var': 4294865348, 'd_amp': 4294866492, 'd_pv': 4294866484, 'd_tia': 4294866500, 'd_tiav': 4294866508, 'guard': 4294864896, 'guard_check': 4294865512, 'guard_next': 4294865076, 'hfm_avg1': 4294865412, 'hfm_avg2': 4294865444, 'hfm_curve': 4294865380, 'hfm_diag': 4294865476, 'isa_amp': 4294865228, 'isa_init': 4294865084, 'isa_map_at': 4294865140, 'isa_map_mt': 4294865168, 'isa_pv': 4294865196, 'isa_run': 4294865112, 'isa_tia': 4294865260, 'maf_diag': 4294865292, 'magic.0': 4294866476}, 'E': {'amt_at': 4294865308, 'amt_var': 4294865340, 'd_amp': 4294866964, 'd_pv': 4294866956, 'd_tia': 4294866972, 'd_tiav': 4294866980, 'guard': 4294864896, 'guard_check': 4294865504, 'guard_next': 4294856704, 'hfm_avg1': 4294865404, 'hfm_avg2': 4294865436, 'hfm_curve': 4294865372, 'hfm_diag': 4294865468, 'isa_amp': 4294865220, 'isa_init': 4294865076, 'isa_map_at': 4294865132, 'isa_map_mt': 4294865160, 'isa_pv': 4294865188, 'isa_run': 4294865104, 'isa_tia': 4294865252, 'maf_diag': 4294865284, 'magic.0': 4294866948}}
CORE_AT = 0xFFFE7000
CHAIN = {'S': "load_source zab_beg lpg_adaption lpg_ignition lpg_vanos_full lpg_vanos_part lcnls flex_fuel flex_ignition flex_sensor zwischengas mil_knk m3_tacho ls_variant",
         'E': "load_source loadext axis_ext map_load hfm_rs4 load_fault_cut fuel_press_map boost zab_beg lpg_adaption lpg_ignition lpg_vanos_full lpg_vanos_part lcnls map_mon flex_fuel flex_ignition flex_sensor zwischengas mil_knk m3_tacho ls_variant"}
NAME = {'S': "Standard", 'E': "Extended"}
PV_NEW = (0, 2.30, 4.29, 4.34, 4.34, 4.34)
NEW = {
'mt': """8.80 8.62 7.48 5.95 5.10 4.41 4.20 4.03
8.82 8.63 7.48 5.95 5.10 4.41 4.20 4.03
8.87 8.68 7.50 5.95 5.10 4.41 4.20 4.03
9.01 8.77 7.54 5.95 5.10 4.41 4.20 4.03
9.17 8.89 7.60 5.99 5.10 4.41 4.20 4.03
9.20 8.95 7.63 6.02 5.10 4.41 4.20 4.03
9.27 9.05 7.68 6.04 5.10 4.41 4.20 4.03
9.33 9.15 7.72 6.06 5.10 4.41 4.20 4.03""",
'at': """9.06 8.79 7.84 6.60 5.46 4.63 4.30 4.03
9.08 8.81 7.84 6.60 5.46 4.63 4.30 4.03
9.14 8.85 7.87 6.60 5.46 4.63 4.30 4.03
9.21 8.95 7.91 6.60 5.46 4.63 4.30 4.03
9.27 9.07 7.96 6.62 5.46 4.63 4.30 4.03
9.30 9.13 7.99 6.65 5.46 4.63 4.30 4.03
9.37 9.19 8.04 6.66 5.46 4.63 4.30 4.03
9.43 9.23 8.08 6.68 5.46 4.63 4.30 4.03""",
}
HERE = os.path.dirname(os.path.abspath(__file__))
PATCHES = os.path.join(HERE, "patches")
CAL, TUNE = 0x40000, 0x1D000

def die(msg):
    sys.exit("ABBRUCH: " + msg)

def br(src, dst, link=False):
    d = (dst - src) & 0xFFFFFFFF
    s = d - (1 << 32) if d & 0x80000000 else d
    assert -0x2000000 <= s < 0x2000000 and not s & 3
    return struct.pack(">I", 0x48000000 | (s & 0x03FFFFFC) | int(link))

def hook(img, off, old, addr, target, link=False):
    if img[off:off + 4] != bytes.fromhex(old):
        die("Originalbytes bei 0x%X passen nicht (%s)" % (addr, img[off:off + 4].hex()))
    img[off:off + 4] = br(addr, target, link)

def chain(v, mpc, fl, tmp):
    m, f = os.path.join(tmp, "m0"), os.path.join(tmp, "f0")
    open(m, "wb").write(mpc); open(f, "wb").write(fl)
    for i, n in enumerate(CHAIN[v].split(), 1):
        script = os.path.join(PATCHES, "ms45_%s.py" % n if n == "axis_ext" else "ms45_%s_patch.py" % n)
        m2, f2 = os.path.join(tmp, "m%d" % i), os.path.join(tmp, "f%d" % i)
        args = [f, f2] if n == "axis_ext" else [m, f, f2] if n in ("lpg_vanos_full", "lpg_vanos_part") else [m, f, m2, f2]
        r = subprocess.run([sys.executable, script] + args, capture_output=True, text=True)
        if r.returncode:
            die("%s (%s): %s%s" % (n, NAME[v], r.stdout, r.stderr))
        f = f2
        if n not in ("axis_ext", "lpg_vanos_full", "lpg_vanos_part"):
            m = m2
    return bytearray(open(m, "rb").read()), bytearray(open(f, "rb").read())

def core(v, mpc0, fl0, mpc, fl):
    s = SYM[v]
    code, off = CORE[v], CORE_AT - 0xFFF00000
    if fl[off:off + 0x1000] != b"\xff" * 0x1000:
        die("Zielbereich 0xE7000 nicht leer")
    fl[off:off + len(code)] = code
    c = lambda a: CAL + a
    if fl[c(0x16000):c(0x16408)] != b"\xff" * 0x408:
        die("CAL-Bereich 0x16000 nicht leer")
    # ---- switches, all off ----
    for a in (0x16100, 0x16101, 0x16102, 0x15700, 0x15900):
        fl[c(a)] = 0
    fl[c(0x16104):c(0x16106)] = struct.pack(">H", 1800 * 32)
    for g, a in (("mt", 0x16000), ("at", 0x16080)):
        fl[c(a):c(a) + 128] = struct.pack(">64H", *[round(float(x) * 65536 / 100) for x in NEW[g].split()])
    fl[c(0x16108):c(0x16114)] = struct.pack(">6H", *[round(x * 65536 / 100) for x in PV_NEW])
    fl[c(0x16400):c(0x16408)] = b"MS45X1" + v.encode() + b"2"
    # ---- idle actuator switch ----
    hook(fl, 0xC1F28, "8962c9c8", 0xFFFC1F28, s["isa_init"])
    hook(mpc, 0x501CC, "8922c9c8", 0x501CC, s["isa_run"])
    for a, name in ((0x634FC, "isa_map_at"), (0x63510, "isa_map_mt"), (0x6352C, "isa_pv"), (0x63518, "isa_amp")):
        old = mpc[a:a + 4].hex()
        if mpc[a:a + 4] != mpc0[a:a + 4]:
            die("0x%X schon veraendert" % a)
        hook(mpc, a, old, a, s[name], True)
    hook(fl, 0xB4C9C, "38603128", 0xFFFB4C9C, s["isa_tia"], True)
    hook(mpc, 0x4FC74, "40810028", 0x4FC74, s["maf_diag"])
    # ---- AMT torque request priority ----
    hook(mpc, 0x4C20C, "898dbe2b", 0x4C20C, s["amt_at"])
    hook(mpc, 0x4CE78, "38adc534", 0x4CE78, s["amt_var"])
    # ---- switchable air mass meter (Extended) ----
    if v == 'E':
        # the old script overwrote the stock curve 8 bytes off and the start of the next table: undo
        curve = fl[c(0xB7F0):c(0xB9F0)]
        fl[c(0xB7E0):c(0xBA00)] = fl0[c(0xB7E0):c(0xBA00)]
        fl[c(0x16200):c(0x16400)] = curve
        fl[c(0x5AE8):c(0x5AEA)] = fl0[c(0x5AE8):c(0x5AEA)]
        for a, name in ((0x2C6C8, "hfm_avg1"), (0x2C6F0, "hfm_avg2")):
            mpc[a:a + 4] = mpc0[a:a + 4]
            hook(mpc, a, "556b0bfc", a, s[name])
        hook(mpc, 0x10F70, "394a37f8", 0x10F70, s["hfm_curve"])
        hook(mpc, 0x4FCB4, "a142daf8", 0x4FCB4, s["hfm_diag"])
    # ---- guard at the torque limiter ----
    want = br(0x52E00, 0xFFFE5000, True) if v == 'E' else mpc0[0x52E00:0x52E04]
    if mpc[0x52E00:0x52E04] != want:
        die("Begrenzerstelle 0x52E00 unerwartet")
    mpc[0x52E00:0x52E04] = br(0x52E00, s["guard"], True)

def monitor_sums(mpc, fl):
    """Rechnet die zwei Pruefsummen der Ueberwachung neu (ROM-Test Ebene 2). Der Flasher tut das nicht.
    Codesumme 0xFFF60600, Kalibrierungssumme CAL 0x57DC (Tune): 64 Bit ueber 32-Bit-Worte."""
    def total(*parts):
        t = 0x0123456789ABCDEF
        for d in parts:
            t = (t + sum(struct.unpack(">%dI" % (len(d) // 4), d))) & 0xFFFFFFFFFFFFFFFF
        return struct.pack(">Q", t)
    if fl[0x60608:0x60628] != struct.pack(">8I", 0xBAE8, 0xF5F8, 0xFFF60630, 0xFFF68C2C, 0x140, 0x2D4, 0xFFE40240, 0xFFE407C8):
        die("Bereichstabelle der Ueberwachung unerwartet")
    fl[0x60600:0x60608] = total(bytes(mpc[0xBAE8:0xF5F8]), bytes(fl[0x60630:0x68C2C]), bytes(mpc[0x140:0x2D4]))
    fl[CAL + 0x57DC:CAL + 0x57E4] = total(bytes(fl[CAL + 0x240:CAL + 0x7C8]))

def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    mpc0, fl0 = open(sys.argv[1], "rb").read(), open(sys.argv[2], "rb").read()
    out, tunes = sys.argv[3], sys.argv[4:]
    if len(mpc0) != 0x70000 or len(fl0) != 0x100000:
        die("erwartet MPC 448 kB und externen Flash 1 MB")
    if os.path.exists(out):
        die("Ausgabeordner existiert schon: " + out)
    variants = [("Basis", fl0[CAL:CAL + TUNE])]
    for t in tunes:
        d = open(t, "rb").read()
        if len(d) != TUNE:
            die(t + " ist kein 116-kB-Tune")
        variants.append((os.path.basename(t).split(".")[0], d))
    sums = []
    for v in "SE":
        prog = None
        for vname, tune in variants:
            if tune[0x4A25] != 0:
                die(vname + ": lc_var_bn2000 = 1, die Patches brauchen diesen RAM. Variante nicht baubar.")
            base = fl0[:CAL] + tune + fl0[CAL + TUNE:]
            with tempfile.TemporaryDirectory() as tmp:
                mpc, fl = chain(v, mpc0, base, tmp)
            core(v, mpc0, base, mpc, fl)
            monitor_sums(mpc, fl)
            sig = (bytes(mpc), bytes(fl[:CAL] + fl[CAL + TUNE:]))
            d = os.path.join(out, NAME[v])
            os.makedirs(d, exist_ok=True)
            if prog is None:
                prog = sig
                for fn, data in (("MPC", mpc), ("Flash", fl)):
                    p = os.path.join(d, "MS45X001_%s_%s.bin" % (NAME[v], fn))
                    open(p, "xb").write(data); sums.append((p, data))
            elif sig != prog:
                die(vname + ": Programm weicht von der Basis ab")
            if vname == "Basis" and any(x == tune for n, x in variants[1:]):
                continue
            p = os.path.join(d, "MS45X001_%s_Tune_%s.bin" % (NAME[v], vname))
            data = bytes(fl[CAL:CAL + TUNE])
            open(p, "xb").write(data); sums.append((p, data))
    with open(os.path.join(out, "SHA256SUMS.txt"), "w") as f:
        for p, data in sums:
            f.write("%s  %s\n" % (hashlib.sha256(data).hexdigest(), os.path.relpath(p, out).replace(os.sep, "/")))
    for p, _ in sums:
        print("geschrieben", p)

if __name__ == "__main__":
    main()
