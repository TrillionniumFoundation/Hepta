# Finite original memory events, scalar operands and physical actions

This layer connects every observed `buffer.load` and `buffer.store` in the
selected counted-call samples to both the scalar environments already used by
`HiaObservedVmComplete` and the action list already checked by
`HiaActualObservedHeap`. The original public VM, admission rules, source
programs, four input counts, step budgets, Lean binary and kernel limits stay
in place.

The conclusion remains finite. Source parsing, observation collection and
reflection of the accepted Core into Lean are checked Python components, not
a proved refinement of the Python evaluator. No theorem here establishes a
general heap implementation refinement, native ABI correctness or execution
authority. The broader correspondence obligations remain open.

## The concrete gap being addressed

The preceding physical bridge proves a `Complete` witness and a physical
resource/heap `Walk` from the same retained VM run. Its heap transitions use
actual read and write bytes. However, a conjunction of those two witnesses
does not itself say in Lean that a particular read index, returned byte or
written byte is the corresponding scalar slot of the `Complete` execution.

`HiaObservedMemoryEvents` adds that relation. It also records the original
tick event and physical effect index. The exporter refers to the existing
named scalar environments and physical transition theorems; it does not
substitute a second independently repeated table of operand values.

## Scalar slots and actual resources are different environments

The scalar `Complete` model deliberately projects resource-bearing SSA slots
to zero. These zeros remain opaque. They are never used as physical object
identities.

The new `State` has three components:

| Component | Meaning |
| --- | --- |
| `scalar` | The existing `HiaObservedVmComplete` environment for this original event. |
| `resources` | A separate `Nat → Option Nat` environment, indexed by the same accepted SSA slot numbering. |
| `physical` | The existing observed physical capability list and live-owner byte storage. |

`some id` in the resource environment comes only from the corresponding
actual frame snapshot. `none` denotes a scalar slot, a consumed resource slot
or an unbound slot. A missing binding cannot silently select physical object
zero. The admitted block's complete defined-slot list supplies the indexing,
and the original snapshot supplies every present identity.

Several borrowed parameters may contain the same physical identity. The
shared-loan sample actually exercises two distinct parameter slots containing
the same parent view. This resource environment therefore does not impose
injectivity on leaf parameter names. The previous root-checkpoint theorem's
injective renaming has a different scope and remains unchanged.

Appending a load's scalar output extends the finite resource table by
`none`. `resource_table_append_none` proves that this preserves the total
resource environment. Stores preserve it directly. Neither operation gains
an invented resource binding in undefined scalar padding.

## Selected instruction relation

For a load with resource slot `r`, index slot `i` and destination slot `d`,
`Step` requires all of the following:

1. The actual resource environment resolves `r` to `some physicalId`.
2. The resource environments before and after are equal.
3. The existing scalar relation permits only the declared output slot `d` to
   change.
4. The existing physical heap relation proves a read with arguments
   `physicalId`, `before.scalar i` and `after.scalar d`.

For a store with resource slot `r`, index slot `i` and value slot `v`, the
physical action instead uses `before.scalar i` and `before.scalar v`, and the
scalar relation permits no outputs to change. The original physical access
guard, active-parent rule, bounds check and exact byte update remain
premises of the underlying heap `Step`.

Thus a claimed load result is constrained by the original heap byte at the
original scalar index. A claimed store uses the original scalar value, and
the underlying transition fixes the complete resulting heap. These are
obligations in the generated Lean proof, in addition to the observer's
ordinary Python validation.

The parameterized model proves that a selected step preserves its scalar
footprint and resource bindings, has an actual physical action, and preserves
the prior heap safety invariant. A load returns a byte below 256 when the
pre-state is safe and leaves the physical state unchanged. A store's value is
below 256 and all owner byte-storage extents remain unchanged. The finite
load-bound proofs obtain pre-state safety from the existing physical `Walk`
prefix, starting from the checked empty state.

## Event positions and complete coverage

The exporter reflects the whole original tick sequence, including root
entry, leaf entry, calls, branch/jump terminators and returns. A primitive
event records its frame, block ordinal within that frame's accepted
function, operation position and, for a byte operation, its exact slot
descriptor. The event count is equated to the original `Complete` tick
count.

