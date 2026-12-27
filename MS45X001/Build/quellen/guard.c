/* MS45X001 configuration guard. Reads only CAL switches, decides whether fuel must be cut. */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32;
#define R8(a)  (*(volatile u8 *)(a))
#define R16(a) (*(volatile u16 *)(a))
#define C8(o)  R8(0xFFE40000u + (o))
#define ERRW   R16(0x3FF780)   /* bit mask: errors (low byte) and warnings (high byte), for logging */
#define N      R16(0x3FCC04)
#define BCUT   R8(0x3FF660)    /* boost S5: 0xA5 forces duty cycle 0 */
#define N_LIMP 1500

#define E_PAIR    0x0001  /* calibration does not belong to this program */
#define E_BN2000  0x0002  /* lc_var_bn2000 = 1: patch RAM not free */
#define E_VALUE   0x0004  /* a switch holds an invalid value */
#define E_NOLOAD  0x0008  /* boost without measured load path */
#define E_NOCUT   0x0010  /* boost without sensor failure fuel cut */
#define E_HFM     0x0020  /* boost with HFM load but stock meter */
#define E_IGL     0x0040  /* ignition cut limiter together with LC/NLS/RAL limit type 0 */
#define E_ZGAMT   0x0080  /* rev match (manual gearbox) together with AMT message priority */
#define W_LPG     0x0100  /* LPG on, port bit not configured */
#define W_LOAD    0x0200  /* measured load selected for an inactive load source */
#define W_MON     0x0400  /* closed loop boost without MAP monitoring */
#define W_E85     0x0800  /* LC/NLS/RAL E85 blending on, flex fuel off */

#ifdef EXT
#define MAGIC_END 'E'
#else
#define MAGIC_END 'S'
#endif

static int bad(u32 off, u32 max) { return C8(off) > max; }

u32 guard_check(void)
{
    static const char magic[8] __attribute__((section(".rodata"))) = {'M','S','4','5','X','1',MAGIC_END,'2'};
    u32 e = 0, i;

    if (C8(0x4A25) != 0) return 1;                 /* BN2000: no start, do not touch the RAM */
    for (i = 0; i < 8; i++)
        if (C8(0x16400 + i) != (u8)magic[i]) e = E_PAIR;

    if (!e) {
        if (bad(0x15700,3) | bad(0x15900,3) | bad(0x15710,2) | bad(0x15500,1) | bad(0x15520,1) |
            bad(0x15A00,2) | bad(0x15A01,2) | bad(0x15A08,2) | bad(0x15A09,2) | bad(0x15A1A,1) |
            bad(0x15603,1) | bad(0x15D00,2) | bad(0x1561,5) | bad(0x16100,1) | bad(0x16101,1) |
            bad(0x15A21,2) | bad(0x15A24,1) | bad(0x15A26,1) | bad(0x15A29,1) | bad(0x15A2A,1) |
            bad(0x16504,1) | bad(0x1650C,1) | bad(0x16804,1) | bad(0x16B00,2))
            e |= E_VALUE;
        if (C8(0x15520) == 1 && ((C8(0x15A00) && C8(0x15A01) == 0) || (C8(0x15A08) && C8(0x15A09) == 0) ||
                                 (C8(0x15A1A) && C8(0x15A21) == 0)))
            e |= E_IGL;
        if (C8(0x16B00) && C8(0x16101) == 1)
            e |= E_ZGAMT;
        if (C8(0x15603) == 1 && (C8(0x15600) > 22 || *(volatile u32 *)0xFFE5560Cu == 0))
            e |= W_LPG;
        if (C8(0x15A2A) == 1 && C8(0x15D00) == 0 && (C8(0x15A00) | C8(0x15A08) | C8(0x15A1A)))
            e |= W_E85;
#ifdef EXT
        {
            u32 load = C8(0x15710), mapc = C8(0x15742), hfmc = C8(0x15743), bc = C8(0x15800);
            if (bad(0x15742,2) | bad(0x15743,2) | bad(0x15750,1) | bad(0x15800,2) | bad(0x15860,2) |
                bad(0x15C00,2) | bad(0x16102,1))
                e |= E_VALUE;
            if (C8(0x15760) > 1 && C8(0x15760) != 0xFF) e |= E_VALUE;   /* fuel pressure correction, 0xFF = off */
            if ((mapc && load != 1) || (hfmc && load != 0)) e |= W_LOAD;
            if (bc) {
                if (!((load == 1 && mapc) || (load == 0 && hfmc))) e |= E_NOLOAD;
                if (load == 0 && C8(0x16102) != 1) e |= E_HFM;
                if (C8(0x15750) != 1) e |= E_NOCUT;
                if (bc == 2 && !C8(0x15C00)) e |= W_MON;
            }
        }
#endif
    }
    ERRW = (u16)e;
    if (!(e & 0x00FF)) return 0;
#ifdef EXT
    if (e & (E_NOLOAD | E_NOCUT | E_HFM | E_VALUE | E_PAIR | E_ZGAMT)) BCUT = 0xA5;
#endif
    return N > N_LIMP;
}
