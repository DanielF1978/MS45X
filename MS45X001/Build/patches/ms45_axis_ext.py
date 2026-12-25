#!/usr/bin/env python3
"""MS45.1 457LO02S - Lastachsen erweitern (NACH ms45_loadext_patch.py). Author: Daniel_F.

Die Anzahl der Stuetzstellen bleibt gleich: je Achse werden die entbehrlichsten Punkte im Saugbereich
gestrichen und oben neue bis --max angehaengt. Die neuen Spalten erhalten die Werte der bisher letzten
Spalte. WERTE FUER AUFLADUNG SIND DAMIT NOCH NICHT EINGETRAGEN.

Aufruf: python3 ms45_axis_ext.py CAL_oder_Flash.bin CAL_oder_Flash_neu.bin [--max 1000]
Nur die CAL aendert sich. Pruefsummen/Signatur korrigiert der Flasher. Nur im Emulator geprueft.
"""
import argparse, itertools, os, sys

LSB = 2 * 0.021194781          # mg/Hub je Bit (16-Bit-Lastwert nach der Erweiterung)

# Achse, Zweck, Adresse (CAL), Bytes, Stuetzstellen, neue Punkte, Serien-Endwert (unhalbiert),
# Karten: (Name, Adresse, Bytes, Vorzeichen, nx, ny, Lage der Lastachse 0=x 1=y)
AXES = [
    ("ldpm_maf_2", "Zuendwinkel Grundkennfelder", 0x08812, 2, 16, 2, 28309, [
        ("ip_iga_bas_ron_91__n__maf", 0x0B10C, 1, 0, 20, 16, 1),
        ("ip_iga_bas_add_max_ivvt__n__maf", 0x0AE8C, 1, 0, 20, 16, 1),
        ("ip_iga_bas_add_min_ivvt__n__maf", 0x0AFCC, 1, 0, 20, 16, 1),
        ("ip_iga_bas__n__maf", 0x0AD4C, 1, 0, 20, 16, 1),
        ("ip_iga_bas_ron_98__n__maf", 0x0B24C, 1, 0, 20, 16, 1),
    ]),
    ("ldpm_maf_100", "Momentenmodell (iga_ref, tqi_ref)", 0x087D4, 2, 12, 2, 28309, [
        ("ip_iga_ref__n__maf", 0x0B38C, 1, 0, 16, 12, 1),
        ("ip_tqi_ref__n__maf", 0x12690, 2, 0, 16, 12, 1),
    ]),
    ("ldpm_maf_1_lasp", "Lambdasoll", 0x08800, 2, 8, 2, 23591, [
        ("ip_lamb_bas_1", 0x0E950, 2, 0, 8, 8, 1),
        ("ip_lamb_bas_2", 0x0E9D0, 2, 0, 8, 8, 1),
    ]),
    ("ldp_maf__lamb_ref", "Referenz-Lambda", 0x04B24, 1, 6, 1, 101, [
        ("ip_lamb_ref__n__maf", 0x0F0D0, 2, 0, 6, 6, 1),
    ]),
    ("ldpm_maf_iga_max_knk", "Klopf-Zuendwinkelgrenzen", 0x05364, 1, 8, 1, 92, [
        ("ip_iga_bas_max_knk__n__maf", 0x0300F, 1, 0, 8, 8, 1),
        ("ip_iga_ofs_max_knk__n__maf", 0x03373, 1, 0, 8, 8, 1),
    ]),
    ("ldpm_maf_ivvt_2", "Vanos Teillast", 0x088EA, 2, 12, 1, 22647, [
        ("ip_cam_sp_2_ex_pl__n__maf_ivvt", 0x0AA4C, 1, 0, 16, 12, 1),
        ("ip_cam_sp_2_in_pl__n__maf_ivvt", 0x0AB0C, 1, 0, 16, 12, 1),
        ("ip_cam_sp_1_ex_pl__n__maf_ivvt", 0x0A8CC, 1, 0, 16, 12, 1),
        ("ip_cam_sp_1_in_pl__n__maf_ivvt", 0x0A98C, 1, 0, 16, 12, 1),
    ]),
    ("ldpm_maf_teg__teg_stat", "Abgastemperaturmodell", 0x0891C, 2, 8, 1, 33027, [
        ("ip_temp_sp_toil", 0x04455, 1, 0, 8, 8, 0),
        ("ip_temp_sp_tco_ex", 0x04415, 1, 0, 8, 8, 0),
        ("ip_teg_stat_up_1", 0x11180, 2, 0, 8, 8, 0),
        ("ip_teg_wall_stat_up_1", 0x11548, 2, 0, 8, 8, 0),
        ("ip_fac_teg_wall_cor_lamb_sp_up", 0x0DB70, 2, 0, 8, 8, 0),
        ("ip_teg_stat_down_1", 0x11080, 2, 0, 8, 8, 0),
        ("ip_teg_wall_stat_down_1", 0x11448, 2, 0, 8, 8, 0),
        ("ip_teg_cor_vo_up", 0x10F80, 2, 0, 8, 8, 0),
        ("ip_eff_iga_av_teg_cor", 0x0CA60, 2, 0, 8, 8, 0),
        ("ip_teg_cor_eff_iga_up", 0x10F00, 2, 0, 8, 8, 0),
        ("ip_temp_sp_tco", 0x043D5, 1, 0, 8, 8, 0),
        ("ip_teg_wall_cor_eff_iga_up", 0x112C8, 2, 0, 8, 8, 0),
        ("ip_teg_wall_cor_vo_up", 0x11348, 2, 0, 8, 8, 0),
        ("ip_teg_stat_up_2", 0x11200, 2, 0, 8, 8, 0),
        ("ip_teg_wall_stat_up_2", 0x115C8, 2, 0, 8, 8, 0),
        ("ip_teg_stat_down_2", 0x11100, 2, 0, 8, 8, 0),
        ("ip_teg_wall_stat_down_2", 0x114C8, 2, 0, 8, 8, 0),
        ("ip_fac_teg_cor_lamb_sp_up", 0x0DA30, 2, 0, 8, 8, 0),
    ]),
    ("ldpm_maf_teg__vs_teg", "Abgastemperaturmodell (vs)", 0x0892E, 2, 8, 2, 33027, [
        ("ip_teg_wall_cor_vs_up", 0x113C8, 2, 0, 8, 8, 0),
        ("ip_teg_cor_vs_up", 0x11000, 2, 0, 8, 8, 0),
    ]),
    ("ldp_maf_hb__lamb_iga_afl", "Zuendwinkelkorrektur Lambda", 0x04B47, 1, 12, 2, 108, [
        ("ip_lamb_iga_afl__n_32__maf_hb", 0x0EF50, 2, 0, 16, 12, 1),
    ]),
]


