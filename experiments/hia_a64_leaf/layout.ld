ENTRY(_start)
PHDRS {
  code PT_LOAD FILEHDR PHDRS FLAGS(5);
  data PT_LOAD FLAGS(6);
  stack PT_GNU_STACK FLAGS(6);
}
SECTIONS {
  . = 0x400000 + SIZEOF_HEADERS;
  .text : { *(.text) } :code
  . = 0x500000;
  .bss (NOLOAD) : { *(.bss) } :data
  /DISCARD/ : { *(.comment) *(.note*) }
}
