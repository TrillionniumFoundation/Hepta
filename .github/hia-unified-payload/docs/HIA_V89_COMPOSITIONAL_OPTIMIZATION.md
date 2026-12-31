# Compositional scalar optimization through Core v8/v9

`hepta.hia_optimization.verify_optimization` retains its primitive v1-v7
resource profile and explicit primitive v8/v9 scalar-only CFG profile. The
additional `hia.optimization.scalar-resource-relations.v8-v9.v1` profile
admits scalar rewrites in explicit primitive v8/v9 resource programs under an
unchanged whole-module interface, CFG and ordered resource/call skeleton.
Composite lowering and resource-operation rewrites are outside this profile.
Both complete programs first pass ordinary canonical Core admission.
The separate selected-function checker in
`hia_translation_validation` retains its v1-v7 qualification boundary.

## Resource relation and composition

At a matching block entry, corresponding scalar parameters are equal. Owner
roots correspond one-to-one and have equal byte contents; live loan graphs
have corresponding roots, parents, permissions and formal parameter origins.
Owned chains have corresponding ordered nodes and payload owners.
Allocation choices are coupled at the same ordered allocation attempts.

For each scalar segment, the counterexample query quantifies over every
incoming scalar value in its declared finite width. It checks the first trap
and, when neither side traps, all scalar arguments at the next barrier or
terminator. The exact instruction skeleton retains resource operands,
result names/types, attributes, call targets, CFG edges and terminators.

Every barrier belongs to a closed table in `hia_optimization_models.py`.
The table identifies its registry semantic rule; a new or changed rule has no
inherited qualification. Related resources and equal scalar arguments give
the same language trap or related resources and equal scalar results. Those
results become shared fresh symbols. This forgets relations between load
results and earlier scalars and adds no assumed input precondition.

Induction over matching barrier/CFG steps establishes this relation for every
finite execution prefix. Calls use the same checked interface and related
arguments; induction on a finite completed call tree includes recursive
calls. Equal branch conditions select the same unchanged edge. This argument
does not assume loop termination or authorize changing resource operations.
It is an explicit compositional argument under reviewed encoder/resource
semantics, not a machine-checked implementation soundness proof.

Registry discovery lists each profile independently, including its effects,
resource types, call composition and unproved backend and termination claims.
Agent receipts retain the exact selected profile, origins and model queries;
the receipt consumer derives the relation again from the actual admitted
programs and rejects a different or incomplete retained model. This does not
turn a stored receipt into execution authority.

## v8 returned loans

The relation includes each returned loan's original formal parameter identity,
not merely a same-typed or aliased buffer. Function signatures and complete
`return_loans` lists remain in the exact skeleton. The model receipt also
records normalized formal-origin contracts. Canonical admission checks
permissions, suspension, release order and the declared return origin.
A changed valid origin is an interface/resource rewrite and remains
`unknown`; a false origin is rejected by ordinary admission.

Tests execute mutable/shared returns, child loans, CFG renaming, recursive
returns, two aliased shared formals and swapped mutable origins. Candidates
contain real scalar rewrites; ordinary VM results and resource accounting
are compared with the originals.

## v9 word-memory model and backend relation

The four fixed-width byte operations are unchanged barriers. An unsigned
64-bit offset `o` and extent `n` admit an access exactly when
`o <= n && 8 <= n - o`. An independent SMT query compares this with the
nonwrapping 65-bit predicate `extend(o) + 8 <= extend(n)` for all inputs.
The byte-array model positions eight bytes explicitly. Stores replace those
eight bytes and retain the entire array on failure. Little- and big-endian
encodings are compared with a little-endian LLVM word access and explicit
byte swap. No new allocation or loan transition is introduced.

Each request containing word operations replays its universal model queries
before its program queries. Both consume the same policy deadline and count
budget. Queries/results remain in `model_obligations`; a model counterexample,
unknown, timeout or exhausted budget cannot grant admission. The model source
is included in checker identity and rechecked before native publication.

The model is tested against actual VM loads/stores at short extents, unaligned
accesses, high offsets, both byte orders and failing-store atomicity. Native
tests compile and call optimized artifacts, compare word bytes with an
independent old-byte oracle, and observe real bounds aborts. Object builds
bind exact x86-64, AArch64 and RV64 profiles; object construction does not
establish execution on another target.

