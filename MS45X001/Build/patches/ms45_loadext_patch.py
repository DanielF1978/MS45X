#!/usr/bin/env python3
"""MS45.1 457LO02S - Load Limit Erweiterung (analog MS43 "Load Extension"), Vorbereitung fuer Aufladung.

Die interne Luftmasse (maf, mg/Hub) wird mit halber Aufloesung gerechnet: 0,0424 statt 0,0212 mg/Hub,
Bereich bis 2778 statt 1389 mg/Hub. Alle Luftmassen-Werte der Kalibrierung werden dafuer halbiert,
die Umrechnungen im Programm angepasst. Physikalisch aendert sich zunaechst nichts.

Aufruf: python3 ms45_loadext_patch.py MPC.bin CAL_oder_Flash.bin MPC_neu.bin CAL_oder_Flash_neu.bin
Zweite Datei: CAL-Teil (118784 Byte) oder ganzer externer Flash (1 MB).
MPC und CAL gehoeren zusammen: NIE nur eine der beiden Dateien schreiben.
Die CAL darf abgestimmt sein, aber nicht schon erweitert. Kombinierbar mit ms45_load_source_patch.py.
Danach XDF/ADX mit den neuen Faktoren verwenden. Pruefsummen/Signatur korrigiert der Flasher.
Nur im Emulator geprueft.
"""
import hashlib
import os, struct, sys

