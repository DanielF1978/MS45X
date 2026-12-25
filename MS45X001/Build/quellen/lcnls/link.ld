SECTIONS {
 .text 0xFFFE1000 : { *(.text.stubs) *(.text*) *libgcc.a:*(.text .text.*) *(.rodata*) }
 ASSERT(SIZEOF(.text) <= 0x1000, "Code zu gross")
 .data : { *(.data*) *(.bss*) }
}
