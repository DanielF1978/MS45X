/* alternative table descriptors {values, axis} used while the idle actuator is switched off */
#include "regs.h"
.section d_data,"a"
.balign 4
.globl d_pv
d_pv:  .long 0xFFE40000+T_PV, 0xFFE44E1A
.globl d_amp
d_amp: .long 0xFFE4227F, 0xFFE489CC
.globl d_tia
d_tia: .long d_tiav, 0xFFE450C4
d_tiav: .byte 128,128,128,128,128,128,0,0
