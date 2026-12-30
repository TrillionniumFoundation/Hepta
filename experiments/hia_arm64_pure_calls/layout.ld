/* Copyright 2026 TrillionniumFoundation
   SPDX-License-Identifier: Apache-2.0 */
ENTRY(_start)
PHDRS
{
    rx PT_LOAD FLAGS(5);
    ro PT_LOAD FLAGS(4);
    stack PT_GNU_STACK FLAGS(6);
}
SECTIONS
{
    .driver  0x400000 : { caller.o(.text) } :rx
    .subject 0x400080 : { subject.o(.text) } :rx
    .samples 0x410000 : { caller.o(.samples) } :ro
    /DISCARD/ : { *(.comment) *(.note.GNU-stack) }
}
