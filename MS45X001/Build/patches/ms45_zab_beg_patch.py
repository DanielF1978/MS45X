#!/usr/bin/env python3
"""Zuendausblendung fuer Siemens MS45.1, SW 457LO02S: am Drehzahlbegrenzer und bei AMT.
Prototyp, nicht am Fahrzeug getestet.
Code liegt im externen Flash ab 0xFFFE2000 (kombinierbar mit dem Boost-Patch).

Aufruf: python3 ms45_zab_beg_patch.py MPC.bin Flash.bin MPC_neu.bin Flash_neu.bin
Flash = ganzer externer Flash (1 MB, ab 0xFFF00000). Pruefsummen/Signatur werden NICHT korrigiert.
Author: Daniel_F."""
import struct,re,sys
def D(op,rt,ra,imm): return (op<<26)|(rt<<21)|(ra<<16)|(imm&0xffff)
def X(rt,ra,rb,xo,rc=0): return (31<<26)|(rt<<21)|(ra<<16)|(rb<<11)|(xo<<1)|rc
COND={'eq':(12,2),'ne':(4,2),'lt':(12,0),'ge':(4,0),'gt':(12,1),'le':(4,1)}
def assemble(lines,base,ext):
    lab={};ins=[];pc=base
    for l in lines:
        l=l.split('#')[0].strip()
        if not l: continue
        if l.endswith(':'): lab[l[:-1]]=pc; continue
        ins.append((pc,l)); pc+=4
    out=[];lab.update(ext)
    for pc,l in ins:
        m,_,a=l.partition(' ')
        a=[x.strip() for x in a.split(',') if x.strip()]
        R=lambda s:int(s[1:])
        N=lambda s:int(s,0)
        def mem(s):
            g=re.match(r'(.+)\((r\d+)\)$',s); return N(g[1]),R(g[2])
        if m in('lbz','stb','lhz','sth','lwz','stw','stwu','lmw','stmw'):
            op={'lwz':32,'lbz':34,'stw':36,'stwu':37,'stb':38,'lhz':40,'sth':44,'lmw':46,'stmw':47}[m]
            d,ra=mem(a[1]); w=D(op,R(a[0]),ra,d)
        elif m=='li': w=D(14,R(a[0]),0,N(a[1]))
        elif m=='lis': w=D(15,R(a[0]),0,N(a[1]))
        elif m=='addi': assert R(a[1])!=0; w=D(14,R(a[0]),R(a[1]),N(a[2]))
        elif m=='cmpwi': w=D(11,0,R(a[0]),N(a[1]))
        elif m=='cmplwi': w=D(10,0,R(a[0]),N(a[1]))
        elif m=='cmplw': w=X(0,R(a[0]),R(a[1]),32)
        elif m=='ori': w=D(24,R(a[1]),R(a[0]),N(a[2]))
        elif m=='andi.': w=D(28,R(a[1]),R(a[0]),N(a[2]))
        elif m=='subf': w=X(R(a[0]),R(a[1]),R(a[2]),40)
        elif m=='mflr': w=X(R(a[0]),8,0,339)
        elif m=='mtlr': w=X(R(a[0]),8,0,467)
        elif m=='mr': w=X(R(a[1]),R(a[0]),R(a[1]),444)
        elif m=='or': w=X(R(a[1]),R(a[0]),R(a[2]),444)
        elif m in('and','and.'): w=X(R(a[1]),R(a[0]),R(a[2]),28,m.endswith('.'))
        elif m=='andc': w=X(R(a[1]),R(a[0]),R(a[2]),60)
        elif m=='slw': w=X(R(a[1]),R(a[0]),R(a[2]),24)
        elif m=='srw': w=X(R(a[1]),R(a[0]),R(a[2]),536)
        elif m=='lbzx': w=X(R(a[0]),R(a[1]),R(a[2]),87)
        elif m=='lhzx': w=X(R(a[0]),R(a[1]),R(a[2]),279)
        elif m=='slwi': n=N(a[2]); w=(21<<26)|(R(a[1])<<21)|(R(a[0])<<16)|(n<<11)|(0<<6)|((31-n)<<1)
        elif m=='clrlwi': n=N(a[2]); w=(21<<26)|(R(a[1])<<21)|(R(a[0])<<16)|(n<<6)|(31<<1)
        elif m=='blr': w=0x4e800020
        elif m.startswith('b') and m.endswith('lr'):
            bo,bi=COND[m[1:-2]]; w=(19<<26)|(bo<<21)|(bi<<16)|(16<<1)
        elif m in('b','bl'):
            off=(lab[a[0]]-pc)&0xffffffff
            if off>=0x80000000: off-=1<<32
            assert -0x2000000<=off<0x2000000
            w=(18<<26)|(off&0x3fffffc)|(m=='bl')
        elif m[0]=='b' and m[1:] in COND:
            bo,bi=COND[m[1:]]; off=lab[a[0]]-pc; assert -0x8000<=off<0x8000
            w=(16<<26)|(bo<<21)|(bi<<16)|(off&0xfffc)
        else: raise ValueError(l)
        out.append(struct.pack('>I',w))
    return b''.join(out),lab,ins

