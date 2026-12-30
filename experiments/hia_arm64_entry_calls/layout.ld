/* Copyright 2026 TrillionniumFoundation
 * SPDX-License-Identifier: Apache-2.0
 * The private stack and packet are separate zero-initialized mappings.
 */
ENTRY(_start)
PHDRS
{
    code PT_LOAD FLAGS(5);
    stack PT_LOAD FLAGS(6);
    packet PT_LOAD FLAGS(6);
    noexec PT_GNU_STACK FLAGS(6);
}
SECTIONS
{
    .text 0x400000 : { *caller.o(.text) } :code
    .body 0x410000 : { *bound.o(.text) } :code
    .stack 0x800000 (NOLOAD) : { . += 0x800000; } :stack
    .packet 0x1000000 (NOLOAD) : { . += 0x800000; } :packet
    /DISCARD/ : { *(.comment) }
}
