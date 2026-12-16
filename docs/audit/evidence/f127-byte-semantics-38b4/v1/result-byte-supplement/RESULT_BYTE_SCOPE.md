# General result bytes and a second actual code-span binding

This is a supplement to byte-trace checkpoint
`a77ff77718c61baf62ff13882b47b4f24a0c2f8b`. It preserves every earlier
model, statement, source byte, successful and failed original attempt.

## General result-byte theorem

HiaF127ByteResult adds five kernel-checked lemmas. The only new Lean attempt,
byteresult001, returned zero under the original 60+3-second owner, with
complete cleanup and ECHILD. All five printed dependencies use only
propext, Classical.choice and Quot.sound; no additional axiom or admitted
proof is used. No target or product was executed.

The module proves the exact byte at each of the eight offsets in store8;
every bounded u32 value has zero bytes at offsets four through seven; and
the explicitly defined final result store has those zero upper bytes for
every call. The final theorem connects that equation to the actual 41-step
decoded successful execution under EntryReady, the actual source read and
the existing eight-byte range bound. It also retains the original values
of result bytes eight through fifteen. This adds a general byte-level
statement to the previous concrete instance; it does not weaken the
successful-execution premises or assert execution of an invalid call.

## Actual new inline8724 image

The separate standard-library-only reader bind_inline227.py reads the
already-produced object0, object1, linked ELF, inspect receipt and actual
frontend packet. It imports and invokes no project component. Full source
files and before/after physical records are retained in its RESULT.

The actual 724992-byte ELF is Git
`5f6cadc2e92a69654e2e44bad285881c1f266dd8`. The complete 263382-byte helper
text is byte-identical between object1 and linked image at linked offset
460192. Its single matching 227-byte span begins at helper offset 263155,
object file offset 263219, and linked file offset 723347, ending at 723574.
All 227 bytes equal the already-proved decoder bytes, Git
`a1c23c521c0db4dfc2c2275d04a728d528c7c845`. The helper text has no RELA
records, and the containing ELF load segment is declared executable and
not writable. These are file facts, not an assertion that a target was
mapped or run or that hardware permissions have been formally proved.

The complete object symbol table has no exported f127 symbol. The actual
assembly packet has 64 definitions ending in f127, but that source order
and the tail length are not used to claim a proved private-function offset.
source_function_to_private_offset_proved remains false. The established
relation is the unique actual byte span and the complete helper-text
equality; the emitter-order/private-offset bridge is a separate remaining
obligation. Existing conditional byte-trace theorems apply to those exact
bytes with their original premises, not automatically to the entire image.

The first exploratory print command assumed every ELF had a section table
and stopped with IndexError when this linked image correctly reported zero
section headers. It was not a qualification or product call. The frozen
reader instead parses ET_REL section tables and ET_EXEC program headers
separately; its single recorded execution passed. No old target operation
was repeated.

## Custody

The new checkpoint contains the complete byteresult001 inputs/outputs,
all prior attempts and the new pure-data binding reader/results. The full
manifest and content-addressed archive retain prior failures. All 809
locked tool files are reread with complete hashes and original resolved
physical records; previous models are compared with the prior checkpoint.
Neither the custody reader nor the ELF reader invokes Lean or any target.
