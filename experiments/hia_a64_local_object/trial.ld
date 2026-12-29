SECTIONS
{
  . = 0x200000;
  .text : { caller.o(.text .text.*) }
  .local_text ALIGN(16) : { HIDDEN(trial_subject = .); subject.o(.text) }
  . = ALIGN(0x10000);
  .rodata : { *(.rodata .rodata.*) }
  . = ALIGN(0x10000);
  .data : { *(.data .data.*) }
  .bss : { *(.bss .bss.*) }
}