A separate anchor list records every actual physical effect. Ordinary
operations have a primitive anchor. A `_View` constructed while returning a
forwarded loan has the original return event and its original return slot.
It remains a distinct physical effect even when several effects share one
return tick. Call entry and call exit are not counted as extra primitive
heap operations.

`TraceAligned` checks the anchor/action cardinality, the event role and frame
of every anchor, and exact ordered coverage of all primitive source events.
For a returned-loan anchor, this relation only checks its return event and
slot range. Its complete origin, permission, construction timing and physical
meaning still depend on the preceding resource observer, validator and
heap-walk proof. `TraceAligned` alone is not a theorem of return semantics.

The additional finite relation in
[`HIA_OBSERVED_RETURNED_LOANS.md`](HIA_OBSERVED_RETURNED_LOANS.md) checks these
forwarded-return boundaries in the same full qualification proof. It binds
the accepted origin slot, actual parent, mutable/read borrow action, physical
prefix and sequential single-slot return-value update. The original
`TraceAligned` relation and all byte-event obligations remain unchanged.

Each `Coupled` occurrence additionally requires:

- The source event at its original tick index has the specified byte
  instruction, frame, block and operation position.
- The anchor at its original physical effect index identifies that same
  event and frame.
- The action at that index of the existing physical `Walk` is exactly the
  action computed from the original scalar and resource environments.
- The selected instruction `Step` holds for those environments and physical
  states.

The existence of the selected physical action is derived from `Step`. The
index equation cannot pass merely because two failed lookups both return
`none`. The model also derives that the event and both effect lookups are in
range.

`Covered` equates the ordered list of occurrence event IDs with all reflected
`buffer.load` and `buffer.store` event IDs. `AllCoupled` checks every listed
occurrence. The parameterized `every_memory_event_coupled` theorem combines
these facts to give a coupled occurrence for each such source event. In
reports, “all original memory events” means exactly these load/store events;
allocation, borrowing, ending loans and dropping owners retain their
existing physical `Walk` obligations.

`HiaObservedMemoryWalk.PhysicalAnchored` additionally connects an occurrence's
before- and after-states to the exact prefixes of the same final physical
action list. The exporter uses the original `walk_i` witness and proves that
its action list is the final list's `take i`. Named length equations and a
descending sequence of prefix equations reuse each original snoc definition
once. The checked memory step then derives the corresponding `take (i + 1)`
after-prefix. This prevents a separately valid physical step from standing
in for the states at another position in the selected Walk.

`AllAnchored` is composed over the same ordered memory occurrences and is
included in the finite `Complete`/`Walk` conclusion. The generic
`every_memory_event_anchored` theorem combines it with exact event coverage
and `AllCoupled`. These are explicit generated obligations; their presence
does not make the exporter or general VM implementation a proved refinement.

`HiaObservedMemoryEndpoints.EndpointUniqueness` strengthens that same physical
prefix result. It retains both prefix `Walk` witnesses and proves that any
`Walk` from the same initial state through either exact prefix has the same
recorded endpoint. The selected heap relation is deterministic when initial
capability names are unique. The producer obtains that premise from the
existing `sample_i_initial_safe` proof, using `safe.1.2.1`; it adds no new
execution premise or second observation.

Each `sample_i_memory_endpoints_unique` theorem applies
`endpoint_uniqueness_from_safe_initial` to that initial safety proof and the
same `sample_i_memory_anchored` list. The finite
`observed_memory_unique_walk_endpoints` theorem collects the member-wise
conclusion for all four original samples. Exact `Covered` event equality and
`AllCoupled` remain mandatory, so the generic
`every_memory_event_endpoint_uniqueness` theorem also transports the conclusion
to each original load/store event. The manifest records both original input
proof names and the aggregate. As before, its emitted obligations require a
successful kernel run before qualification.

## Observation representation checks

The physical validator now rejects Boolean representations in every
secondary integer reference before Python equality or list indexing can
treat `False` as zero or `True` as one. The checks cover event/frame indices,
operation/effect positions, snapshot references, owner-registry entries,
resource environment identities, forwarded-return slots and returned
resource identities.

