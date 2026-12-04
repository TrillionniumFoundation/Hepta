# Native scalar proof graph

The `multiversion_proof_graph` HIA module selects an actual public function
from Core JSON, checks the primitive scalar proof profile, orders its blocks,
and emits the original typed `HIABVP01` graph. It does not establish totality
or equivalence. The native proof owner must first run fresh structural Core
admission, then run the solver and independently replay any counterexample.

## Input and output

The entry has the six-word span ABI: input bytes and extent, mutable output
and extent, mutable work and extent. The source byte limit is 8 MiB. Supply
4 MiB output scratch and 32 MiB work for the whole admitted JSON domain;
the final graph can be smaller than the JSON duplicate-key preflight scratch.

The output's first word selects an original function-array index.
`UINT64_MAX` infers the function only when the document has exactly one.
`UINT64_MAX-1` selects a name whose byte length occupies output word 1 and
whose exact UTF-8 bytes begin at byte 16. Selection must resolve to an actual
public export. No selector carries an admitted or proved flag.

On success the return value is the graph byte count. Work words at bytes
40, 48 and 56 hold the selected original index, the decoded name's work
offset, and the name length. The name remains in the work view. Refusal
values are at least 4294967292.

Work words at bytes 64 and 72 identify the exact signature vector and its
word count. Each parameter type followed by each return type occupies one
eight-byte word: bool=1, unit=2, u8=3, u16=4, u32=5, u64=6, i8=7, i16=8,
i32=9, i64=10, usize=11 and isize=12. The graph itself preserves the
original bit-vector encoding; this additional metadata preserves exact
source-type equality, including usize versus u64 and isize versus i64.
Consumers must compare these exact signature words before translation
validation. The vector remains in the work view and is disjoint from the
returned name.

## Selection before profile checks

Two additional controls return a self-contained selection record without
rejecting an otherwise verified function for profile budgets or operations.
`UINT64_MAX-2` requests single-function inference and `UINT64_MAX-3`
requests the exact name at output byte 16 with length at byte 8. This mode
needs 8 MiB output scratch and 32 MiB work.

The `HIAPSL01` header is 128 bytes. Eight-byte words after the magic contain:
schema-qualified flag, original function count, selected index or UINT64_MAX,
public-scalar flag, parameter count, return count, name bytes, signature bytes,
and total record bytes. Bytes 80–127 are zero. The tail is the exact name
followed by parameter and return type IDs. Non-scalar types have ID zero in
a non-public preflight record. Missing or ambiguous selection returns exactly
128 bytes with an absent index and zero name/signature/public fields.

Preflight preserves signatures larger than the proof profile; the full profile
still applies its original limits. A translation owner first independently
verifies both Core documents, checks both schemas, infers a default only if
both documents have one function, resolves the same name on both sides, checks
both public entries and exact signatures, then profiles before and after.
The original API refusal order was checked in 100 complete native service
cases. No preflight field supplies proof truth or bypasses structural admission.

For freshly admitted input, a full-profile refusal writes a diagnostic code to
work byte 80 before returning 4294967292: 1 schema, 2 missing/ambiguous selection,
3 non-public scalar entry, 4 program budget, 5 signature budget, 6 effects,
7 declared types, 8 operations, 9 cyclic CFG, 10 unavailable private layout.
JSON/ABI failures do not promise this diagnostic field.

## Preserved proof profile

Core v1 through v7, primitive unit, Boolean and signed/unsigned integer
scalars, the original supported scalar operation set, and trap effects are
admitted by this graph stage. Calls, resources and floating-point values
remain outside this primitive profile. Limits match the original general
scalar profile: 128 blocks, 2048 operations, 32 parameters and 16 returns.
Acyclic ordering retains the original sorted initial queue and FIFO successor
order, including duplicate branch successors.

This is distinct from the existing bounded native Boolean fast solver.
The graph stage neither expands that solver's capacities nor treats its
resource refusal as a successful proof.

## Evidence

The accompanying qualification record pins the current emitted HIA source,
actual native flat image and the sealed native source compiler that produced
this image. The native compiler executes with an empty PATH.
477 source cases and 2864 selection/format controls matched the original
independent graph serializer byte for byte. Checks include the complete
general-profile boundary counts, signed and unsigned types, checked
operations, casts, branches, phi arguments, specialization candidates and
multiple public exports. The returned name and selected index were checked
against the original document on every successful call. The exact signature
vector was also compared to the original parameter and return types in all
2864 successful controls.

An additional 487 source cases / 1463 selection-only calls compare the exact
preflight record against independently verified original public entries and
signatures, including 2048 parameters and 257 returns before profile checks.

31 refusal controls cover selection, schema, operations, function shape,
cycles, malformed input and the source-byte boundary. An unreachable-cycle
fixture deliberately bypasses the old structural verifier because that
verifier already rejects unreachable blocks; it is not described as an
admitted source.

The current graph uses an exact-text hash index in the original reserved name
workspace. Each block clears only its active table, each collision compares
the complete decoded name, and duplicate private names retain the first
declaration. Slot and node identifiers remain full width. Oversized private
layouts retain the former linear lookup path. No graph wire bytes, public
profile limit or workspace requirement changed.

The shared admission and reference projector received matching scan
improvements. Their current source pins, original semantic checks, private
collision and minimum-workspace comparisons are in
[HIA_NATIVE_PROOF_LOOKUP.json](https://github.com/TrillionniumFoundation/Hepta/blob/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/HIA_NATIVE_PROOF_LOOKUP.json). Python authored source and ran independent
development comparisons; the emitted HIA components execute without Python.
Earlier failed development fixtures and build reports remain external
evidence until final closeout.

The complete native scalar proof service and multiversion runtime are
still separate integration obligations. This component record confers
neither execution authority nor a whole-runtime qualification.
