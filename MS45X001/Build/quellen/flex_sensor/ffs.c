/* MS45.1 457LO02S: Ethanolsensor (50-150 Hz) an X60003-19 lesen. Author: Daniel_F. Nur aktiv bei c_conf_ff = 2. */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32; typedef short s16;
#define R16(a) (*(volatile u16*)(a))
#define PRM(n) R16(0x304560 + 2*(n))          /* TPU_B Kanal 6, Parameter-RAM */
#define CH 0x16                               /* Code-Kanal der Serie: TPU_B 6 */

struct ffs {            /* RAM 0x3FF880..0x3FF899 */
    u16 freq;           /* +0  0,01 Hz */
    u16 high_us;        /* +2  */
    u16 low_us;         /* +4  */
    u16 eth;            /* +6  0,01 % */
    s16 temp;           /* +8  0,1 Grad C */
    u8  status;         /* +A  0 Start, 1 gueltig, 2 verschmutzt, 3 ausserhalb, 4 kein Signal, 5 BSD aktiv */
    u8  age;            /* +B  10-ms-Schritte seit letzter guter Messung */
    u16 count;          /* +C  gute Messungen */
    u16 bad;            /* +E  verworfene Messungen */
    u16 restarts;       /* +10 */
    u16 last;           /* +12 */
    u8  have;           /* +14 */
    u8  started;        /* +15 */
};
#define S (*(volatile struct ffs*)0x3FF880)

extern const volatile u8 cfg_pw_low;          /* 0: Temperatur aus High-Zeit, 1: aus Low-Zeit */

#define set_handler ((void(*)(u32,u32,void(*)(u32,u32)))0x1F110)
#define ch_config   ((void(*)(u32,u32,u32,u32))0x1F348)
#define set_hsq     ((void(*)(u32,u32))0x1F6C4)
#define set_hsr     ((void(*)(u32,u32))0x1F938)

void ffs_isr(u32 ch, u32 arg)
{
    u16 t = PRM(7);                 /* Zeit der fallenden Flanke, 4 us */
    u16 low = PRM(3);               /* Low-Zeit davor */
    u16 per = (u16)(t - S.last);
    u8 have = S.have;
    (void)ch; (void)arg;
    S.last = t; S.have = 1;
    if (!have) return;
    if (per < 1250 || per > 6250 || low >= per) { S.bad++; return; }   /* 40..200 Hz */
    u32 f = 25000000u / per;
    u32 high_us = (u32)(per - low) * 4, low_us = (u32)low * 4;
    u32 pw = cfg_pw_low ? low_us : high_us;
    S.freq = (u16)f; S.high_us = (u16)high_us; S.low_us = (u16)low_us;
    if (f >= 17000) S.status = 2;
    else if (f < 4500 || f > 15500 || pw < 800 || pw > 5600) S.status = 3;
    else {
        int e = (int)f - 5000;
        S.eth = (u16)(e < 0 ? 0 : e > 10000 ? 10000 : e);
        S.temp = (s16)(-400 + ((int)pw - 1000) * 4125 / 10000);
        S.status = 1; S.count++;
    }
    S.age = 0;
}

static void start(void)
{
    set_handler(CH, 0, ffs_isr);
    ch_config(CH, 0xB, 1, 1);       /* Funktion 11, Prioritaet 1, Interrupt ein */
    PRM(2) = 10000;                 /* Timeout 40 ms */
    PRM(3) = 0; PRM(7) = 0;
    set_hsq(CH, 0);
    S.have = 0;
    set_hsr(CH, 1);
}

#define FFVAR (*(volatile u8*)0xFFE55D00)     /* c_conf_ff: 0 aus, 1 0-5 V, 2 Frequenz */

void ffs_tick(void)                 /* 10-ms-Task */
{
    if (FFVAR != 2) return;
    /* Nur wenn alle vier BSD-Teilnehmer aus sind, gehoert der Kanal uns */
    if (*(volatile u32*)0x3FA120 | *(volatile u32*)0x3FA128 |
        *(volatile u32*)0x3FA12C | *(volatile u32*)0x3FA130) { S.status = 5; return; }
    if (!S.started) { S.started = 1; start(); return; }
    if (++S.age > 20) {             /* 200 ms ohne Messung: neu starten */
        S.age = 0; S.status = 4; S.restarts++;
        start();
    }
}

/* Ersatz-ADC-Wert fuer die vorhandene Flex-Logik (10 Bit), Bereich aus den Flex-CAL E0/E100 */
u32 ffs_raw(u32 adc)
{
    if (FFVAR != 2) return adc;
    u8 st = S.status;
    if (st == 2 || st == 3) return 1023;            /* -> "zu hoch" (P0179) */
    if (st != 1) return 0;                          /* kein Signal -> "zu niedrig" (P0178) */
    u32 e0 = R16(0xFFE55D02), e100 = R16(0xFFE55D04);
    return e0 + ((u32)S.eth * (e100 - e0) + 5000) / 10000;
}
