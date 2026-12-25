.section .text.stubs,"ax"
.global st_task, st_iga, st_seg, st_diag, st_mis, st_diag2, st_fcut, st_lam, st_lscl, chain_task, chain_seg, chain_diag, chain_diag2
# Hook 0x52C0C: r3 = n_max_thd zurueckgeben
st_task:
  stwu 1,-16(1); mflr 0; stw 0,20(1)
  bl chain_task
  bl lc_task
  lhz 3,-0x4bd6(13)
  lwz 0,20(1); mtlr 0; addi 1,1,16; blr
chain_task:            # wird vom Patcher gesetzt (Serie oder Boost-Patch)
  lhz 3,-0x4bd6(13)
  blr
# Hook 0x41FA4: r3 = Zylinder, r4 = TPU-Zuendwinkel
st_iga:
  stwu 1,-16(1); mflr 0; stw 0,20(1); stw 3,8(1)
  bl lc_iga
  mr 4,3
  lwz 3,8(1); lwz 0,20(1); mtlr 0; addi 1,1,16
  b fw_set_iga
# Hook 0x33F28: je Segment
st_seg:
  stwu 1,-16(1); mflr 0; stw 0,20(1)
  bl chain_seg
  bl lc_segment
  lwz 0,20(1); mtlr 0; addi 1,1,16; blr
chain_seg:             # Serie oder ZAB-Patch
  b fw_diag_seg
  nop
# Hook 0x346D0: r28 = Zylinder; nur r11, r12, cr0
st_diag:
  lis 11,0x40; addi 11,11,-0x8C0
  lhz 12,0(11); cmplwi 12,0x4C43; bne chain_diag
  lbz 11,11(11)
  cmpwi 11,0; beq chain_diag
  b fw_diag_skip
  nop; nop
chain_diag:            # Serie oder ZAB-Patch
  lhz 12,-0x26ea(2)
  b fw_diag_cont
# Hook 0x2F2AC: nur r12 und cr0, LR bleibt
st_mis:
  lis 12,0x40; addi 12,12,-0x8C0
  lhz 12,0(12); cmplwi 12,0x4C43; bne 1f
  lis 12,0x40; lbz 12,-0x8C0+11(12)
  cmpwi 12,0; beq 1f
  lhz 12,-0x35fa(13); ori 12,12,0x40; sth 12,-0x35fa(13)
1:lbz 12,-0x73bb(2)
  b fw_mis_cont
# Hook 0x353BC: Brenndauer-Diagnose; r12 = lv_inh_igc[r28] oder "aktiv"; r11 frei
st_diag2:
  mflr 11
  bl chain_diag2
  mtlr 11
  cmpwi 12,0; bnelr
  lis 11,0x40; addi 11,11,-0x8C0
  lhz 12,0(11); cmplwi 12,0x4C43; bne 1f
  lbz 12,11(11)
  blr
1:li 12,0
  blr
# Hook 0x436DC: inh_cyc_iv = r3 | eigene Ausblendung; r11, r12, cr0 frei
st_fcut:
  lis 11,0x40; addi 11,11,-0x8C0
  lhz 12,0(11); cmplwi 12,0x4C43; bne 1f
  lbz 12,10(11)
  or 3,3,12
1:stb 3,-0x3ef9(13)
  blr
# Hook 0x51220: Lambdasollwert (hochaufgeloest in r31) nur anfetten; r12 frei
st_lam:
  lis 12,0x40; lhz 12,-0x8C0(12); cmplwi 12,0x4C43; bne 1f
  lis 12,0x40; lhz 12,-0x8C0+24(12)
  cmpwi 12,0; beq 1f
  slwi 12,12,4
  cmplw 12,31; bge 1f
  mr 31,12
1:stw 31,0xcc(30)
  blr
# Hook 0xFFF7BE58: r12 = lv_ind_fcut oder "Lambdaregelung aus"
st_lscl:
  lis 12,0x40; lhz 12,-0x8C0(12); cmplwi 12,0x4C43; bne 1f
  lis 12,0x40; lbz 12,-0x8C0+27(12)
  cmpwi 12,0; bnelr
1:lbz 12,-0x3ef8(13)
  blr
chain_diag2:           # Serie oder ZAB-Patch (r12 = lv_inh_igc[r28] oder ZAB-Schnitt; nur r12, cr0)
  lbzx 12,12,28
  blr
