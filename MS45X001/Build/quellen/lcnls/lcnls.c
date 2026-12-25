/* Launch Control / No-Lift-Shift / Rolling Anti-Lag, MS45.1 457LO02S */
typedef unsigned char u8; typedef signed char s8; typedef unsigned short u16;
#define R8(a)  (*(volatile u8 *)(a))
#define R16(a) (*(volatile u16 *)(a))
/* Serien-RAM */
#define N_RPM     R16(0x3FCC04)
#define N_MAX_THD R16(0x3FCC1A)
#define VS        R8(0x3FD85B)
#define PV        R8(0x3FD78E)
#define LV_CS     R8(0x3FD839)
#define LV_CRU    R8(0x3FDA87)
#define GEAR      R8(0x3FD834)
#define TCO       R8(0x3FD7B8)
#define LV_AT     R8(0x3FD61B)
#define LV_AMT    R8(0x3FD646)
#define SEG_CYL   R8(0x3FD77B)
#define LV_INH_IGC(c) R8(0x3FD8AA + (c))
#define IGA_IGC(c)    R8(0x3FD881 + (c))
#define MSW_RAW   R8(0x3FDBDE)   /* Lenkradtasten, 252/253 = "-" */
#define MIS_APP_INH   R16(0x3FE1F6)
/* Flex-Fuel-Patch (nur gelesen, wenn e85_on = 1) */
#define ETHANOL       R16(0x3FF7C6)   /* 0,01 % */
#define ETH_STATUS    R8(0x3FF7CA)    /* 2 = gueltig */
/* Serienfunktion: inh_iv neu bilden und an die Ventile geben */
#define FW_INH_UPDATE ((void (*)(void))0x43684)
/* Kalibrierung (CAL 0x15A00) */
typedef struct {
  u8 conf_lc, conf_lc_lim, pvs_min_lc, n_max_lc, vs_max_lc, vs_arm_lc, fac_iga_lc, iga_min;
  u8 conf_nls, conf_nls_lim, pvs_min_nls, n_min_nls, vs_min_nls, t_max_nls, fac_iga_nls, hys;
  u8 n_max_nls[6];
  u16 t_igc_max;
  u8 tco_min, mis_hold;
  u8 conf_ral, pvs_min_ral, iga_rtd_ral, n_min_ral, vs_min_ral, t_max_ral, tco_max_ral;
  u8 conf_ral_lim, iga_rtd_lc, iga_rtd_nls, nls_mode; s8 nls_ofs; u8 ral_mode; s8 ral_ofs;
  u8 n_max_ral, diag_off, e85_on, win;   /* win: Regelfenster, x8 rpm, 0 = alles/nichts */
  u16 lam_lc, lam_nls, lam_ral, lam_lc_e85, lam_nls_e85, lam_ral_e85;   /* 1024 = Lambda 1, 0 = aus */
  u8 iga_rtd_lc_e85, iga_rtd_nls_e85, iga_rtd_ral_e85, res1;
} cal_t;
#define C ((const volatile cal_t *)0xFFE55A00)
/* eigenes RAM, nur bei lc_var_bn2000 = 0 */
typedef struct {
  u16 sig, sig_inv;
  u8 state, cs_old, gear_mem, rtd_fac;
  u8 cut_req, dis, fmask, mis_cnt;
  u16 t_nls, t_igc;
  u16 n_lim;
  u8 lim_type, ral;
  u16 t_ral, n_hold, lam;
  u8 rtd_fix, lam_inh;
  u16 acc;
} ram_t;
#define S ((volatile ram_t *)0x3FF740)
#define SIG 0x4C43

static void init(void)
{
  if (S->sig == SIG && S->sig_inv == (u16)~SIG) return;
  volatile u8 *p = (volatile u8 *)S;
  for (unsigned i = 0; i < sizeof(ram_t); i++) p[i] = 0;
  S->sig = SIG; S->sig_inv = (u16)~SIG;
}

static void off(void)
{
  S->state = 0; S->rtd_fac = 0; S->rtd_fix = 0; S->lam = 0; S->cut_req = 0; S->lim_type = 0; S->n_lim = 0;
  S->t_nls = 0; S->t_igc = 0;
}

static void ral_off(void) { S->ral = 0; S->t_ral = 0; }

