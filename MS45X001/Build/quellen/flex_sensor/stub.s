# Tabelle feste Einspruenge (je 4 Byte) ab Codeanfang
    .section .text.stub,"ax"
    .globl _start
_start:
    b tick          # +0x00 ersetzt "bl 0x55E08" (10-ms-Task)
    b raw           # +0x04 ersetzt "lhz r4,-0x16(r28)" im Flex-Code
    b norm          # +0x08 ersetzt "lbz r4,-0x1c(r28)" im Flex-Code
    b gen           # +0x0C ersetzt "li r11,1" (Generator-Teilnehmer)
    b oil           # +0x10 ersetzt "lbz r11,c_conf_oil_level_sens"
    b tpu           # +0x14 ersetzt "lis r3,0x30" im TPU-Lader

tick:
    stwu 1,-0x20(1)
    mflr 0
    stw  0,0x24(1)
    bla  0x55E08
    stw  3,8(1)
    stw  4,12(1)
    bl   ffs_tick
    lwz  3,8(1)
    lwz  4,12(1)
    lwz  0,0x24(1)
    mtlr 0
    addi 1,1,0x20
    blr

raw:                    # r3 = ADC rein/raus; r27-r30, cr2 bleiben
    stwu 1,-0x20(1)
    mflr 0
    stw  0,0x24(1)
    bl   ffs_raw
    lwz  0,0x24(1)
    mtlr 0
    addi 1,1,0x20
    lhz  4,-0x16(28)
    blr

norm:                   # r4 = c_conf_ff != 0 ? 1 : 0
    lbz  4,-0x1c(28)
    cmpwi 4,0
    beqlr
    li   4,1
    blr

gen:
    lis  11,0xFFE5
    lbz  11,0x5D00(11)
    cmpwi 7,11,2
    li   11,1
    bnelr 7
    li   11,0
    blr

oil:
    lis  11,0xFFE5
    lbz  11,0x5D00(11)
    cmpwi 7,11,2
    lbz  11,-0x6a8b(2)
    bnelr 7
    li   11,0
    blr

tpu:                    # Mikrocode liegt frisch im DPTRAM, TPU-Emulation noch aus
    lis  3,0xFFF5
    lbz  3,0x5D00(3)    # CAL direkt aus dem Flash
    cmpwi 7,3,2
    bne  7,1f
    lis  3,0xB34C
    ori  3,3,0xFEFF
    lis  4,0x30
    stw  3,0x2D64(4)    # Funktion 11, Wort 0x359
1:  lis  3,0x30
    blr

    .globl cfg_pw_low
cfg_pw_low:
    .long 0