CODE = [  # MPC-Adresse, Original, neu, Zweck
    (0x2C734, 0x60848000, 0x60844000, "maf_mes aus kg/h"),
    (0x2CCE8, 0x63DE8000, 0x63DE4000, "maf_cyl_stk, maf_fg_cyl_stk"),
    (0x2D15C, 0x63FF8000, 0x63FF4000, "maf, maf_max_cor"),
    (0x4213C, 0x547FE8FE, 0x547FF0BE, "mff_bas: Kraftstoff aus halbiertem maf"),
    (0x501A4, 0x60848000, 0x60844000, "maf_turb_ratio_max"),
    (0x62718, 0x38BD0000, 0x38A04000, "maf_kgh_sp"),
    (0x627BC, 0x38BD0000, 0x38A04000, "maf_kgh_sp_isa_raw"),
    (0x62A88, 0x38BD0000, 0x38A04000, "map_sp"),
    (0x649F0, 0x60848000, 0x60844000, "maf_min_pu_2"),
    (0x65324, 0x60A58000, 0x60A54000, "maf_kgh_add_max"),
    (0x2D188, 0xA98DB2C8, 0xA18DB2C8, "maf vorzeichenlos lesen (maf_dif)"),
    (0x2D194, 0xA98DB2C8, 0xA18DB2C8, "maf vorzeichenlos lesen (maf_dif)"),
]
# Kennlinien in kg/h, aus denen der Code direkt mg/Hub bildet (maf_sub_isa, Ebene 1 und 2)
CAL_ITEMS = [  # CAL-Offset, Bytes je Wert, Anzahl, Offset-binaer, Name
    (0x0048E, 1, 64, 0, "ip_maf_sub_mon"),
    (0x004CE, 1, 2, 0, "ip_maf_sub_thd_mon"),
    (0x00596, 1, 8, 0, "ldp_maf_mon__iga_ref_mon"),
    (0x0059F, 1, 5, 0, "ldp_maf_mon__tq_loss_mon"),
    (0x005A5, 1, 8, 0, "ldp_maf_mon__tqi_ref_mon"),
    (0x005AE, 1, 2, 0, "ldp_maf_sub__maf_sub_thd_mon"),
    (0x006B8, 2, 6, 0, "ip_maf_max_isa_mon"),
    (0x00978, 2, 6, 0, "ip_maf_dif_max_er_ad__maf"),
    (0x00A88, 2, 6, 0, "ldp_maf__maf_dif_max_er_ad"),
    (0x00CDC, 2, 1, 0, "c_maf_max_mis"),
    (0x0103C, 2, 8, 0, "ldp_maf__delta_iga_mis"),
    (0x0135E, 2, 4, 0, "id_maf_dif_tra_knk__n"),
    (0x016A2, 1, 1, 0, "c_maf_dyw"),
    (0x016A3, 1, 1, 0, "c_maf_iga_hys_knk"),
    (0x016A4, 1, 1, 0, "c_maf_lam_hys_cat"),
    (0x016A5, 1, 1, 0, "c_maf_max_diag_isc"),
    (0x016A6, 1, 1, 0, "c_maf_max_lam_adj_cdn"),
    (0x016A7, 1, 1, 0, "c_maf_max_lam_adj_d_act"),
    (0x016A8, 1, 1, 0, "c_maf_max_lam_adj_p_act"),
    (0x016A9, 1, 1, 0, "c_maf_min_fsd"),
    (0x016AA, 1, 1, 0, "c_maf_min_knk_ad2"),
    (0x016AB, 1, 1, 0, "c_maf_min_lam_adj_cdn"),
    (0x016AC, 1, 1, 0, "c_maf_min_lam_adj_d_act"),
    (0x016AD, 1, 1, 0, "c_maf_min_lam_adj_p_act"),
    (0x016AE, 1, 1, 0, "c_maf_min_mff_ad_add_fsd"),
    (0x016B1, 1, 1, 0, "c_maf_vs_min_diag_at"),
    (0x016B2, 1, 1, 0, "c_maf_vs_min_diag_mt"),
    (0x01B73, 1, 8, 0, "id_maf_min_ad_knk__n"),
    (0x01B7B, 1, 16, 0, "id_maf_min_knk_ad_2__n_32"),
    (0x01B8B, 1, 12, 0, "id_maf_mon2__idx"),
    (0x03842, 1, 6, 0, "ip_maf_cp_bol"),
    (0x03848, 1, 6, 0, "ip_maf_cp_tol"),
    (0x0384E, 1, 8, 0, "ip_maf_max_diag_sa"),
    (0x03856, 1, 6, 0, "ip_maf_max_lam_adj_i_act"),
    (0x0385C, 1, 6, 0, "ip_maf_mff_ad_fac_h_min"),
    (0x03862, 1, 6, 0, "ip_maf_mff_ad_fac_l_max"),
    (0x03868, 1, 6, 0, "ip_maf_mff_ad_fac_l_min"),
    (0x0386E, 1, 6, 0, "ip_maf_min_diag_sa"),
    (0x03874, 1, 32, 0, "ip_maf_min_knk__n__tco"),
    (0x03894, 1, 6, 0, "ip_maf_min_lam_adj_i_act"),
    (0x04B0E, 1, 8, 0, "ldp_maf__iga_ref_mon2"),
    (0x04B17, 1, 12, 0, "ldp_maf__iga_ref_vvt"),
    (0x04B24, 1, 6, 0, "ldp_maf__lamb_ref"),
    (0x04B2B, 1, 4, 0, "ldp_maf__thd_is_er_diag"),
    (0x04B30, 1, 8, 0, "ldp_maf__tqi_ref_mon2"),
    (0x04B39, 1, 6, 0, "ldp_maf__v_dur_igc_min"),
    (0x04B40, 1, 6, 0, "ldp_maf_fac_iga_pos_neg"),
    (0x04B47, 1, 12, 0, "ldp_maf_hb__lamb_iga_afl"),
    (0x04B54, 1, 8, 0, "ldp_maf_hb_ip_vls_sp_lam_adj"),
    (0x04B5D, 1, 4, 0, "ldp_maf_iga__iga_tra_knk"),
    (0x04B62, 1, 6, 0, "ldp_maf_iga_ref_temp"),
    (0x0530B, 1, 4, 0, "ldpm_maf_1_9"),
    (0x05310, 1, 8, 0, "ldpm_maf_6"),
    (0x05319, 1, 8, 0, "ldpm_maf_hb_1_egtr"),
    (0x05322, 1, 8, 0, "ldpm_maf_hb_1_iga"),
    (0x0532B, 1, 6, 0, "ldpm_maf_hb_2_egtr"),
    (0x05332, 1, 6, 0, "ldpm_maf_hb_2_igsp"),
    (0x05339, 1, 8, 0, "ldpm_maf_hb__ti_wup"),
    (0x05342, 1, 8, 0, "ldpm_maf_hb_ls_up_dyn"),
    (0x0534B, 1, 8, 0, "ldpm_maf_id_saf_kgh_diag_max"),
    (0x05354, 1, 8, 0, "ldpm_maf_id_saf_kgh_diag_min"),
    (0x0535D, 1, 6, 0, "ldpm_maf_iga_ad"),
    (0x05364, 1, 8, 0, "ldpm_maf_iga_max_knk"),
    (0x0536D, 1, 12, 0, "ldpm_maf_ip_rel_flow_max_cps"),
    (0x0537A, 1, 4, 0, "ldpm_maf_knkwb"),
    (0x057C4, 4, 1, 0, "c_maf_int_prs_dif_min"),
    (0x059C8, 2, 1, 0, "c_lam_maf_min_hys"),
    (0x05A4E, 2, 1, 0, "c_ls_dyn_diag_maf_max"),
    (0x05A50, 2, 1, 0, "c_ls_dyn_diag_maf_min"),
    (0x05A5A, 2, 1, 0, "c_maf_cs_diag"),
    (0x05A5E, 2, 1, 0, "c_maf_cyl_stk_ref"),
    (0x05A60, 2, 1, 0, "c_maf_diagcps"),
    (0x05A64, 2, 1, 0, "c_maf_dif_min_fcut_fast"),
    (0x05A68, 2, 1, 0, "c_maf_dyw_cat"),
    (0x05A6A, 2, 1, 0, "c_maf_dyw_cp"),
    (0x05A6C, 2, 1, 0, "c_maf_dyw_dly"),
    (0x05AE6, 2, 1, 0, "c_maf_ldc_vls_dif_dly"),
    (0x05AEA, 2, 1, 0, "c_maf_max_diag_sa"),
    (0x05AEC, 2, 1, 0, "c_maf_max_diagcps"),
    (0x05AEE, 2, 1, 0, "c_maf_mes_max_tps_diag"),
    (0x05AF0, 2, 1, 0, "c_maf_mff_ad_add_max"),
    (0x05AF2, 2, 1, 0, "c_maf_mff_ad_fac_h_max"),
    (0x05AF4, 2, 1, 0, "c_maf_mff_ad_fac_l_min"),
    (0x05AFA, 2, 1, 0, "c_maf_min_int_cdn_tia_plaus"),
    (0x05AFC, 2, 1, 0, "c_maf_min_knks_diag"),
    (0x05AFE, 2, 1, 0, "c_maf_mmv_hys"),
    (0x05B00, 2, 1, 0, "c_maf_prs_dif_max"),
    (0x05B02, 2, 1, 0, "c_maf_prs_dif_min"),
    (0x05B04, 2, 1, 0, "c_maf_ref"),
    (0x05DF6, 2, 1, 0, "c_thd_maf_sp_wf"),
    (0x05E1C, 2, 1, 0, "c_tps_maf_dif_int_thd"),
    (0x05E1E, 2, 1, 0, "c_tps_maf_dif_mmv_thd"),
    (0x06CC4, 2, 6, 0, "ip_lam_maf_min"),
    (0x06E0C, 2, 12, 1, "ip_maf_add_puc"),
    (0x06E24, 2, 12, 1, "ip_maf_add_puc_rng_l"),
    (0x06E6C, 2, 6, 0, "ip_maf_lam_cat_max__n_32"),
    (0x06E78, 2, 6, 0, "ip_maf_lam_cat_min__n_32"),
    (0x06E84, 2, 6, 0, "ip_maf_max_isa__pq_turb_sys"),
    (0x06EA0, 2, 8, 0, "ip_maf_sa_act__n_32"),
    (0x06EB0, 2, 8, 0, "ip_maf_sa_deac__n_32"),
    (0x06EC0, 2, 8, 1, "ip_maf_sp_add_fast_load_im"),
    (0x07C12, 2, 8, 0, "ldp_maf__iga_ref_port"),
    (0x07C24, 2, 12, 0, "ldp_maf__mff_cor_1"),
    (0x07C3E, 2, 12, 0, "ldp_maf__mff_cor_2"),
    (0x07C58, 2, 4, 0, "ldp_maf__min_fcut_fast"),
    (0x07C9A, 2, 8, 0, "ldp_maf_cyl_stk__tqfr"),
    (0x07CF8, 2, 6, 0, "ldp_maf_ip_fac_lamb_wup"),
    (0x07D06, 2, 4, 0, "ldp_maf_ip_fac_lamb_wup_is"),
    (0x07D10, 2, 8, 0, "ldp_maf_ip_lamb_delta_bas"),
    (0x07D22, 2, 8, 0, "ldp_maf_ip_load_clc"),
    (0x07DFC, 2, 6, 0, "ldp_maf_lgrd_tq_add_is_bol"),
    (0x07E0A, 2, 6, 0, "ldp_maf_sp__crlc_maf_ivvt"),
    (0x07E18, 2, 4, 0, "ldp_maf_sp__tps_sp_mdl_max"),
    (0x07E22, 2, 8, 0, "ldp_maf_sp_tqi"),
    (0x087D4, 2, 12, 0, "ldpm_maf_100"),
    (0x087EE, 2, 8, 0, "ldpm_maf_1_laco"),
    (0x08800, 2, 8, 0, "ldpm_maf_1_lasp"),
    (0x08812, 2, 16, 0, "ldpm_maf_2"),
    (0x08834, 2, 4, 0, "ldpm_maf_2_laco"),
    (0x0883E, 2, 8, 0, "ldpm_maf__eff_vol_cor"),
    (0x0887E, 2, 6, 0, "ldpm_maf_fac_tq_add_is"),
    (0x088C2, 2, 12, 0, "ldpm_maf_ip_egr_ratio"),
    (0x088DC, 2, 6, 0, "ldpm_maf_ivvt_1"),
    (0x088EA, 2, 12, 0, "ldpm_maf_ivvt_2"),
    (0x0890E, 2, 6, 0, "ldpm_maf_mes__vol_im"),
    (0x0891C, 2, 8, 0, "ldpm_maf_teg__teg_stat"),
    (0x0892E, 2, 8, 0, "ldpm_maf_teg__vs_teg"),
    (0x0F318, 2, 256, 0, "ip_maf_1_diag__n__tps_av"),
    (0x0F518, 2, 48, 0, "ip_maf_min_pu"),
    (0x0F578, 2, 48, 0, "ip_maf_min_pu_add_acc"),
    (0x0F5D8, 2, 48, 0, "ip_maf_min_pu_rng_l"),
    (0x0F638, 2, 192, 0, "ip_maf_sp"),
]