/* Einspritzventile aller Zylinder sperren/freigeben (nur bei Aenderung) */
static void fcut(u8 mask)
{
  if (S->fmask == mask) return;
  S->fmask = mask;
  FW_INH_UPDATE();
}

/* Wert zwischen Benzin und E85 nach Ethanolanteil */
static int e85(int ron, int eth)
{
  if (!C->e85_on || ETH_STATUS != 2) return ron;
  int e = ETHANOL;
  if (e > 8500) e = 8500;
  return ron + (eth - ron) * e / 8500;
}

static int lam(int ron, int eth) { return ron && eth ? e85(ron, eth) : ron; }

/* Rolling Anti-Lag: "-" am Lenkrad bei ausgeschaltetem Tempomat, je Tastendruck zeitlich begrenzt */
static void ral_task(u8 st)
{
  if (C->conf_ral != 1 || LV_CRU || (MSW_RAW & 0xFE) != 0xFC) { ral_off(); return; }
  u16 t = S->t_ral;
  u8 was = S->ral;
  if (st == 0 && PV > C->pvs_min_ral && VS >= C->vs_min_ral && (was || N_RPM >= (u16)C->n_min_ral * 32)
      && TCO <= C->tco_max_ral && t < (u16)C->t_max_ral * 10) {
    if (!was) { S->n_hold = N_RPM; S->t_igc = 0; }
    S->t_ral = t + 1; S->ral = 1;
  } else S->ral = 0;
}

/* 10-ms-Task, vor dem Seriengebrauch von n_max_thd */
void lc_task(void)
{
  init();
  u8 cs = LV_CS != 0, cs_old = S->cs_old, pv = PV, vs = VS;
  u16 n = N_RPM;
  S->cs_old = cs;
  if (!cs && GEAR >= 1 && GEAR <= 6) S->gear_mem = GEAR;
  if (LV_AT || LV_AMT || n < 320 || TCO < C->tco_min) { off(); ral_off(); fcut(0); return; }

  /* MAP_MON (falls eingebaut, RAM 0x3FF768): Lambdapruefung waehrend LC/NLS/RAL sperren */
  if (S->mis_cnt) R16(0x3FF768) = 50;

  u8 st = S->state;
  /* LC beenden */
  if (st == 1 && (C->conf_lc == 0 || C->conf_lc > 2 || pv <= C->pvs_min_lc || vs > C->vs_max_lc
                  || (C->conf_lc == 2 && !LV_CRU))) st = 0;
  /* NLS beenden */
  if (st == 2) {
    u16 t = S->t_nls + 1; S->t_nls = t;
    if (!cs || pv <= C->pvs_min_nls || C->conf_nls == 0 || C->conf_nls > 2
        || (C->conf_nls == 2 && !LV_CRU) || t > (u16)C->t_max_nls * 10) st = 0;
  }
  /* LC scharf */
  if (st == 0 && cs && (C->conf_lc == 1 || (C->conf_lc == 2 && LV_CRU))
      && pv > C->pvs_min_lc && vs <= C->vs_arm_lc && vs <= C->vs_max_lc) { st = 1; S->t_igc = 0; }
  /* NLS: nur mit der Flanke Kupplung getreten */
  if (st == 0 && cs && !cs_old && (C->conf_nls == 1 || (C->conf_nls == 2 && LV_CRU))
      && pv > C->pvs_min_nls && n >= (u16)C->n_min_nls * 32 && vs >= C->vs_min_nls
      && S->gear_mem >= 1 && S->gear_mem <= 6 && C->n_max_nls[S->gear_mem - 1] != 0xFF) {
    st = 2; S->t_nls = 0; S->t_igc = 0; S->n_hold = n;
  }
  ral_task(st);
  if (st == 0 && !S->ral) { off(); fcut(0); return; }
  S->state = st;

  u8 type, fac = 0;
  int lim, rtd, lm;
  if (st == 1) {
    type = C->conf_lc_lim; fac = C->fac_iga_lc; lim = C->n_max_lc * 32;
    rtd = e85(C->iga_rtd_lc, C->iga_rtd_lc_e85); lm = lam(C->lam_lc, C->lam_lc_e85);
  } else if (st == 2) {
    type = C->conf_nls_lim; fac = C->fac_iga_nls;
    lim = C->nls_mode ? S->n_hold + C->nls_ofs * 32 : C->n_max_nls[S->gear_mem - 1] * 32;
    rtd = e85(C->iga_rtd_nls, C->iga_rtd_nls_e85); lm = lam(C->lam_nls, C->lam_nls_e85);
  } else {
    type = C->conf_ral_lim;
    lim = C->ral_mode ? C->n_max_ral * 32 : S->n_hold + C->ral_ofs * 32;
    rtd = e85(C->iga_rtd_ral, C->iga_rtd_ral_e85); lm = lam(C->lam_ral, C->lam_ral_e85);
    cs = 1;                               /* RAL braucht keine Kupplung */
  }
  if (lim < 1024) lim = 1024;
  if (lim > N_MAX_THD) lim = N_MAX_THD;   /* nie ueber der Seriengrenze */
  if (type > 2) type = 0;
  S->rtd_fac = (cs && st) ? fac : 0;
  S->rtd_fix = cs ? rtd : 0;
  S->lam = cs ? lm : 0;
  /* Zuendausblendung zeitlich begrenzt, danach harte Einspritzabschaltung */
  if (type == 2 && S->t_igc >= C->t_igc_max) type = 1;
  if (type == 2 && S->cut_req) S->t_igc = S->t_igc + 1;
  S->n_lim = lim; S->lim_type = type;
  if (type == 0) {
    S->cut_req = 0;
    if (N_MAX_THD > lim) N_MAX_THD = lim;
  }
  if (type != 1) fcut(0);
}

