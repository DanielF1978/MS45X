/* HFM type switch: 0 = stock meter/curve, 1 = large meter (RS4) with own curve, 1/32 kg/h */
#include "regs.h"
.macro LB rt, off
  lis \rt, (0xFFE40000+\off)@ha
  lbz \rt, (0xFFE40000+\off)@l(\rt)
.endm
.section .text.stubs,"ax"
.globl hfm_curve
hfm_curve:                      /* 0x10F70: addi r10,r10,0x37f8 */
  LB 11, C_HFM_TYPE
  cmpwi cr7,11,1
  addi 10,10,0x37f8
  bne cr7,1f
  lis 10,(0xFFE40000+T_HFM)@ha
  addi 10,10,(0xFFE40000+T_HFM)@l
1: b fw_hfm_curve_ret
.macro AVG name, ret
.globl \name
\name:
  LB 10, C_HFM_TYPE
  cmpwi cr7,10,1
  beq cr7,1f
  rlwinm 11,11,1,15,30
  b \ret
1: rlwinm 11,11,0,16,31
  b \ret
.endm
AVG hfm_avg1, fw_avg1_ret
AVG hfm_avg2, fw_avg2_ret
.globl hfm_diag
hfm_diag:                       /* 0x4FCB4: lhz r10,c_maf_max_diag */
  LB 10, C_HFM_TYPE
  cmpwi cr7,10,1
  beq cr7,1f
  lhz 10,-0x2508(2)
  b fw_hfm_diag_ret
1: lis 10,(0xFFE40000+C_DIAG_BIG)@ha
  lhz 10,(0xFFE40000+C_DIAG_BIG)@l(10)
  b fw_hfm_diag_ret
