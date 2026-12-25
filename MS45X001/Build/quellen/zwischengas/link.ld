SECTIONS {
 .text 0xFFFE8000 : { *(.text.stubs) *(.text*) *(.rodata*) }
 ASSERT(SIZEOF(.text) <= 0x1000, "Code zu gross")
 .data : { *(.data*) *(.bss*) }
}
