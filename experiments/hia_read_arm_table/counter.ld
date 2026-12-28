ENTRY(rust_table)
SECTIONS {
  . = 0;
  .text : { *(.text) }
  .rodata : ALIGN(16) { *(.rodata*) }
  /DISCARD/ : { *(.eh_frame*) *(.comment) *(.note.GNU-stack) }
}
