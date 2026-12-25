set -e
F="-O2 -mmultiple -mcpu=505 -msoft-float -ffreestanding -fno-pic -fno-pie -mno-sdata -ffixed-r2 -ffixed-r13 -fno-jump-tables -fno-asynchronous-unwind-tables -fno-builtin -fno-tree-loop-distribute-patterns -Wall"
powerpc-linux-gnu-gcc $F -c zg.c -o zg.o
powerpc-linux-gnu-gcc $F -c stub.S -o stub.o
powerpc-linux-gnu-ld -T link.ld -static -e zg_stub stub.o zg.o -o zg.elf
powerpc-linux-gnu-objcopy -O binary -j .text zg.elf code.bin
powerpc-linux-gnu-nm zg.elf | grep -i " d \| b " && echo "DATEN VORHANDEN" || true
ls -l code.bin
