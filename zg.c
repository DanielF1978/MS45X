/* Zwischengas beim Runterschalten (Handschalter), MS45.1 457LO02S. Author: Daniel_F.
   Fuettert den Serienpfad der SMG-Momentenerhoehung. */
typedef unsigned char u8; typedef signed short s16; typedef unsigned short u16;
#define R8(a)  (*(volatile u8 *)(a))
#define R16(a) (*(volatile u16 *)(a))
#define S16(a) (*(volatile s16 *)(a))
/* Serien-RAM */
#define N_RPM       R16(0x3FCC04)
#define VS          R8(0x3FD85B)
#define VS_SENS     R16(0x3FCD82)     /* Vorstufe von VS: 1/128 km/h, alle 10 ms aus den Radimpulsen */
#define VS_ACC      S16(0x3FE394)     /* Steigung von VS_SENS: 1/128 km/h je 10 ms */
#define VS_FIL      R16(0x3FD0B8)     /* CAN-Ersatzwert (traege), 1/128 km/h */
#define LV_ERR_VS   R8(0x3FDAD2)      /* Impulssignal gestoert: Serie nimmt dann VS_FIL */
#define PV          R8(0x3FD78E)
#define LV_CS       R8(0x3FD839)
#define TCO         R8(0x3FD7B8)
#define LV_AT       R8(0x3FD61B)
#define LV_CRU      R8(0x3FDA87)
#define LV_BLS      R8(0x3FD7EF)
#define LV_BTS      R8(0x3FD7EE)
#define AMT_DISABLE R8(0x3FDA0E)
#define AMT_INH_MON R8(0x3FDA3D)
#define TQ_LOSS     S16(0x3FCFDE)
/* Ausgaenge: Serienpfad AMT-Momentenerhoehung */
#define AMT_FAST    S16(0x3FD03A)
#define AMT_SLOW    S16(0x3FD03C)
#define AMT_ACT     R8(0x3FDA13)
#define AMT_REQ     R8(0x3FD645)
#define AMT_REQ_CAN R8(0x3FD63A)
#define AMT_GS      R8(0x3FD640)
#define AMT_STATE   R8(0x3FD639)
/* LC/NLS/RAL-Patch (nur gelesen) */
#define LC_SIG      R16(0x3FF740)
#define LC_STATE    R8(0x3FF744)
#define LC_RAL      R8(0x3FF753)
#define CAL_BN2000  R8(0xFFE44A25)

typedef struct {                 /* CAL 0x16B00 */
  u8 conf, trig, shift_en, pv_max, pv_tap, t_tap, t_cs, t_max;       /* 0..7  */
  u8 vs_min, vs_max, n_min, n_max, tco_min, t_lead, band, over;      /* 8..15 */
  u8 t_dly, tq_rise, tq_hold, tq_marg, t_fail, n_fail, t_tail, tol;   /* 16..23 */
  u16 ratio[6];          /* 24..35: 1/min je km/h x10, Gang 1..6; 0 = Gang nicht vorhanden */
  u8 magic;                                                           /* 36: 0x5A = Vorgaben vorhanden */
} cal_t;
#define C ((const volatile cal_t *)0xFFE56B00)

typedef struct {                 /* RAM 0x3FF840, nur bei lc_var_bn2000 = 0 */
  u16 sig, sig_inv;                       /* +0 */
  u8 state, block, cs_old, gear;          /* +4 state: 0 aus, 1 Gasstoss, 2 Nachlauf */
  u16 target, n_old;                      /* +8 */
  s16 rate, add;                          /* +12 rate x16 je 10 ms, add in Nm */
  u16 t_cs, t_act;                        /* +16 */
  u16 n_start; u8 t_tap, tap;             /* +20 */
  u8 armed, done, trig, count;            /* +24 */
  union {
    struct { u8 cand, stable; };          /* +28 Gangerkennung, nur eingekuppelt */
    u16 v;                                /* +28 Geschwindigkeit 1/128 km/h, nur bei getretener Kupplung */
  };
  u8 age; signed char acc;                /* +30 acc: 1/128 km/h je 10 ms, geglaettet */
} ram_t;
#define S ((volatile ram_t *)0x3FF840)
#define SIG 0x5A47
#define ACC_MAX  64     /* 0,5 km/h je 10 ms = 1,4 g: mehr ist ein blockierendes oder durchdrehendes Rad */
#define T_DELAY  2      /* Verzug des Signals in 10-ms-Schritten (Messfenster + Taskreihenfolge) */

