SECTIONS { . = 0xFFFE9800; .text : { stub.o(.text.stub) *(.text*) *(.rodata*) } /DISCARD/ : { *(.comment) *(.note*) *(.gnu*) *(.eh_frame) } }
