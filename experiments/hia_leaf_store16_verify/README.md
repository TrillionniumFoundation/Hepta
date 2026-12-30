# Checking the four 16-bit stores in the measured scanner

[verify16.py](verify16.py) consumes `store16.o` and `store16.so` as data.
It checks their identity against the [measurement](../hia_leaf_store16/results.json)
and reads the [HIA source](../hia_state_workloads/tasks.hepta). The
[report](result.json) was identical on the original measured files and a
fresh rebuild. Verification imports no backend and executes no input image.

## Byte coverage

[The reader](image16.py) resolves the two function symbols, verifies the
object call relocation and linked call target, checks the linked RX mapping,
excludes relocations over checked regions, and compares these ranges in both
images. Table and branch destinations are decoded in the new layout. The
report records both file offsets, lengths and hashes. Ranges here are
relative to the start of object text and exclude the upper bound.

| Range | Bytes | Checked contents |
| --- | ---: | --- |
| `0x29a..0x3a7` | 269 | Guard, full loop, backedge and tail read |
| `0x4be..0x4e0` | 34 | Tail write, advance, exit and first two result instructions |
| `0x50c..0x522` | 22 | Initialization and header exit |
| `0x800..0x1000` | 2,048 | Single-byte marks and states |
| `0x1000..0x11000` | 65,536 | Word to class |
| `0x11000..0x11a20` | 2,592 | Class and state to packed row |

At offsets `0x2f6`, `0x316`, `0x336` and `0x356` the reader requires the
operand-size prefix, REX, opcode, ModRM and SIB `66 47 89 44 3d` and decodes
a signed byte displacement. This is a little-endian store of the low 16
bits of R8 to `[r13+r15+disp8]`. R8 subsequently shifts right by the decoded
carry shift. The next pair read, scalar read or result move overwrites the
now unused RAX before any read of its previous value along the covered paths.

## Model

The [earlier checker](../hia_leaf_pairs_verify/README.md) and its report are
unchanged. The new reader reuses its byte-reading primitives. After checking
the actual addresses, only the three table payloads are rebased for the
existing [finite evaluator](../hia_leaf_pairs_verify/model.py). It checks the
source branch arms against all 1,024 single and 262,144 paired transitions,
including all 81 classes and 324 packed words. The existing five Z3 obligations
run on the newly decoded loop. They cover the guard, footprint and progress,
table addressing, eight marks with their carry, and the tail. The projected
second byte at displacement plus one uses bits 8 through 15 of the same R8.

A sixth Z3 obligation checks that projection. The initial byte array, all
four 64-bit R8 values and a probe address are arbitrary. For a word store,
the observed byte at the probe is selected from its low 16 bits by the
little-endian address difference. The reference performs eight individual
byte-array updates. The query checks equal final observations and preservation
outside the eight-byte destination interval. Addresses are expressed relative
to the group start, a bijective translation modulo 2^64. The group must fit
without wrapping. All six premises were satisfiable and each negated claim
was unsatisfiable under its premise.

[Controls](controls16.py) reject 35 changes. They include incorrect width,
registers, displacements, swapped destinations with an unchanged footprint,
a different carry, relocation overlap and changed table entries. Two model
controls alter the projection of the second byte and require a counterexample
from the memory query. Three tests edit both ELF files in the same way and
require the expected instruction, table or footprint rejection before the
whole-image hash comparison.

The proof starts at the scanner loop boundary with the assigned registers,
a valid index at most the common length and a state below four. State 3 is
an extra closed case beyond valid seeds 0 through 2. The byte ranges must be
live, stable, disjoint, nonwrapping, separate from code and tables, and
accessible for unaligned ordinary loads and stores. Only final bytes and
state are observed. Concurrency, faults, device memory, volatile operations,
intermediate visibility, timing and atomicity are outside the model. The
decoder, hand-written instruction semantics, ELF reader, evaluator and Z3
are trusted. This is local evidence for the fixed scanner. The caller,
wrapper checks, prologue, result-pointer validity, full return path, fallback,
histogram, loader and general compiler correctness remain outside the claim.

## Replay

From the checkout root use Linux x86-64, Debian GCC 14.2, GNU ld 2.44 and
z3-solver 4.15.4 with its matching `z3` command. Only the optional rebuild
uses the HIA producer and linker. To use existing artifacts, set `images`
to their directory and skip that step. Both file digests must match.

~~~sh
set -eu
D=experiments/hia_leaf_store16_verify
base=$(mktemp -d)
images="$base/images"
python -IB "$D/rebuild16.py" "$images"
python -B "$D/verify16.py" "$images" --queries "$base/queries" > "$base/result.json"
cmp "$base/result.json" "$D/result.json"
python -B "$D/controls16.py" "$images"
for query in "$base"/queries/claim-*.smt2
do
    z3 -T:30 "$query" > "$base/answer"
    printf 'sat\nunsat\n' | cmp - "$base/answer"
done
~~~