/* block: warum gerade kein Gasstoss (fuers Log) */
enum { B_OK, B_OFF, B_CAR, B_DISABLE, B_CLUTCH, B_TIME, B_COND, B_GEAR, B_TARGET, B_TRIG, B_OTHER, B_NORISE, B_DONE };

/* Gang 1..6 aus Drehzahl/Geschwindigkeit, 0 = nichts passt. Unabhaengig von gear_ef,
   weil die Serientabelle je nach Datenstand beim 5. Gang endet. */
static u8 match_gear(unsigned n, unsigned vs)
{
  if (!vs) return 0;
  int k = n * 10 / vs, best = 0x7FFFFFFF;
  u8 gear = 0;
  for (u8 g = 0; g < 6; g++) {
    int r = C->ratio[g], d = k - r;
    if (d < 0) d = -d;
    if (r && d * 100 <= r * C->tol && d < best) { best = d; gear = g + 1; }
  }
  return gear;
}

static void release(void)
{
  if (!S->state) return;
  AMT_FAST = 0; AMT_SLOW = 0; AMT_ACT = 0; AMT_REQ = 0; AMT_REQ_CAN = 0; AMT_GS = 0; AMT_STATE = 0;
  S->state = 0; S->add = 0; S->t_act = 0;
}

/* Zieldrehzahl fuer Gang g, t Schritte zu je 10 ms voraus */
static int target_n(u8 g, int t)
{
  int v = S->v + S->acc * t, cap = C->n_max * 32;
  if (v < 0) v = 0;
  v = (int)((unsigned)v * C->ratio[g - 2] / 1280);
  return v > cap ? cap : v;
}

/* Signale fuer Serienpfad und Ebene 2 gemeinsam setzen */
static void drive(int tqi, int can)
{
  AMT_REQ_CAN = can; AMT_REQ = 1; AMT_STATE = 2; AMT_GS = 1; AMT_ACT = 1;
  AMT_FAST = tqi; AMT_SLOW = tqi;
}

static void tail(void)
{
  if (S->state != 1) return;
  if (!C->t_tail) { release(); return; }
  S->state = 2; S->t_act = 0; S->add = 0;
  AMT_FAST = 0; AMT_SLOW = 0;
}