def rd(c, a, w, s=False):
    return int.from_bytes(c[a:a + w], "big", signed=bool(s))


def interp(xs, ys, x):
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            return ys[i] + (ys[i + 1] - ys[i]) * (x - xs[i]) / (xs[i + 1] - xs[i])
    return ys[0] if x < xs[0] else ys[-1]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cal_in")
    ap.add_argument("cal_out")
    ap.add_argument("--max", type=float, default=1000, help="neues Achsenende in mg/Hub (750..1350)")
    args = ap.parse_args()
    if not 750 <= args.max <= 1350:
        sys.exit("--max muss zwischen 750 und 1350 mg/Hub liegen (ueber 1389 nicht geprueft).")
    if os.path.exists(args.cal_out):
        sys.exit("Zieldatei existiert schon: " + args.cal_out)
    cal = bytearray(open(args.cal_in, "rb").read())
    if len(cal) in (0x1D000, 0x20000):
        base = 0
    elif len(cal) == 0x100000:
        base = 0x40000
    else:
        sys.exit("Datei ist weder CAL-Teil noch 1-MB-Flash.")
    if rd(cal, base + 0x5B04, 2) >= 17700:
        sys.exit("CAL ist nicht erweitert - zuerst ms45_loadext_patch.py anwenden.")
    src = bytes(cal)
    for name, text, ad, w, n, k, last, maps in AXES:
        step = LSB * (256 if w == 1 else 1)          # 8-Bit-Achsen: Hi-Byte-Format
        a = base + ad
        if rd(src, a - w, w) != n:
            sys.exit("%s: Stuetzstellenzahl passt nicht." % name)
        x = [rd(src, a + i * w, w) for i in range(n)]
        if any(b >= c for b, c in zip(x, x[1:])):
            sys.exit("%s: Achse nicht streng steigend." % name)
        end = x[-1] * step
        if end > 780:          # Serie aller Varianten endet (halbiert gerechnet) bei hoechstens 750 mg
            sys.exit("%s: Achse ist schon verlaengert (%.0f mg). Abbruch." % (name, end))
        new = [round((end + (args.max - end) * j / k) / step) for j in range(1, k + 1)]
        curves = []          # je Karte: Liste der Schnitte laengs der Lastachse (Adressen)
        for m, ma, mw, sg, nx, ny, pos in maps:
            other = ny if pos == 0 else nx
            cuts = []
            for o in range(other):
                idx = [i * ny + o if pos == 0 else o * ny + i for i in range(n)]
                cuts.append([base + ma + j * mw for j in idx])
            vals = [rd(src, base + ma + i * mw, mw, sg) for i in range(nx * ny)]
            rng = (max(vals) - min(vals)) or 1
            curves.append((m, mw, sg, rng, cuts))

        def errors(drop):
            keep = [i for i in range(n) if i not in drop]
            xs = [x[i] for i in keep]
            res = []
            for m, mw, sg, rng, cuts in curves:
                worst = 0.0
                for cut in cuts:
                    ys = [rd(src, cut[i], mw, sg) for i in keep]
                    for d in drop:
                        worst = max(worst, abs(rd(src, cut[d], mw, sg) - interp(xs, ys, x[d])))
                res.append((worst / rng, m, worst))
            return res

        drop = min(itertools.combinations(range(1, n - 1), k),
                   key=lambda d: (max(e[0] for e in errors(d)), sum(e[0] for e in errors(d))))
        keep = [i for i in range(n) if i not in drop]
        for i, v in enumerate([x[i] for i in keep] + new):
            cal[a + i * w:a + (i + 1) * w] = v.to_bytes(w, "big")
        for m, mw, sg, rng, cuts in curves:
            for cut in cuts:
                raw = [src[p:p + mw] for p in cut]
                for p, v in zip(cut, [raw[i] for i in keep] + [raw[-1]] * k):
                    cal[p:p + mw] = v
        worst = max(errors(drop))
        print("%-26s %-34s gestrichen: %s | neu: %s mg | groesste Abweichung %.1f %% der Kennfeldspanne (%s)"
              % (name, text, ", ".join("%.0f" % (x[i] * step) for i in drop),
                 ", ".join("%.0f" % (v * step) for v in new), 100 * worst[0], worst[1]))
    with open(args.cal_out, "xb") as f:
        f.write(cal)
    print("OK: geschrieben", args.cal_out)


if __name__ == "__main__":
    main()