# Testvektoren der Momentenueberwachung (Ebene 2). Die Antwort an das Ueberwachungsmodul wird aus den
# Ergebnissen dieser 12 Vektoren gebildet. Reines Halbieren wuerde sie durch Rundung veraendern, daher
# sind Luftmasse und Zuendwinkel so nachgestellt, dass die Antworten mit dem Original uebereinstimmen.
MO2_MAF = (0x1B8B, [14, 47, 29, 128, 2, 11, 25, 56, 12, 1, 33, 5])
MO2_IGA = (0x1B37, [146, 152, 150, 138, 138, 159, 144, 136, 162, 156, 154, 132])
# Alle Kalibrierbytes, die in diese Antworten eingehen (Serienstand); bei Abweichung Abbruch.
MO2_RNG = [(4516, 4528), (4974, 5166), (5302, 5303), (5304, 5305), (5414, 5415), (5416, 5417), (5893, 5894), (6155, 6156), (6393, 6394), (6515, 6539), (6848, 6860), (6967, 6979), (7015, 7027), (7051, 7063), (7079, 7091), (7248, 7260), (7459, 7471), (7553, 7565), (8523, 8526), (8527, 8530), (11697, 11698), (11713, 11715), (11721, 11723), (11729, 11731), (11737, 11739), (11745, 11746), (11774, 11776), (11787, 11789), (11794, 11797), (11802, 11804), (13249, 13251), (13261, 13263), (13267, 13271), (13272, 13274), (13275, 13278), (13279, 13281), (13283, 13286), (13287, 13289), (13290, 13294), (13297, 13300), (13305, 13306), (18523, 18526), (18527, 18530), (18531, 18534), (18535, 18540), (18550, 18552), (18556, 18560), (18561, 18563), (18564, 18571), (18572, 18579), (18580, 18582), (18980, 18981), (19187, 19196), (19213, 19222), (19247, 19256), (19419, 19428), (19437, 19446), (19621, 19633), (19966, 19975), (20822, 20827), (24614, 24638), (24910, 24982)]
MO2_SHA = "a50fa9b6570819f025dfd4549036365ae0b05d39e5b71a52e297e63191d54b6b"


