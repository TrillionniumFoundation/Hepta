# HIAA64M2: detached ordinary ASCII multi-export ELF serializer — PARTIAL

Independent experimental HIA serializer of 1..16 unsorted ordinary
ASCII names of length1..128, same 2464B text, 4104B output and 8B
workspace caps as HIAA64M1. New explicit bounded packet (max4832):
eight LE64 fields magic HIAA64M2, version1, count, alignment, total
text length, total names length, zero, zero; count pairs of name
length and code length; concatenated original name bytes; exact
concatenated native code. Native preflight verifies all lengths,
canonical ordinary ASCII alphabet, aligned contiguous extents,
full geometry, duplicate names, exact object extent cap, no
unsupported relocation/import information before any store. Native
lexical comparison handles different lengths, prefix relationships,
case and underscore. For each original input symbol, compute rank
and predecessor name-byte count solely by native comparison against
all other original names. Native writes symbol/string entries in
rank order while preserving physical code order exactly. No host
sorting or host-generated target object. Existing HIAA64M1 and
HIAA64O1 unchanged. No generic relocations, local arbitrary symbols,
ordinary route, installation, loader/ownership or production changes.

New HIA source 9 functions/84 blocks/499 ops. Direct AArch64
manifest-bound object 68408B SHA
70b72eb9f4aa1667eec538081d0f4ec11f62b0e07be46f1312236049053eb7d4,
actual twice-identical linked native helper DSO132992B SHA
bb91b61a9e621bb1f8a72a4f11ff7fbd408ac5b5d3bbff010d68d57f95263526.
Independent 10 body spans, 67 internal BL and 9 GLIBC abort BL,
sole f0, GLIBC_2.17, original foreign1MiB ABI, RX/NX/RELRO/NOW.
Selected original stock formatting helpers exact source pinned.
Four bounded geometry/prefix-order UNSAT obligations. These are not
an all-program safety or general assembler/linker proof. Parent
#1723 raw native guest machine words and 1122 original source
all-input proofs replayed, with prior exact transcript comparison;
host only supplies raw typed packet, not ranked symbol entries.

Actual successful prefix: **30** native helper invocations and
complete byte-equal reference ELF outputs, 186 source-export
occurrences. Two actual source body families: original mixed
dag_/pressure_ source names in unsorted order and explicit
independent ordinary ASCII export aliases (not original source
labels) on the same exact raw prior guest-produced bodies,
including names of length1 and128, prefixes, case/underscore,
counts1/2/4/8/16, align16/32/64. Independent complete section,
symbol/string, preserved physical text order and source word
identity, exact native output/workspace and original actual guest
helper ABI/load guards. Each of 30 released original host+guest
dual-cap processes exited0 and no stderr.

**Original resource gate refused before helper execution on the
31st attempt (third planned family, g2-n1-a16)**. QEMU
allocate 134217728 bytes for jit buffer: Cannot allocate memory,
exit1, no readiness/stdout, no host gate readback or Y release,
no resulting output/workspace, native helper not invoked. The
original gate stopped the lane. No cap changes or retries. No
actual linked target observer entered: target ABI calls **0**;
14 further positive cases not attempted, all repeats/malformed
controls not attempted. The full planned original-cap harness and
its readback are provided as future source, not reported as passed.
readback_partial.py replays exact completed prefix and terminal
refusal without new target execution.

Actual archive contains the first 30 native outputs, source inputs,
terminal/guard receipts and the 31st unreleased process receipt,
canonical Core and identical linked helper. No physical execution,
target-runtime/whole self-host or production qualification. DENY_ALL.