Original operation arguments, results and returned values are also checked
against their admitted source types, in addition to their simultaneous
binding equalities. This prevents a Boolean from replacing an observed
integer merely because Python compares them as equal. These are retained
observation format checks. They do not change VM execution or Core
acceptance, and original budget and trap reports remain required controls.

## Qualification requirements and refusal controls

The existing counted-call gate retains its two original source cases and
scalar-return case, each with input counts `0`, `1`, `3` and `17`. Each case
constructs its scalar `Complete`, physical heap `Walk` and new memory
couplings from the same four fresh observations in one Lean source. The
ordinary public result must match, and the original one-tick-short failure
must still occur with the same report. All old positive and negative
controls remain mandatory.

The per-source proof budget remains two MiB. Each original finite case
retains one 60-second deadline and one-MiB combined output bound. Splitting
its declarations into modules does not reset either case budget. The
workflow's 15-minute limit is unchanged. Model and support-file hashes,
theorem inventories, allowed axioms, actual process outcomes and source
identity before and after are retained.

The complete same-run proof is now replayed through freshly compiled Lean
modules. The original complete source remains the size-bound denominator.
Only exact model bodies, original imports and original axiom queries are
relocated; every other byte belongs to an ordered interval ending at a
complete declaration. Namespace openings and local attributes are restored
at each interval boundary. The final audit checks every original query
exactly once and rejects any unexpected axiom or placeholder.

The fourteen fixed model modules are compiled in a new private directory by
the pinned kernel, without a persistent module cache. Their source and
compiled hashes, all finite-unit hashes and all kernel process results are
retained. The imported model inventory must equal the exact model bodies
present once each in the original complete source; extra available models
cannot silently expand the proof context. Cold compilation counts toward
the single whole-gate deadline.
All units and the final audit of each finite case share one 60-second and
one-MiB budget. Original refusal sources still run directly through the
original kernel runner, with its deadline limited by the same remaining
whole-gate budget. A timeout or a late zero exit cannot become a pass.
The final audit preserves all 120 original queries and adds the ten heap
determinism theorems, four endpoint theorems and one finite endpoint aggregate,
for 135 queries per complete source case.

Long-list obligations use checked append composition over groups of at most
32 original events. Every event, physical action, anchor and byte occurrence
retains its original position. The kernel checks each group's length and
lookups, the index offsets at append boundaries, the complete primitive and
byte-event coverage, and the composition of all individual couplings.
The action-list equality is proved from the actual existing `Walk` action
definitions, with an explicit equation for every original append.

The generated proof uses local reducibility hints on action-prefix
names to keep the elaborator from expanding the entire historical
append chain while inferring each intermediate equality. The proof unfolds
each required original definition explicitly. Those definitions and their
equations remain subject to kernel checking, and the hints end with the
generated namespace. The original recursion-depth, heartbeat, wall-time and
byte limits remain unchanged.

An additional local control basis uses the original one-cycle observation
from the mandatory positives. It preserves exact existing scalar `Env` and
`OpRun` declarations for the relevant byte operations, checks the entire
one-cycle physical `Walk`, and checks its byte couplings. This extra basis
does not claim a separate completed scalar program and does not replace any
of the twelve full positive observations. Every selected declaration is
recorded by identity.

The new refusal controls change a store's value slot, a load's index slot,
an actual resource slot, a source load-result slot, an event's effect index,
claim coverage with a list omitting its first original byte event, or replace
the original physical Walk prefix with the following prefix. The
coverage control retains the original source table and all previously
checked append and lookup equations. Each control retains
the checked positive prefix through the changed declaration. A control is
accepted as a refusal only when the original kernel terminates with an
error, does not time out, and reports every error inside that one declared
boundary. A timeout, malformed prefix or unrelated earlier proof failure is
not evidence that a wrong correspondence was rejected.

The generated manifests initially say `kernel_checked: false`. Only the
qualifier's retained successful process and exact theorem/axiom inventory
establish that the particular emitted proof was checked. Cached observations,
diagnostic prefixes and performance experiments retain their separate
development status.
