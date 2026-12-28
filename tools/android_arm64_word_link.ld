/* Static finite AArch64 observer; 64 KiB segment boundaries also admit 16 KiB pages. */
OUTPUT_FORMAT(elf64-littleaarch64)
OUTPUT_ARCH(aarch64)
ENTRY(_start)
PHDRS {
  text PT_LOAD FILEHDR PHDRS FLAGS(5);
  data PT_LOAD FLAGS(6);
  stack PT_GNU_STACK FLAGS(6);
}
SECTIONS {
  . = 0x400000 + SIZEOF_HEADERS;
  .hia_text ALIGN(16) : { __hia_text_start = .; core.o(.text) __hia_text_end = .; } :text
  .text ALIGN(16) : { KEEP(*(.text.start)) *(.text .text.*) } :text
  .rodata ALIGN(16) : { *(.rodata .rodata.*) } :text
  . = ALIGN(0x10000);
  .data ALIGN(16) : { *(.data .data.*) } :data
  .bss ALIGN(16) (NOLOAD) : { *(.bss .bss.*) *(COMMON) } :data
  /* REL/RELA have distinct ELF section types, including empty LLD internal
     sections. Keep their zero-size refusals separate from PROGBITS. */
  .unexpected_rel : { *(.rel.*) } :data
  .unexpected_rela : { *(.rela.*) } :data
  .unexpected : {
    *(.interp .dynamic .dynsym .dynstr .hash .gnu.hash)
    *(.plt .plt.* .got .got.*)
    *(.init .fini .init_array .init_array.* .fini_array .fini_array.*)
    *(.tdata .tdata.* .tbss .tbss.* .eh_frame .eh_frame.*)
  } :data
  /DISCARD/ : { *(.comment .note.GNU-stack .llvm_addrsig) }
  ASSERT(CONSTANT(MAXPAGESIZE) >= 0x4000, "require at least 16 KiB ELF page alignment")
  ASSERT(SIZEOF(.unexpected_rel) == 0, "no final REL relocations")
  ASSERT(SIZEOF(.unexpected_rela) == 0, "no final RELA relocations")
  ASSERT(SIZEOF(.unexpected) == 0, "no interpreter, dynamic linkage, constructors, TLS or unwind state")
  ASSERT(SIZEOF(.text) > 0, "nonempty ordinary executable text")
}