Before publication, `build_optimized_native` checks that the native receipt's
Core identity, target, kind and exact v8/v9 profile match the proved candidate.
Existing final-byte, compiler/source identity and atomic-publication checks
remain required. Compiler, linker, loader and hardware correctness remain
assumptions. Reports retain false `backend_refinement_proved`,
`whole_language_soundness_proved` and `native_execution_qualified` claims.
VM ticks, wall-clock/solver cost and performance are outside this equivalence.

## Observation boundaries between Core and native proofs

The structural optimizer compares exact typed return values and the first
specified Core trap code. The supplied-ELF checker instead compares typed
returns or a nonreturning native abort, with preceding caller-memory effects,
memory bounds and SysV preservation. Its existing ABI does not carry distinct
Core trap codes. These are different relations.

For example, consider two unsigned single-function programs that return
their argument when it is nonzero. At zero, one takes an explicit
`overflow` trap and the other takes `division_by_zero`. The normal
returns agree, and an ELF implementing their common return/abort projection
can satisfy the independent machine relation for either program. This does
not establish strict Core equivalence: the zero input distinguishes the
two Core observations. In particular, two successful machine receipts
cannot replace the fresh Core proof required by `build_optimized_direct`.

The regression controls in `tests.test_hia_optimization_scalar_cfg`
exercise this distinction at the existing source and native boundaries.
The selected-function checker first supplies a replayed legacy
counterexample; its existing v1-v7 boundary still returns `unknown` for
v8/v9, even when a retained legacy receipt is given exact modern input
hashes. The modern structural checker also refuses the changed terminator.
The native control constructs one real object and linked ELF per modern
schema, submits the same immutable bytes for both Core programs, and
requires the complete original five machine obligations for each relation.
It then requires the normal optimized-build entry to reject publication
before emission. The test does not execute an aborting ELF or establish
native trap-code recovery.

These controls preserve the existing acceptance profiles. They do not
extend the selected-function encoder, establish full v8/v9 backend
refinement, or turn the finite recursive `prefix_verified` relation into
ordinary whole-program equivalence.

## Direct-build consumer scope

The smallest independently checked modern direct-build selection is an
explicit primitive v8/v9 program with one public unsigned/bool scalar
function, one result, at most six scalar ABI arguments, an acyclic CFG of
at most 16 blocks and 64 operations, and no calls, resources or composite
lowering. The Core rewrite must retain its exact interface and CFG and
pass the structural equivalence query. The default single-function
machine model admits its closed scalar operation set; signed values,
division/remainder, checked multiplication and checked shifts do not
inherit that selection. Checked shifts have a separate explicit
`safe-core-checked-shifts` selection.

For `machine_validation="safe-core"`, the publication consumer binds the
freshly computed result to the exact v2 supplied-ELF profile for v8 or v3
profile for v9, the complete original limits and claims, its single entry,
empty foreign-range contract, and the full ordered five obligations.
Both top-level Core identities and the complete subject identity must
match the actual proved Core, object and final ELF. A different profile,
range, entry, claim set or incomplete obligation list cannot be accepted
because its byte hashes happen to match. The existing absolute build
deadline, checker/solver identity rechecks and atomic publication checks
remain required.

The native regression mutates these result fields only after a real
independent validation has completed all five obligations. It requires the
normal consumer to refuse and leave no published output. This is a
consumer-contract check; it neither replaces the actual SMT queries nor
extends the machine or Core semantics.

## Replay

Install `z3-solver==4.15.4.0` and an actual host-matching Clang 20+.
With `CLANG` selecting that compiler, run:

```sh
python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_optimization \
  tests.test_hia_optimization_v89 \
  tests.test_hia_optimization_resource_agent \
  tests.test_hia_optimization_scalar_agent \
  tests.test_hia_optimization_scalar_cfg \
  tests.test_hia_optimization_scalar_llvm \
  tests.test_hia_optimization_source_inventory \
  tests.test_hia_returned_loan_interfaces
```

The strict gate refuses skipped tests. A changed schema header or serialized
producer receipt never substitutes for these checks.
