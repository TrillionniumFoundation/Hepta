# Ordinary u64 SSA pairing in the direct x86-64 backend

The ordinary direct backend can combine two compatible u64 expression graphs
into SSE2 integer lanes. Selection uses verified SSA operations and dependencies.
There is no function-name, source-hash, byte predicate, buffer-size, scan kernel
or benchmark-template test. The existing explicit `scan_simd` profile remains
a separate implementation.

## Admitted arithmetic and scheduling

The first surface contains wrapping u64 addition/subtraction, bitwise
and/or/xor/not, and u64 shifts whose verified local constant count is in 0..63.
The existing Core shift semantics check the count and wrap left-shift results;
an invalid or dynamic count remains an ordinary scalar operation. Other widths,
signed values, multiplication, comparisons, casts, calls and memory operations
are not vector arithmetic in this implementation.

Each candidate pairs two distinct definitions with the same arithmetic action,
recursively follows compatible arguments, and treats incompatible arguments as
already-produced scalar leaves. Reconvergent DAG values are shared explicitly.
A scalar definition cannot receive incompatible pairings or also be a scalar
leaf inside the same group. External uses are materialized into their existing
locations. Independent lane results keep their original scalar ABI.

Before emission, the planner constructs the entire block schedule and the full
XMM allocation. Only known total scalar computations may wait for a paired
producer. A dependent trapping operation prevents the proposed schedule.
Independent trapping operations retain their order. No group crosses a write,
call, allocation, loan transition, owner transfer or destruction. The input
loads, addresses, widths, bounds checks and order are unchanged. SIMD packs
values from the existing scalar locations; it never replaces two input loads
with a wider access or infers contiguous addresses.

Analysis is bounded by 512 original operations per block, 256 pairing attempts,
64 discovered DAG nodes per candidate, and eight temporary XMM registers plus
one dedicated scratch register. Discovery is charged before recursive descent.
A complete register schedule must fit before any bytes are emitted. A local
instruction-count estimate leaves tiny or unprofitable groups scalar; the
estimate uses no benchmark timings. Failure to form an admitted schedule keeps
the original scalar implementation for that block.

## Owner boundaries

The original `Code` methods and `_Function.render` remain independent frozen
references. The ordinary `_Function` constructor chooses a separate derived
scheduling class only for a function with an admitted group. Its control-flow,
frame, ABI and trap scaffold is checked against the original render AST, with
only operation-block scheduling replaced. Explicit Core lowering and emitter
owners keep their existing control surface. Foreign subclasses do not inherit
the new scheduling policy.

The first integration leaves functions with explicit scalar register maps on
their original route. Such maps are validated against the original scalar
lifetimes; combining operations must not silently extend a physical-register
lifetime. Consequently the original eight-arm scan benchmark's `plan64` and
`plan128` arms retain their old register-plan lowering. Its `batch64` and
`batch128` arms can use generic pairing without changing the source algorithm.
This is a stated scope limit, not a performance result.

The ordinary byte owner directly emits the SSE2 bytes in `hia_simd_x64.py`.
The exact selected byte-only owner emits all of those bytes through HIA
commands 38/39. There is no hosted SIMD packing fallback after that selection.
Unknown subclasses and the distinct selected state/instruction owners are not
admitted to this new surface. This does not claim that scheduling or SIMD
operand admission itself has been moved into HIA.

The existing 64-byte packet, 80-byte output and 8-byte workspace stay unchanged.
The original scalar command IDs 1..37 and their validation remain intact.
Command 38 has ten closed register-operation variants. Command 39 has two
constant lane shifts and the fixed eight-byte high-lane extraction. Reserved
fields must be zero for the new commands; register, variant and shift bounds
are checked before any output/workspace mutation. The manifest continues to
bind exact HIA source bytes, so an older image is not admitted as this source.

## Source maps

Ordinary and source-mapped compilation emit the same optimized object. Each
fusion records all original operation identities and one actual shared byte
range. `shared_emission_groups` and the member nodes' `shared_emission` describe
the range owner and all members using primitive structural paths. The owner
node has the range; the other members have `no_code`, meaning no separate
scalar emission, and explicitly identify the shared emission. Queries return
the shared owner separately instead of inventing individual vector-lane byte
addresses. The original unique-path, disjoint-range, final rel32, actual ELF
section and source/object identity checks still apply. Module and composite
joins preserve and check this additional relationship.

## Reproducible verification

The source and ordinary native controls are part of the existing `hia-core`
workflow:

```sh
python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_simd_x64 tests.test_hia_u64_slp
```

The instruction witness compares 2,528 complete instructions against GNU `as`,
including both register banks and shift boundaries. Separate independent Core
packet tests cover the HIA producer and rejected packets without mutation.
The ordinary native controls compare arbitrary full-width inputs and varied
reconvergent DAGs to the independent VM, and exercise dynamic index aliases,
unaligned writes/reloads, branch edges, loop-carried permutations, a second-lane
bounds failure, writes before/after that failure, a protected page immediately
after an eight-byte load, and noncontiguous lanes separated by a protected page.
They are semantic controls, not a substitute for a workload benchmark.

The existing native machine-encoding component and caller gate also execute the
new instruction witness and ordinary SSA program with hosted scalar instruction
packing and hosted SIMD packing forbidden. A matching-source cold report is
required for formal evidence:

```sh
python -B tools/qualify_hia_machine_encoding_native_callers.py \
  --cold-report /absolute/current-cold.json \
  --evidence /absolute/new-encoding-callers
```

This change adds no speed threshold or performance claim. A new source commit
must complete the original cold budget and original full eight-arm workload
before any comparison is made. The historical results and their pins remain
historical evidence; they are not results for this implementation.
