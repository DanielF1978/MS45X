set -e
F="-Os -mcpu=505 -msoft-float -ffreestanding -fno-pic -fno-pie -mno-sdata -ffixed-r2 -ffixed-r13 -fno-jump-tables -fno-asynchronous-unwind-tables -fno-builtin -fno-tree-loop-distribute-patterns -Wall -Wa,-mregnames"
SYMS="--defsym=fw_isa_init_ret=0xfffc1f2c --defsym=fw_isa_run_ret=0x501d0 --defsym=fw_map2d=0xd660 --defsym=fw_diag_skip=0x4fc9c --defsym=fw_diag_go=0x4fc78 --defsym=fw_amt_at_ret=0x4c210 --defsym=fw_amt_var_ret=0x4ce7c --defsym=fw_hfm_curve_ret=0x10f74 --defsym=fw_avg1_ret=0x2c6cc --defsym=fw_avg2_ret=0x2c6f4 --defsym=fw_hfm_diag_ret=0x4fcb8"
for v in std ext; do
  D=""; E=""; [ $v = ext ] && D="-DEXT" && E="--defsym=guard_next=0xfffe5000"
  for s in stubs hfm wrap desc; do powerpc-linux-gnu-gcc $F $D -c $s.S -o $v.$s.o; done
  powerpc-linux-gnu-gcc $F $D -c guard.c -o $v.guard.o
  H=""; [ $v = ext ] && H=$v.hfm.o || E="$E"
  [ $v = std ] && H=$v.hfm.o
  powerpc-linux-gnu-ld -T link.ld -static -e guard $SYMS $E $v.wrap.o $v.stubs.o $H $v.guard.o $v.desc.o -o $v.elf
  powerpc-linux-gnu-objcopy -O binary -j .text $v.elf $v.bin
  powerpc-linux-gnu-nm $v.elf | grep -vE " (fw_|__)" > $v.sym
done
wc -c std.bin ext.bin
