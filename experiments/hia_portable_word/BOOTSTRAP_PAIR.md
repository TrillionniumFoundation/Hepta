# Reciprocal HIA tool builds on Linux

This optional extension of [the v2 experiment](BOOTSTRAP_V2.md) addresses
the x86-64 compiler's 16-argument edge limit without changing either
existing backend or either historical refusal. It checks which images
can be regenerated on both architectures. All AArch64 executions here
are under Linux QEMU user mode. The x86-64 child runs natively on Linux.

The saved [X](pair-X.json) and [FRAMES](pair-FRAMES.json) trials each
record 182 emulated invocations. They agree exactly apart from the seed
name and SHA-256. This extends the fixed 31-operation lineage. The wider
[existing cold path](../hia_a64_cold/) is a separate experiment.

## Replay

Use the base checkout, sibling files and pinned tools from the v2 replay.
Add the reviewed X or FRAMES assembler from [NATIVE_A64.md](NATIVE_A64.md).
Both accept the same command. Each run starts from a new private directory.

```sh
python3 -IB "$WORD/bootstrap_pair.py" --hepta "$ROOT" --compiler "$X" >pair-X.json
python3 -IB "$WORD/bootstrap_pair.py" --hepta "$ROOT" --compiler "$FRAMES" >pair-FRAMES.json
```

[bootstrap_pair_pins.json](bootstrap_pair_pins.json) records independently
predicted images. Before any flat x86-64 product can be invoked, it must
match the predeclared size and digest and the separate reference assembler
output in full. The runner uses the repository's existing
[qualification interface](../../tools/qualify_hia_selfhost.py) and
[disposable child](../../tools/hia_selfhost_child.py). The caller accepts
only the fixed seven products on this workload. The child is a test
harness with resource limits. It provides no general code sandbox.

## Why four blocks change

Function f4 in [the x86-64 compiler](../../examples/hia_bootstrap/selfhost.hepta)
limits edge arguments to 16. Both older AArch64 compiler sources pass
17 values on some edges of f1. The first such branch is in b5. The
[revised source](word_compiler16.hepta) carries only the record start,
omitting the redundant pointer to the first argument. Compare with
[word_compiler.hepta](word_compiler.hepta).

At the entry to the affected region, v84 is v58 plus 40 modulo 2^64.
The 40 bytes are the five u64 header fields. All eight incoming transfers
to b6, b7, b9, b10, b11 and b14 preserve this relation, including the loop
back-edge. Only b7, b10, b11 and b14 have too many parameters. Removing
the six incoming copies and four matching parameters preserves every use
after three local additions. Block b14 only forwarded the old parameter.
[bootstrap_pair.py](bootstrap_pair.py) checks these facts against both
verified Core graphs, including that every other instruction and
terminator is unchanged. This checks the specified local transformation.
The independent target comparisons provide separate concrete evidence.

## What the stages check

| Stage | Producer | Required result |
| --- | --- | --- |
| G0 through G4 | Existing v2 chain | Regenerate the previous tools and word products |
| X1 | Emulated G4 x86-64 backend | Seven flat images matching the native reference |
| X2 | Native X1 x86-64 backend | Reproduce the seven flat images byte for byte |
| A5 | Native X2 reader, revised compiler and writer | Twelve AArch64 objects, nine linked applications and tools |
| A6 | Emulated A5 reader, revised compiler and writer | Reproduce all twelve objects and the nine linked images |

A5 also regenerates the seven x86-64 images and the two known x86-64
word-tool ELF executables. The standalone word executables are compared
as bytes. Native invocation covers the fixed flat reader, compiler,
writer, v2 frontend, indenter, x86-64 backend and quotient probe. Both
A5 and A6 repeat the word workload and negative cases. The historical
sources still have to fail on the x86-64 compiler. Only the revised
source provides the paired route.

The full comparison includes verified source, packet, text and object
identities for both historical tools, the prior extended compiler and
the nine active roles. Eight linked AArch64 images are unchanged from
G4. The revised compiler has 87,636 bytes of AArch64 text and 99,002
bytes of flat x86-64 code. No speed claim follows from those sizes.

This remains a bounded compiler and toolchain experiment. Python performs
source admission, checks and orchestration. The hosted seeds, frame codec,
Linux startup encoding, LLD linkage, emulator and native qualification
child remain external. It changes no device, service or production
selection and supplies no universal safety or performance guarantee.
