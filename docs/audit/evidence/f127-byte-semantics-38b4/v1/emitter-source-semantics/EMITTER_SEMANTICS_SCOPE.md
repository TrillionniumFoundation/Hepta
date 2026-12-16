# Fixed emitter byte semantics and symbol successor arithmetic

## Result

Six new Lean modules define and check the byte semantics of the historical
object producer's relevant helper functions. The five proof modules contain
38 successful printed theorem dependency records. The generated definitions
module contains no new theorem. The proofs cover arbitrary input values in
the stated model, rather than a finite sample of word values.

The original HIA producer is
`e3b71fa442da4b67fffe3ef33875f86c86098b13`, with the complete 346599-byte
`current_budgeted_core_object.hepta` blob
`0c6bcb83bd05cb1aceb4ac8f896ca919627108c3`. The existing packet's source
`00497314c77a1858587cfc55431694d509295824` remains a separate identity.
This supplement is based on the preceding private-offset data checkpoint
[5bd4118c](https://github.com/TrillionniumFoundation/Hepta/commit/5bd4118cde88a289b2bd5ccc43b1f337677c0b51).

| Module | Actual role | Printed theorem records |
| --- | --- | ---: |
| `HiaEmitterPrimitivesSource` | All statements of f50/f51/f52/f53 translated into explicit bounded byte operations | 0 |
| `HiaEmitterPrimitives` | Eight-byte and four-byte writes, byte masks, address bounds and unchanged bytes outside the write window | 9 |
| `HiaEmitterReads` | All eight/four byte loads, word reconstruction and complete put/get roundtrips | 12 |
| `HiaEmitterLoop` | The eight-store f71 loop selected by f70; termination after nine loop-head visits, exact output and unchanged surrounding bytes | 3 |
| `HiaEmitterState` | Valid mode 0, 1 and 2 paths, the actual four-byte cursor, and cursor progress | 6 |
| `HiaEmitterSymbols` | Three emitted symbol words, exact value/size reads and immediate-definition successor arithmetic | 8 |

Successful runs used the unchanged 60-second Lean work limit and 3-second
cleanup allowance. Work times were 1.811573097 s for the definitions,
1.666483297 s for writes, 2.425013225 s for reads, 1.312785880 s for the loop,
1.463534651 s for state and 1.254746834 s for symbol arithmetic. Every one
returned zero with ECHILD and complete cleanup. These are mathematical
checker timings, not measurements of HIA or native code performance.

The 11 new Lean attempts include five retained failures: three write-proof
simplifier drafts, one loop draft using the wrong library lemma name, and a
symbol draft using Lean's reserved `section` keyword as an identifier. None
was selected as a successful proof. Their source, output modules if any,
stdout, stderr, owner records and all input records remain in the originals.
The 35 earlier mathematical attempts, including 16 failures, remain unchanged
in the parent history. This supplement does not repeat those earlier runs.

## Exact source relation

`extract_byte_primitives.py` consumes every statement of the four complete
one-block definitions f50/f51/f52/f53. It checks the exact function and block
signatures, SSA destinations, argument definitions and types, attributes,
literal shift bounds, store/load counts and return. It emits explicit Lean
definitions with sequential stores and reads; a source-data record preserves
both the HIA text and every parsed instruction. It does not execute HIA.

`check_emitter_paths.py` reads the complete f20/f70/f71 definitions and checks
the relevant control-flow edges by simultaneous SSA substitution. The eight
recorded slices cover f20's three f70 calls, f70's literal count 8, the mode 0
and 1 paths, mode 2 admission, the loop guard, one complete loop body and its
finish. The exact capacity tests, low-byte store, right shift, wrapped index
increment, phi argument order, and f52 cursor update must match the model.
The entire functions remain in the record, including the capacity-failure
recursion that is outside the proved success paths. The first seven-slice
record and its source are preserved alongside the eight-slice supplement.

The fixed runtime and opcode sources were separately read in full at the
historical producer commit. Their complete bytes equal the previously
recovered source capture. The runtime checks shift counts against the word
width, wraps left shifts, and uses the unsigned right shift. The catalog sets
`u64` and `usize` to 64 bits. The proofs retain these explicit semantics.
Their source identities and relevant source excerpts are recorded in
`RUNTIME_SEMANTICS_BINDING.json`.

The extractor, source-path reader and comparison with the hosted language
semantics are checked data transformations. They are not a kernel-verified
HIA parser, a general HIA interpreter, or a proof that a native compiler
preserves this source. Those distinctions remain necessary even when the
resulting mathematical model is accepted by Lean.

## What the new general theorems establish

For an in-bounds write of eight bytes, `actualPut64_exact` yields precisely
the little-endian store of the low 64 bits. The exact source-derived get
function then reconstructs any canonical unsigned 64-bit word. The four-byte
pair analogously reconstructs a canonical unsigned 32-bit word. All reads
use arbitrary byte variables, and writes preserve every byte outside their
specified window.

The f70 helper calls f71 with count 8. The loop model retains the wrapped
64-bit address and index operations. With the output window in bounds and
the buffer length no larger than the 64-bit address space, its eight stores
produce exactly `store8`. The ninth loop-head visit terminates. This logical
fuel counts loop-head visits; it is unrelated to an instruction, process or
performance budget.

The cursor is read and written through f53/f52, which are four-byte
operations. Consequently the success-path state theorem requires
`cursor + 8 < 2^32`. Using a 64-bit non-wrap condition alone would be
insufficient. The three-word symbol theorem requires `cursor + 24 < 2^32`
and 24 available output bytes. In mode 1 the output memory is unchanged;
mode 2 writes the eight-byte word; mode 0 returns without either update.
The cursor's four-byte encoding and subsequent read are included in the
state and symbol proofs.

For f20, the model emits header, value and size in their actual order. The
value at output cursor + 8 and size at cursor + 16 are recovered exactly.
Given `fileHeader <= start <= next` and `next < 2^64`, the source's unsigned
subtractions satisfy

```
value = start - fileHeader
size = next - start
value + size = next - fileHeader
```

The `next` in this equation is the start of the immediate next definition.
It is supplied by the already checked f21 rule; it does not mean the next
exported symbol. The arithmetic theorem is also instantiated at the original
data values: f126 has value 262898 and size 257, so the following private f127
starts at relative text offset 263155. Its 227-byte final file span remains
`[723347, 723574)`. The original full object/ELF data check supplies these
numbers and the exact byte identity; a closed arithmetic theorem does not
prove the identity of an external binary.

## Preconditions and remaining boundaries

The source model uses canonical unsigned words, 64-bit `usize`, buffer
relative addresses, and initialized byte values for successful loads. The
logical `Memory` type can also represent a missing initialized value; this
does not claim that a physical HIA load detects uninitialized memory.
Successful writes require the full window to be in bounds. The model's
failure result does not imply transactional rollback of a partially
completed source function.

Output and workspace are distinct logical buffers. These theorems do not
establish physical non-aliasing, live pointer validity, initialization of all
callers, or an installed runtime's borrow enforcement. The selected emit
model covers valid modes and the admitted capacity path. Unknown modes and
the slow capacity-failure recursion are not part of its claimed equivalence.

The symbolic reader and proof modules do not prove the full name parser,
all mutable emitter paths, whole-compiler refinement, loaded-code identity,
or hardware/OS behavior. No earlier f127 machine-code premise is removed.
The private starts f32/f33/f34/f116 remain unresolved by the old public
symbol metadata. The value of
`source_function_to_private_offset_proved` therefore remains false;
`source_function_to_private_offset_checked_under_emitter_contract` remains
true for the fixed actual artifact. The new result proves the specified
primitive and selected emitter source models under their stated premises.

There are zero new HIA, emitted-image or final-ELF executions. No full cold,
installed delivery, Runtime/MCP or platform qualification is granted here.
No assertion of absolute safety or performance superiority follows.

## Checker recovery and exact originals

The previous temporary Lean directory disappeared during environment
replacement. A new exclusive installation restored the same official
Lean 4.19.0 archive, SHA-256
`6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe`.
The installer and dependency lock were unchanged; TLS verification remained
enabled. The restoration used its existing 180-second work and 3-second
cleanup limits. Current identities were captured independently.

All 809 installed checker files, totaling 1112172193 bytes, were completely
hashed and compared with the existing content lock. Their current physical
identities, full hashes and modes were compared before and after every new
Lean invocation. All original source/import/owner records also remained
unchanged. Each attempt's exact working source and import copies are retained
and read back in full against those recorded originals. The working copies
were created by the recorded runner; their independent custody readback is
after the invocation and is not represented as a historical before-call
physical observation.

All 38 selected theorem records use only the standard allowed axioms
`propext`, `Classical.choice` and `Quot.sound`, or no axioms. No selected
theorem depends on `sorryAx`, `Lean.ofReduceBool` or `Lean.trustCompiler`.
The full failed streams are retained, including the incomplete-draft
`sorryAx` diagnostics that caused their rejection.

The new originals are content-deduplicated without discarding paths,
timestamps or failed attempts. The manifest maps every retained path to its
complete bytes, mode and fresh physical observation. Transport timestamps
are not inherited historical filesystem identities. The current compiler
dependency itself is reproducible from the complete official archive and
lock; its 1.1 GB installation is described by all 809 exact input records,
rather than bundled again as repository source.
