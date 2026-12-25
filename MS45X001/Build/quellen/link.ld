SECTIONS {
 .text 0xFFFE7000 : { *(.text.stubs) *(.text*) *(.rodata*) *(d_data) }
 ASSERT(SIZEOF(.text) <= 0x1000, "Code zu gross")
 /DISCARD/ : { *(.comment) *(.gnu.attributes) *(.eh_frame) }
 .data : { *(.data*) *(.bss*) }
 ASSERT(SIZEOF(.data) == 0, "no RAM data allowed")
}