CODE=0xFFFE2000; CODEOFS=CODE-0xFFF00000; CAL=0x15500; CALOFS=0x40000; CALRT=0xFFE40000+CAL
# r13-relative offsets (r13=0x4017F0)
V=dict(var_amt=-0x41aa,nr_pat=-0x3df7,amt_dec=-0x3dde,cru_main=-0x3d69,cru_act=-0x3d73,asr=-0x3df3,
 n_max=-0x406e,gs_dec=-0x3e1a,fcut_fast=-0x3df6,dcc_inc=-0x3deb,n32=-0x4073,segcyl=-0x4075,inh_igc=-0x3f46,
 inh_iv=-0x3efa,swi=-0x499e,
 sig=-0x2f06,chk=-0x2f05,dis=-0x2f04,skip=-0x2f03,cnt=-0x2f02,hold=-0x2f01,last=-0x2f00,cur=-0x2eff,own=-0x2efe,
 lst=-0x2efc,lcnt=-0x2efb,n=-0x4bec,thd=-0x4bd6)
C=dict(mode=0x5500,nmin=0x5501,max=0x5502,cru=0x5503,hold_c=0x5504,pat=0x5508,
 lmode=0x5520,lofs=0x5521,lhys=0x5522,lmax=0x5523,lnmin=0x5524)
