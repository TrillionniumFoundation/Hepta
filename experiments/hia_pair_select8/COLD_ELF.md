# Writing the pair8 ELF object in HIA

[elf_calculate8.hepta](elf_calculate8.hepta) implements a Linux x86-64
relocatable object writer in ordinary v1 assembly for primitive Core v8.
Its sole input is the eight-byte instruction sequence from the HIA pair8
encoder. The only exported symbol is `calculate`, a global function of
size eight at offset zero in `.text`.

## Scope and layout

The writer accepts the six unsigned comparison condition codes and two
complementary choices of the input registers. It checks all eight bytes,
including the register pairing. An invalid input returns 0xffffffff.
A valid input with insufficient output space returns 0xfffffffe. Both
checks precede any mutation.

The writer clears exactly the first 664 bytes, writes the fields and copies
the supplied instructions using `buffer.copy_range`. All nonzero values
stored in ELF metadata fields fit in their low byte for this fixed layout.
The cleared bytes supply the upper bytes of little-endian fields, null
entries, string terminators and padding. Section table addresses above
255 are computed as `usize`. The code contains no object blob, imported
template or host callback.

| Byte interval | Contents | HIA writer |
| --- | --- | --- |
| [0,64) | ELF64 ET_REL header with no program headers | f2 |
| [64,72) | 16-byte aligned executable text | f0 |
| [72,144) | Empty relocation payload followed by three symbol entries | f3 |
| [144,155) | Null string and calculate | f4 |
| [155,215) | Section names including .note.GNU-stack | f4, f5 |
| [215,216) | Alignment padding, empty stack note at offset 215 | f0 |
| [216,664) | Null header and six 64-byte section headers | f0, f6, f7 |

This specialization has no import or relocation support. Extending it to
larger objects requires multi-byte field encoding and a new layout check.

## Reproduction

Use a trusted Linux x86-64 checkout, Python 3.12, Z3 4.15.4 and GNU ld
2.44. Follow the [cold replay setup](COLD_NATIVE.md) for the original
report, evidence directory and independently recorded report digest.

```sh
d=experiments/hia_pair_select8
python -I -B "$d/test_cold_elf.py" -v
python -I -B "$d/cold_elf.py" --cold "$COLD" --cold-sha256 "$COLD_SHA256"
```

The [unit tests](test_cold_elf.py) compare every byte against the hosted
writer, decode the ELF fields separately, check untouched suffixes and
exercise all 664 short capacities for one valid body. They also check
the boundary at 663 for every valid body. Every successful VM call uses
464 steps and no heap allocations. Of the 768 one-bit changes to the
twelve original instruction strings, 28 produce another listed string.
The other 740 must leave the output unchanged and return an error.

The [native run](cold_elf.py) reuses cold compiler admission from
[cold_native.py](cold_native.py). The HIA writer itself is pinned separately
as a new consumer of that compiler. Its source is independently assembled
to confirm the expected Core identity. The writer executable comes directly
from B3. The encoder and writer must each build identically with workspace
fills 0 and 90. The resulting executables are pinned before use. Each
invocation uses a fresh sealed process.

For every input Core the native encoder supplies the instruction bytes.
The native writer returns the ET_REL bytes that GNU ld actually receives.
The experiment checks a pinned prior object identity before linking.
It checks the linked image against the prior identity, binds executable
text to the object and verifies all five Safe Core obligations on the
new pair. Only then does a separate hosted control call the original
`_link` helper and compare both complete files byte for byte.

The [recorded replay](cold-elf.json) contains twelve validated pairs,
sixteen malformed input refusals by the native writer and the source,
tool and query hashes. The compiler support manifest comes from the
successful e34644b cold run. Fresh cold reports will change the receipt
hashes. The evidence covers this fixed encoder and writer. Python still
orchestrates source admission, descriptor selection, process supervision
and validation. GNU ld remains the linker. The experiment never loads
the generated scalar library and leaves the default producer and Agent
installation unchanged.