void zg_task(void)
{
  if (CAL_BN2000) return;                 /* eigenes RAM dann nicht frei */
  if (S->sig != SIG || S->sig_inv != (u16)~SIG) {
    volatile u8 *p = (volatile u8 *)S;
    for (unsigned i = 0; i < sizeof(ram_t); i++) p[i] = 0;
    S->cs_old = 1;                        /* erst eine echte Flanke zaehlt */
    S->n_old = N_RPM;
    S->sig = SIG; S->sig_inv = (u16)~SIG;
  }
  u8 cs = LV_CS != 0, pv = PV, vs = VS, conf = C->conf;
  u16 n = N_RPM;
  int v = LV_ERR_VS ? VS_FIL : VS_SENS, a = LV_ERR_VS ? 0 : VS_ACC;
  if (a > ACC_MAX) a = ACC_MAX;
  if (a < -ACC_MAX) a = -ACC_MAX;
  a = S->acc * 3 + a;
  S->acc = (a + (a < 0 ? -2 : 2)) / 4;
  int d = (int)n - (int)S->n_old;
  S->n_old = n;
  int rate = (S->rate * 3 + d * 16) / 4;
  if (rate > 8000) rate = 8000;
  if (rate < -8000) rate = -8000;
  S->rate = rate;

  if (cs && !S->cs_old) {                 /* Kupplung getreten */
    S->armed = 1; S->done = 0; S->t_cs = 0; S->tap = 0;
    S->v = v;
  }
  if (cs) {                               /* Aenderung je Schritt begrenzen, damit das Ziel bei ABS nicht springt */
    int dv = v - (int)S->v;
    if (dv > ACC_MAX) dv = ACC_MAX;
    if (dv < -ACC_MAX) dv = -ACC_MAX;
    S->v = S->v + dv;
  }
  if (!cs && S->cs_old) { S->gear = 0; S->cand = 0; S->stable = 0; }   /* nach dem Einkuppeln neu erkennen */
  S->cs_old = cs;
  if (!cs && C->magic == 0x5A) {          /* eingekuppelt: Gang verfolgen, beim Kuppeln eingefroren */
    u8 g = match_gear(n, vs);
    if (g != S->cand) { S->cand = g; S->stable = 0; }
    else if (S->stable < 20) S->stable = S->stable + 1;
    if (g && S->stable >= 20) { S->gear = g; S->age = 0; }
    else if (S->age < 50) S->age = S->age + 1;
    else S->gear = 0;                     /* 0,5 s ohne passenden Gang (z. B. Leerlauf) */
  }
  if (!cs) { S->armed = 0; S->tap = 0; }
  else if (S->t_cs < 60000) S->t_cs = S->t_cs + 1;

  if (C->magic != 0x5A || conf == 0 || conf > 2) { release(); S->block = B_OFF; return; }
  if (LV_AT) { release(); S->block = B_CAR; return; }
  if (AMT_DISABLE || AMT_INH_MON) { release(); S->block = B_DISABLE; return; }

  if (S->state == 2) {                    /* Nachlauf: Freigabe halten, kein Moment */
    S->t_act = S->t_act + 1;
    if (S->t_act >= C->t_tail) release();
    else { AMT_FAST = 0; AMT_SLOW = 0; }
    return;
  }
  if (S->state == 1) {
    u16 t = S->t_act + 1; S->t_act = t;
    if (!cs || pv > C->pv_tap || vs < C->vs_min || vs > C->vs_max || t >= (u16)C->t_max
        || n > (u16)C->n_max * 32 + 500) { tail(); return; }
    int target = target_n(S->gear, T_DELAY), band = C->band * 8;   /* Ziel folgt dem bremsenden Fahrzeug */
    S->target = target;
    if (t == C->t_fail && (int)n - (int)S->n_start < C->n_fail * 8 && n + band < target) {
      S->block = B_NORISE; tail(); return;  /* Kupplung trennt nicht / Schalter haengt */
    }
  } else {
    /* Pedaltipp: bei getretener Kupplung Gas los, kurz antippen, wieder los */
    u8 tapped = 0;
    if (cs && S->armed) {
      if (S->tap == 0) { if (pv <= C->pv_max) S->tap = 1; }
      else if (S->tap == 1) { if (pv > C->pv_tap) { S->tap = 2; S->t_tap = 0; } }
      else {
        if (S->t_tap < 255) S->t_tap = S->t_tap + 1;
        if (pv <= C->pv_max) { tapped = S->t_tap <= C->t_tap; S->tap = 1; }
      }
    }
    if (!cs || !S->armed) { S->block = B_CLUTCH; return; }
    if (S->done) { if (S->block != B_NORISE) S->block = B_DONE; return; }
    if (S->t_cs > (u16)C->t_cs) { S->block = B_TIME; return; }
    if (conf == 2 && !LV_CRU) { S->block = B_OFF; return; }
    if (n < (u16)C->n_min * 32 || TCO < C->tco_min || vs < C->vs_min || vs > C->vs_max) { S->block = B_COND; return; }
    if (LC_SIG == 0x4C43 && (LC_STATE || LC_RAL)) { S->block = B_OTHER; return; }
    u8 g = S->gear;                       /* Gang vor dem Kuppeln */
    if (g < 2 || g > 6 || !(C->shift_en & (1 << (g - 2)))) { S->block = B_GEAR; return; }
    int target = target_n(g, T_DELAY);
    S->target = target;
    if (target < (int)n + C->band * 8) { S->block = B_TARGET; return; }
    u8 brake = (C->trig & 1) && g > 2 && LV_BLS && LV_BTS && pv <= C->pv_max && S->t_cs >= C->t_dly;
    u8 tap = (C->trig & 2) && tapped;
    if (!brake && !tap) { S->block = B_TRIG; return; }
    S->state = 1; S->done = 1; S->t_act = 0; S->n_start = n; S->trig = tap ? 2 : 1; S->count = S->count + 1;
  }

  /* Momentenvorgabe: Verlustmoment + Zuschlag, mit Vorhalt auf die Zieldrehzahl */
  int target = target_n(S->gear, T_DELAY + C->t_lead);   /* Ziel zum selben Zeitpunkt wie pred */
  int pred = (int)n + S->rate * C->t_lead / 16;
  int add = 0;
  if (pred < target - C->band * 8) add = C->tq_rise;
  else if (pred < target + C->over * 8) add = C->tq_hold;
  int loss = TQ_LOSS;
  if (loss < 0) loss = 0;
  int tqi = loss + add * 32;              /* 1/32 Nm */
  int can = ((tqi + (int)C->tq_marg * 32) * 256 + 400 * 32 - 1) / (400 * 32);
  if (can > 254) can = 254;               /* 255 = ungueltig */
  if (tqi > can * 50) tqi = can * 50;
  S->add = add; S->block = B_OK;
  drive(tqi, can);
}
