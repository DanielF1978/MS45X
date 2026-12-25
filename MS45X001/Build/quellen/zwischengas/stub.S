.section .text.stubs,"ax"
.global zg_stub
# Hook 0x68614 (ersetzt lbz r12,lv_var_amt): nur beim Handschalter zg_task
zg_stub:
  stwu 1,-16(1); mflr 12; stw 12,20(1); stw 0,8(1)
  lbz 12,-0x41aa(13)
  cmpwi 12,0; bne 1f
  bl zg_task
1:lwz 12,20(1); mtlr 12; lwz 0,8(1); addi 1,1,16
  lbz 12,-0x41aa(13)
  blr
