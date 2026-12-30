# Independent check of the measured two-byte scanner loop

[verify.py](verify.py) reads an existing x86-64 relocatable object and
shared library, the [HIA workload](../hia_state_workloads/tasks.hepta)
and the [measurement](../hia_leaf_pairs/results.json). It consumes the
actual instruction and table bytes without importing Hepta, invoking the
producer, loading the shared library or running the supplied code.
The [retained report](result.json) was identical for the original two
measurement artifacts and a fresh rebuild. Reproduction stores no binaries
in this directory.

## Which bytes are checked

[The ELF reader](image.py) resolves the local scanner and the exported
`json_marks` function from each symbol table. It checks the call relocation
and linked destination, executable mapping of the shared image, and
absence of relocations touching the checked ranges. The linked and object
ranges must match byte for byte. The report includes the two file offsets,
size and SHA-256 for every range. These offsets are relative to the
start of the object's text, with the upper end excluded.

| Object text range | Bytes | Role |
| --- | ---: | --- |
| `0x29a..0x3d3` | 313 | Header, eligibility, four pairs, backedge, tail read |
| `0x4ea..0x502` | 24 | Single-byte store, advance and exit |
| `0x538..0x54e` | 22 | Initial state and header exit |
| `0x840..0x1040` | 2,048 | Single-byte marks and successors |
| `0x1040..0x11040` | 65,536 | Little-endian pair to class |
| `0x11040..0x11a60` | 2,592 | Class and state to packed output |

A closed instruction reader recognizes the exact REX, opcode, ModRM
and SIB patterns. It resolves relative branches and RIP-relative
table bases. The model consumes the decoded displacements, shifts,
compare limits and increments. The two full-file digests must also
match the pinned historical measurement.

## What the check establishes

[The evaluator](model.py) reads both pure HIA arms directly from
`json_marks`. The pinned source fixes the surrounding loop and branch.
It checks 1,024 byte and state combinations for closure and equality with
the actual tail table. For each of 65,536 little-endian pairs in each of
four states, it compares the complete 64-bit lookup word with two successive
source steps. This checks 262,144 transitions, including all upper padding
bits. All 81 classes and 324 packed words occur. State 3 is an additional
closed case beyond the source's valid seed range of 0–2.

Five Z3 checks use 64-bit unsigned index arithmetic. Each premise must
be satisfiable and its conjunction with the negated claim unsatisfiable.

1. The bulk guard is equivalent to at least eight bytes remaining, equal
   lengths and a state below four.
2. Each of the eight offsets lies in both buffers. The index increases by
   eight without wrapping. The backedge admits exactly another full group.
3. All table offsets fit, and register shifts address the checked row.
4. Four linked packed transitions give all eight output bytes and the
   same final state as eight scalar steps. The symbolic transition is
   an arbitrary function from a two-bit state and byte to a two-bit
   successor and byte. The finite checks supply the concrete instance.
5. The remaining nonempty tail has fewer than eight bytes. Its next byte
   and carry agree with the source step, and the index increases by one.

The local invariant assumes the register assignment at the loop boundary,
equal lengths, an index at most the length and a state below four.
Source and destination must be live, accessible, nonoverlapping,
nonwrapping ranges, separate from code and tables. The image and inputs
must remain stable. Under those assumptions the header handles an empty
range, progress reduces the remaining byte count and closure permits the
next step. The state is tracked through entry to the common return block
at `0x502`. The caller, wrapper validation, prologue, return sequence,
out-of-domain fallback, histogram, OS loader and hardware remain outside
the proof. The decoder and its instruction semantics are hand-written.
The result applies to this fixed loop and source. It gives no general
compiler correctness or speed guarantee.

## Reproduction

The measured Linux x86-64 environment used Debian GCC 14.2.0 and GNU ld
2.44. Use Python with z3-solver 4.15.4 and its matching `z3` command.
The optional [rebuild](rebuild.py) is the only step that uses the HIA
producer and system linker. If the original `paired.o` and `paired.so`
are available, set `images` to their directory and skip that step.
A different linker can produce a different shared image. The checker
deliberately requires both measured digests.

~~~sh
set -eu
D=experiments/hia_leaf_pairs_verify
base=$(mktemp -d)
images="$base/images"
python -IB "$D/rebuild.py" "$images"
python -B "$D/verify.py" "$images" --queries "$base/queries" > "$base/result.json"
cmp "$base/result.json" "$D/result.json"
python -B "$D/controls.py" "$images"
for query in "$base"/queries/claim-*.smt2
do
    z3 -T:30 "$query" > "$base/answer"
    printf 'sat\nunsat\n' | cmp - "$base/answer"
done
~~~

[The controls](controls.py) reject 28 in-memory mutations. They check
instruction operands, guard arithmetic, mark and carry shifts, data tables,
branch and call targets, relocations and receipt identity. Several controls
invoke the semantic checks directly, so a digest mismatch cannot account
for their rejection. One changes the same packed word in both supplied
images. The checker rejects it against the source transitions before
checking the whole-file digests. The controls never execute mutated bytes.
