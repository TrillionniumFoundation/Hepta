# A Linux AArch64 process from a HIA image writer

[linux256.hepta](linux256.hepta) writes a complete 256-byte static ELF64
program. The HIA writer runs in Hepta's Core VM. Its input contains a
previously emitted AArch64 leaf from [the native front replay](../native-front.json)
and four single-byte choices. No C, assembler or linker creates the measured
ELF. Clang assembles a separate reference for the final 80 bytes, including
all instructions, the PC-relative call and both padding gaps.

This path exercises Linux process startup under QEMU user mode. It does
not establish a native hardware result, a general linker, a B3-built
writer, a proof for all possible entry operands or support for installing
ELF files on Android or iOS. The public backend and Worker are unchanged.

## Replay

Use a trusted Linux checkout with Python 3.14, Clang with AArch64 support,
QEMU user mode and sealable memfd. The source generator prints HIA text.
It does not take part in writing the measured ELF bytes.

```sh
set -eu
d=experiments/hia_pair_select8/arm64
out=$(mktemp -d)
python3 -I -B "$d/generate_linux256.py" > "$out/linux256.hepta"
cmp "$out/linux256.hepta" "$d/linux256.hepta"
python3 -I -B "$d/check_linux256.py" > "$out/linux256.json"
cmp "$out/linux256.json" "$d/linux256.json"
```

The final comparison requires identical tools. The driver records their
versions and executable digests. The [retained result](linux256.json)
was reproduced twice with byte-identical output on an x86-64 Linux host.
The tested harness used the 26 Python assembler and VM files from
[3b80fe5](https://github.com/TrillionniumFoundation/Hepta/tree/3b80fe54b40bfe546a98045f6d72f0372ae6197b/hepta)
in a fresh temporary directory. The SHA-256 of their compact sorted JSON
map from repository path to lowercase file SHA-256 was
`feadb21ef34d3c77d3c4494034e435305b9af66f79c5ff6efbdae91408477e49`.
The report binds the driver, generator, HIA source, Core, prior leaf
receipt and 192 individual requests, file digests and observed exits.

## Interface and layout

The 18 bytes are the relation number (eq, ne, lt, le, gt, ge), operand
order, 12-byte leaf, left operand, right operand, expected value and
layout. Except for the relation and leaf, every field must be zero or
one. The writer checks the complete instruction bytes against the
descriptor. It returns 0xffffffff for invalid input before any output
write and 0xfffffffe for an undersized output. On success it returns
256. The checks cover 301 invalid packets at capacities 0 and 264, all
capacities from 0 to 255 for one valid packet, and exact capacity and
eight spare bytes with two different initial fills for every valid case.

A single RX segment begins at 0x400000 with alignment 65536. The stack
has RW flags. The entry uses MOVZ and MOVK to set each word to either
45 or 0x8000002d. The two words have the same low byte. BL calls
`calculate`, RET uses X30, and the entry compares all of W0 to W2.
It requests Linux exit syscall 93 with 65 for a match and 64 otherwise.

| First code | Entry | BL | Signed byte displacement | Leaf | Return |
| --- | ---: | ---: | ---: | ---: | ---: |
| Entry | 176 | 192 | +48 | 240 | 196 |
| Leaf | 192 | 208 | −32 | 176 | 212 |

The driver requires both a complete byte match with an independent
serializer and an exact match to the Clang text before handing a sealed
file to QEMU. The matrix has 12 descriptors, four input pairs, correct
and deliberately incorrect expectations, and both layouts. It produced
96 matches and 96 mismatches, all with the specified exits and empty
output streams. Refused inputs never reach QEMU.