/* je Segment, nach der Seriendiagnose */
void lc_segment(void)
{
  init();
  /* NLS: beim Loslassen der Kupplung sofort freigeben */
  if (S->state == 2 && LV_CS == 0) off();
  u8 cyl = SEG_CYL, type = S->lim_type, cut = 0;
  if (type) {
    int n = N_RPM, lim = S->n_lim, win = C->win * 8, hys = C->hys * 8;
    if (win) {
      /* weiche Regelung: Anteil ausgeblendeter Zylinder steigt mit der Drehzahl */
      int level = (n - lim + win / 2) * 256 / win;
      if (level < 0) level = 0;
      if (level > 256) level = 256;
      u16 acc = S->acc + level;
      if (acc >= 256) { acc -= 256; cut = 1; }
      S->acc = acc;
      S->cut_req = level != 0;
    } else {
      if (n > lim) S->cut_req = 1;
      else if (n + hys <= lim) S->cut_req = 0;
      cut = S->cut_req;
    }
  } else { S->cut_req = 0; S->acc = 0; }

  /* Einspritzung: Bit des Zylinders dieses Segments setzen oder loeschen */
  u8 mask = 0;
  if (type == 1 && S->cut_req) {
    mask = S->fmask;
    if (!C->win) mask = 0x3F;
    else if (cyl <= 5) mask = cut ? mask | (1 << cyl) : mask & ~(1 << cyl);
  }
  fcut(mask);

  if (cyl <= 5) {
    u8 bit = 1 << cyl;
    if (type == 2 && cut && !LV_INH_IGC(cyl)) {
      ((void (*)(unsigned, unsigned))0x1A024)(cyl, 1);
      S->dis |= bit;
    } else if (S->dis & bit) {
      ((void (*)(unsigned))0xFFFCAE5C)(cyl);   /* Werkssperre hat Vorrang */
      S->dis &= ~bit;
    }
  }
  /* Solange eine Funktion aktiv ist (plus Nachlauf): Aussetzer-, Zuend- und Lambdaueberwachung aus */
  if (S->state || S->ral) S->mis_cnt = C->mis_hold;
  else if (S->mis_cnt) S->mis_cnt = S->mis_cnt - 1;
  S->lam_inh = C->diag_off && S->mis_cnt;
}

/* vor dem Setzen des Zuendwinkels je Zylinder; Rueckgabe: TPU-Wert */
int lc_iga(unsigned cyl, int val)
{
  if (S->sig != SIG || cyl > 5) return val;
  int act = S->ral || (S->state && LV_CS);
  if (!act || (!S->rtd_fac && !S->rtd_fix)) return val;
  int iga = IGA_IGC(cyl), flo = C->iga_min;
  if (iga <= flo) return val;
  if (S->rtd_fac) iga -= ((iga - flo) * (S->rtd_fac == 255 ? 256 : S->rtd_fac)) >> 8;
  iga -= S->rtd_fix;
  if (iga < flo) iga = flo;
  IGA_IGC(cyl) = iga;
  return (iga << 4) - 0x5F0;
}
