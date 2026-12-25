/* MS45X001 core stubs. All compares on cr7. CAL mirror 0xFFE40000. */
#include "regs.h"
.macro LB rt, off
  lis \rt, (0xFFE40000+\off)@ha
  lbz \rt, (0xFFE40000+\off)@l(\rt)
.endm
.section .text.stubs,"ax"

/* ---- idle actuator off switch ---- */
.globl isa_init
isa_init:                       /* 0xFFFC1F28: lbz r11,lc_isa_ena */
  LB 11, C_ISA_OFF
  cmpwi cr7,11,1
  lbz 11,-0x3638(2)
  bne cr7,1f
  li 11,0
1: b fw_isa_init_ret
.globl isa_run
isa_run:                        /* 0x501CC: lbz r9,lc_isa_ena */
  LB 9, C_ISA_OFF
  cmpwi cr7,9,1
  lbz 9,-0x3638(2)
  bne cr7,1f
  li 9,0
1: b fw_isa_run_ret
.globl isa_map_at
isa_map_at:                     /* 0x634FC: bl 0xd660 */
  LB 12, C_ISA_OFF
  cmpwi cr7,12,1
  bne cr7,1f
  lis 3,(0xFFE40000+T_AT)@ha
  addi 3,3,(0xFFE40000+T_AT)@l
1: b fw_map2d
.globl isa_map_mt
isa_map_mt:                     /* 0x63510: bl 0xd660 */
  LB 12, C_ISA_OFF
  cmpwi cr7,12,1
  bne cr7,1f
  lis 3,(0xFFE40000+T_MT)@ha
  addi 3,3,(0xFFE40000+T_MT)@l
1: b fw_map2d
.macro DESC name, orig, alt
.globl \name
\name:
  LB 12, C_ISA_OFF
  cmpwi cr7,12,1
  li 3,\orig
  bnelr cr7
  lis 3,\alt@ha
  addi 3,3,\alt@l
  blr
.endm
DESC isa_pv,  0x1fd0, d_pv
DESC isa_amp, 0x1fe4, d_amp
DESC isa_tia, 0x3128, d_tia

/* ---- air mass meter diagnosis at idle when actuator is off ---- */
.globl maf_diag
maf_diag:                       /* 0x4FC74: ble 0x4FC9C */
  bgt cr0,1f
  lbz 12,-0x40e6(13)            /* lv_isa_ena */
  cmpwi cr7,12,0
  beq cr7,1f
  b fw_diag_skip
1: b fw_diag_go

/* ---- AMT: 0x43D has priority over 0x43F ---- */
.globl amt_at
amt_at:                         /* 0x4C20C */
  LB 11, C_AMT_PRIO
  cmpwi cr7,11,1
  lbz 12,-0x41d5(13)
  bne cr7,1f
  lbz 11,-0x41aa(13)
  or 12,12,11
1: b fw_amt_at_ret
.globl amt_var
amt_var:                        /* 0x4CE78 */
  LB 11, C_AMT_PRIO
  cmpwi cr7,11,1
  bne cr7,1f
  li 11,0
  stb 11,-0x41d5(13)
1: addi 5,13,-0x3acc
  b fw_amt_var_ret