MO2_SHA_2 = "d1546d240d0e232df4e02e6f3468a25d9251dc31a6a38b81dec6c5778f8ca297"
MO2_MAF_2 = [14, 48, 29, 128, 2, 11, 26, 55, 12, 1, 34, 5]
MO2_IGA_2 = [147, 147, 154, 138, 138, 163, 143, 143, 168, 156, 111, 132]


def halve_cal(cal, base):
    for off, w, n, obin, name in CAL_ITEMS:
        for i in range(n):
            a = base + off + i * w
            x = int.from_bytes(cal[a:a + w], "big")
            if obin:  # vorzeichenbehaftet mit Offset 0x8000
                d = x - 0x8000
                x = 0x8000 + (d + 1) // 2
            else:
                x = (x + 1) // 2
            cal[a:a + w] = x.to_bytes(w, "big")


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
    for a, old, new, _ in CODE:
        if mpc[a:a + 4] != struct.pack(">I", old):
            sys.exit("Originalbytes bei 0x%05X passen nicht (anderer Stand oder schon erweitert)." % a)
        mpc[a:a + 4] = struct.pack(">I", new)
    ref = int.from_bytes(cal[base + 0x5B04:base + 0x5B06], "big")  # c_maf_ref, Serie 500 mg/Hub
    if ref < 17700:  # unter 375 mg/Hub: CAL ist offenbar schon halbiert
        sys.exit("c_maf_ref ist auffaellig klein - CAL schon erweitert? Abbruch.")
    sha = hashlib.sha256(b"".join(bytes(cal[base + a:base + b]) for a, b in MO2_RNG)).hexdigest()
    maf, iga = MO2_MAF, MO2_IGA
    if sha == MO2_SHA_2:            # zweite Datenfamilie (7562344/46, 7577218/20)
        maf, iga = (MO2_MAF[0], MO2_MAF_2), (MO2_IGA[0], MO2_IGA_2)
    elif sha != MO2_SHA:
        sys.exit("Ueberwachungsdaten weichen vom Serienstand ab - Testvektoren passen nicht. Abbruch.")
    halve_cal(cal, base)
    for off, vals in (maf, iga):
        cal[base + off:base + off + 12] = bytes(vals)
    open(mpc_out, "wb").write(mpc)
    open(cal_out, "wb").write(cal)
    print("Fertig: %d Codestellen, %d CAL-Groessen (%d Werte) angepasst."
          % (len(CODE), len(CAL_ITEMS), sum(x[2] for x in CAL_ITEMS)))


if __name__ == "__main__":
    main()