SRC=r'''
init:
 lbz r12,{sig}(r13)
 cmpwi r12,0xA5
 bne init_clr
 lbz r12,{chk}(r13)
 cmpwi r12,0x5A
 beqlr
init_clr:
 li r12,0
 stb r12,{dis}(r13)
 stb r12,{skip}(r13)
 stb r12,{cnt}(r13)
 stb r12,{hold}(r13)
 stb r12,{last}(r13)
 stb r12,{cur}(r13)
 stb r12,{own}(r13)
 stb r12,{lst}(r13)
 stb r12,{lcnt}(r13)
 li r12,0xA5
 stb r12,{sig}(r13)
 li r12,0x5A
 stb r12,{chk}(r13)
 blr
# r3 = gewuenschte Zylindermaske (0 = keine Zuendausblendung)
want:
 li r3,0
 lis r11,-0x1b
 lbz r12,{lst}(r13)
 andi. r0,r12,0x40
 beq w_amt
 li r3,0x3F
 blr
w_amt:
 lbz r12,{c_mode}(r11)
 cmpwi r12,1
 bnelr
 lbz r12,{var_amt}(r13)
 cmpwi r12,0
 beqlr
 lbz r12,{amt_dec}(r13)
 cmpwi r12,0
 beqlr
 lbz r12,{n32}(r13)
 lbz r0,{c_nmin}(r11)
 cmplw r12,r0
 bltlr
 lbz r12,{c_cru}(r11)
 cmpwi r12,0
 beq w_nocru
 lbz r12,{cru_main}(r13)
 cmpwi r12,0
 beqlr
w_nocru:
 lbz r12,{cru_act}(r13)
 cmpwi r12,0
 bnelr
 lbz r12,{asr}(r13)
 cmpwi r12,0
 bnelr
 lbz r12,{n_max}(r13)
 cmpwi r12,0
 bnelr
 lbz r12,{gs_dec}(r13)
 cmpwi r12,0
 bnelr
 lbz r12,{fcut_fast}(r13)
 cmpwi r12,0
 bnelr
 lbz r12,{dcc_inc}(r13)
 cmpwi r12,0
 bnelr
 lbz r12,{nr_pat}(r13)
 cmpwi r12,0
 beqlr
 cmplwi r12,6
 bgtlr
 lbz r0,{c_max}(r11)
 cmpwi r0,0
 beq w_nomax
 lbz r9,{cnt}(r13)
 cmplw r9,r0
 bgelr
w_nomax:
 slwi r12,r12,1
 addi r11,r11,{c_pat}
 lhzx r3,r11,r12
 clrlwi r3,r3,26
 blr

# Begrenzer: Zustand je Segment. lst: Bit 6 = aktiv, Bit 7 = Limit erreicht, Bit 0..5 = Serienmuster
lim_upd:
 lis r11,-0x1b
 lbz r12,{c_lmode}(r11)
 cmpwi r12,1
 bne l_off
 lbz r12,{n32}(r13)
 lbz r0,{c_lnmin}(r11)
 cmplw r12,r0
 blt l_off
 lbz r12,{c_lofs}(r11)
 cmplwi r12,16
 bgt l_off
 slwi r12,r12,5
 lhz r10,{thd}(r13)
 subf r10,r12,r10
 lhz r9,{n}(r13)
 cmplw r9,r10
 bge l_cut
 lbz r12,{c_lhys}(r11)
 slwi r12,r12,3
 subf r10,r12,r10
 cmpwi r10,0
 blt l_off
 cmplw r9,r10
 blt l_off
 lbz r12,{lst}(r13)
 andi. r0,r12,0x40
 beqlr
l_cut:
 lbz r12,{lst}(r13)
 andi. r0,r12,0x80
 bnelr
 lbz r0,{c_lmax}(r11)
 cmpwi r0,0
 beq l_on
 lbz r9,{lcnt}(r13)
 cmplw r9,r0
 bge l_block
 addi r9,r9,1
 stb r9,{lcnt}(r13)
l_on:
 ori r12,r12,0x40
 stb r12,{lst}(r13)
 blr
l_block:
 clrlwi r12,r12,26
 ori r12,r12,0x80
 stb r12,{lst}(r13)
 blr
l_off:
 lbz r12,{lst}(r13)
 clrlwi r12,r12,26
 stb r12,{lst}(r13)
 li r12,0
 stb r12,{lcnt}(r13)
 blr

# Einspritzseite (ersetzt "sth r3,inh_swi_iv" bei 0x58C04). r3 = Seriemuster -> r3 = Muster fuer Injektoren
st_inj:
 stwu r1,-0x10(r1)
 mflr r0
 stw r0,0x14(r1)
 stw r3,8(r1)
 bl init
 bl want
 lwz r10,8(r1)
 cmpwi r3,0
 beq i_nm
 stb r3,{cur}(r13)
 lbz r12,{lst}(r13)
 andi. r0,r12,0x40
 beq i_amt
# Begrenzer: Injektoren bleiben wie Serie (auch deren harte Abschaltung)
 andi. r12,r12,0xC0
 clrlwi r0,r10,26
 or r12,r12,r0
 stb r12,{lst}(r13)
 stb r3,{last}(r13)
 or r3,r3,r10
 sth r3,{swi}(r13)
 li r12,2
 stb r12,{own}(r13)
 lis r11,-0x1b
 lbz r12,{c_hold_c}(r11)
 stb r12,{hold}(r13)
 mr r3,r10
 b i_ret
i_amt:
 sth r3,{swi}(r13)
 stb r3,{last}(r13)
 li r12,1
 stb r12,{own}(r13)
 lis r11,-0x1b
 lbz r12,{c_hold_c}(r11)
 stb r12,{hold}(r13)
 li r3,0
 b i_ret
i_nm:
 li r12,0
 stb r12,{cur}(r13)
 lbz r12,{hold}(r13)
 cmpwi r12,0
 beq i_fac
 cmpwi r10,0
 bne i_fac
 lbz r12,{last}(r13)
 sth r12,{swi}(r13)
 li r12,1
 stb r12,{own}(r13)
 li r3,0
 b i_ret
i_fac:
 li r12,0
 stb r12,{own}(r13)
 sth r10,{swi}(r13)
 mr r3,r10
i_ret:
 lwz r0,0x14(r1)
 mtlr r0
 addi r1,r1,0x10
 blr

# zweiter Schreiber von inh_iv (ersetzt "lhz r10,inh_swi_iv" bei 0x436E0)
st_inj2:
 lhz r10,{swi}(r13)
 lbz r12,{sig}(r13)
 cmpwi r12,0xA5
 bnelr
 lbz r12,{own}(r13)
 cmpwi r12,2
 beq j_lim
 cmpwi r12,1
 bnelr
 li r10,0
 blr
j_lim:
 lbz r10,{lst}(r13)
 clrlwi r10,r10,26
 blr

# Momentenmodell eff_scc_av (ersetzt "lbz r3,inh_iv" bei 0x43D54)
st_eff:
 lbz r3,{inh_iv}(r13)
 lbz r12,{sig}(r13)
 cmpwi r12,0xA5
 bnelr
 lbz r12,{cur}(r13)
 or r3,r3,r12
 blr

# Zuendungs-/Ladezeitdiagnose ueberspringen (ersetzt 0x346D0; r28 = Zylinder)
st_diag:
 lbz r12,{sig}(r13)
 cmpwi r12,0xA5
 bne d_orig
 li r12,1
 slw r12,r12,r28
 lbz r11,{skip}(r13)
 and. r12,r12,r11
 beq d_orig
 b diag_skip
d_orig:
 lhz r12,-0x26ea(r2)
 b diag_cont

# Segment (ersetzt "bl 0x34648" bei 0x33F28)
st_seg:
 stwu r1,-0x20(r1)
 mflr r0
 stw r0,0x24(r1)
 stmw r29,8(r1)
 bl diag_fn
 bl init
 lbz r12,{amt_dec}(r13)
 cmpwi r12,0
 beq s_rst
 lbz r12,{nr_pat}(r13)
 cmpwi r12,0
 bne s_keep
s_rst:
 li r12,0
 stb r12,{cnt}(r13)
s_keep:
 bl lim_upd
 bl want
 mr r31,r3
 lbz r29,{segcyl}(r13)
 cmplwi r29,5
 bgt s_end
 li r30,1
 slw r30,r30,r29
 and. r12,r31,r30
 beq s_off
 addi r12,r13,{inh_igc}
 lbzx r12,r12,r29
 cmpwi r12,0
 bne s_fac
 mr r3,r29
 li r4,1
 bl drv_set
 lbz r12,{dis}(r13)
 or r12,r12,r30
 stb r12,{dis}(r13)
 lbz r12,{skip}(r13)
 or r12,r12,r30
 stb r12,{skip}(r13)
 lbz r12,{cnt}(r13)
 cmpwi r12,255
 bge s_tail
 addi r12,r12,1
 stb r12,{cnt}(r13)
 b s_tail
s_fac:
 lbz r12,{dis}(r13)
 andc r12,r12,r30
 stb r12,{dis}(r13)
 b s_tail
s_off:
 lbz r12,{dis}(r13)
 and. r12,r12,r30
 beq s_dec
 mr r3,r29
 bl factory_apply
 lbz r12,{dis}(r13)
 andc r12,r12,r30
 stb r12,{dis}(r13)
 b s_tail
s_dec:
 lbz r12,{skip}(r13)
 andc r12,r12,r30
 stb r12,{skip}(r13)
s_tail:
 cmpwi r31,0
 beq s_h
 stb r31,{last}(r13)
 lis r11,-0x1b
 lbz r12,{c_hold_c}(r11)
 stb r12,{hold}(r13)
 b s_end
s_h:
 lbz r12,{hold}(r13)
 cmpwi r12,0
 beq s_end
 addi r12,r12,-1
 stb r12,{hold}(r13)
s_end:
 lmw r29,8(r1)
 lwz r0,0x24(r1)
 mtlr r0
 addi r1,r1,0x20
 blr
# Brenndauerdiagnose (ersetzt "lbzx r12,r12,r28" bei 0x353BC): selbst geschnittene Zylinder wie inh_igc
# behandeln. Nur r12 und cr0 (LC/NLS verkettet hier und braucht r11).
st_diag2:
 lbzx r12,r12,r28
 cmpwi r12,0
 bnelr
 lbz r12,{sig}(r13)
 cmpwi r12,0xA5
 bne d2_off
 lbz r12,{skip}(r13)
 srw r12,r12,r28
 clrlwi r12,r12,31
 blr
d2_off:
 li r12,0
 blr
'''
src=SRC.format(**V,**{'c_'+k:v for k,v in C.items()})
ext=dict(diag_skip=0x35390,diag_cont=0x346d4,diag_fn=0x34648,drv_set=0x1a024,factory_apply=0xfffcae5c)
code,lab,ins=assemble(SRC.format(**V,**{'c_'+k:v for k,v in C.items()}).split('\n'),CODE,
    dict(diag_skip=0x35390,diag_cont=0x346d4,diag_fn=0x34648,drv_set=0x1a024,factory_apply=0xfffcae5c))

def br(at,to,link):
    return struct.pack('>I',(18<<26)|((to-at)&0x3fffffc)|link)

# (Adresse, Ziel, mit Ruecksprung, erwartete Originalbytes)
HOOKS=[(0x33F28,'st_seg',1,'48000721'),(0x58C04,'st_inj',1,'b06db662'),(0x436E0,'st_inj2',1,'a14db662'),
       (0x43D54,'st_eff',1,'886dc106'),(0x346D0,'st_diag',0,'a182d916'),
       (0x353BC,'st_diag2',1,'7d8ce0ae')]
# Auslieferung: mode=0 (aus). Reihenfolge: mode, n_min/32, max, Tempomat-Hauptschalter noetig, Hold, 3x frei
CALDATA=bytes([0,47,30,1,12,0,0,0])+struct.pack('>7H',0x00,0x20,0x24,0x26,0x36,0x37,0x3F)
# Begrenzer ab 0x15520: mode=0 (aus), Offset x32, Hysterese x8, max. Zuendungen, n_min x32
CALB=0x15520; CALBDATA=bytes([0,4,8,100,156,0,0,0])

def main(mpc_in,ext_in,mpc_out,ext_out):
    mpc=bytearray(open(mpc_in,'rb').read()); ext_=bytearray(open(ext_in,'rb').read())
    if len(mpc)!=0x70000: sys.exit('MPC-Datei hat nicht 0x70000 Bytes')
    if len(ext_)!=0x100000: sys.exit('Zweite Datei muss der ganze externe Flash sein (1 MB)')
    for at,_,_,exp in HOOKS:
        if mpc[at:at+4]!=bytes.fromhex(exp): sys.exit(f'Originalbytes passen nicht bei {at:#x} (falscher Softwarestand oder schon gepatcht?)')
    areas=((CODEOFS,code,'Code'),(CALOFS+CAL,CALDATA,'CAL AMT'),(CALOFS+CALB,CALBDATA,'CAL Begrenzer'))
    for o,data,name in areas:
        if set(ext_[o:o+len(data)])!={255}: sys.exit(name+'-Bereich ist nicht leer')
    for at,name,link,_ in HOOKS:
        mpc[at:at+4]=br(at,lab[name],link)
        print(f'{at:#07x}: -> {br(at,lab[name],link).hex()}  ({name} @ {lab[name]:#x})')
    for o,data,_ in areas: ext_[o:o+len(data)]=data
    for name,data in ((mpc_out,mpc),(ext_out,ext_)):
        with open(name,'xb') as f: f.write(data)
    print(f'Code {CODE:#x}..{CODE+len(code)-1:#x}. ACHTUNG: Pruefsummen/Signatur sind NICHT korrigiert.')

if __name__=='__main__':
    if len(sys.argv)!=5: sys.exit('Aufruf: ms45_zab_beg_patch.py MPC.bin Flash.bin MPC_neu.bin Flash_neu.bin')
    main(*sys.argv[1:])
