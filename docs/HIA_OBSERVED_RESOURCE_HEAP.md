# Same-run physical buffer and loan witnesses

This selected extension connects actual buffer bytes and physical loans to the
finite counted `Complete` bridge. It does not prove general Python evaluator or
heap refinement. The original Core checker, interpreter, accepted language,
resource rules and execution budgets remain unchanged.

## Actual observations

`hia_counted_resource_observation.py` runs the ordinary public evaluator. A
bounded CPython profile hook records original entries/ticks, operation boundaries
and normal returns. The original scalar observer's validator checks the scalar
component, which supplies the existing metered `Complete` exporter.

The same execution supplies real `_Owner` and `_View` objects. Strong references
prevent identity reuse until observation ends. Increasing observation IDs name
Python object identities, not SSA registers. Snapshots retain actual active flags,
owner allocation IDs, complete bytearrays, bytearray storage identities, View parent identities and mutable
flags. Inactive tombstones remain in evidence, including the actual empty bytes
after `owner.drop`. The actual owner registry and all original allocator/loan
counters are copied and reconciled separately. Bytearrays also retain strong
references; distinct active owners must have distinct actual storage identities.
The mathematical heap is the VM's live-owner storage, not CPython resident
memory or a host allocator trace. Retained observation references can extend
host object lifetimes; no host-memory release or performance claim follows.

Repeated callee read parameters can name one real mutable View. The shared case
passes the same parent twice. Its two formal callee parameters must not become
two physical loans or two imagined shared mutable flags. The physical model uses
the observed alias and actual graph permission.

Forwarding a parent creates a new View *after* the original leaf return tick.
The hook observes the unchanged assignment-only dataclass constructor, retaining
the exact source site, return slot, parent, mutable bit and before/after states.
Immediately after construction, `loans_started` still has its previous value:
the original interpreter increments it after the constructor returns. This real
lag is preserved and reconciled at later boundaries, never filled in advance.
Loaded evaluator methods, dataclass constructor bytecode and layout are checked
without replacing them.

## Completeness and projection

`hia_counted_resource_witness.py` requires every original operation, invocation
return and tick snapshot. It checks frame lifetimes, all physical objects and
exact source instruction identities. Only a recorded primitive or a forwarded
constructor may change objects/bytes between adjacent snapshots. Calls contain
the exact child-effect interval; they do not add a fictitious outer transition.

Entry, operation, call, return and CFG bindings are replayed simultaneously from
the actual snapshots. Scalar types, including Boolean/integer distinctions,
remain exact. Resource aliases remain aliases. Output footprints, consumed
names, returned-loan origins and forwarded slots must agree across independently
observed caller and callee boundaries.

No missing resource or byte is filled with zero. Physical roots follow the
actual active parent graph. Heap absence is `none` only when the complete actual
owner registry establishes absence. The existing Capability model's
`external=false` and `origin=none` are explicitly mathematical closed scalar-entry
projection annotations, not claimed VM fields. External resource entries are
outside this profile.

The old scalar `Complete` model retains its documented opaque-zero resource-slot
projection. The new physical component comes from the *same* original
observation and never treats those zeros as object identities or memory bytes.
Its binding values use distinct `Datum.resource` and `Datum.scalar` constructors
containing the actual observed identities and scalar values.

## Parameterized model theorems

`HiaObservedResourceHeap.lean` models physical capabilities and a heap of optional
byte lists. Selected operations allocate, borrow shared/mutable, end loans, drop
owners, read bytes and write bytes. Selected scalar operations explicitly
stutter the resource/heap state. Raw observation validation checks that each
such operation really left all physical objects and bytes unchanged.

Every transition has original **pre-state** guards and a concrete update.
Allocation constructs zeroed bytes; reads require the actual indexed value;
stores replace exactly one in-bounds byte. Consumption requires `Unreferenced`,
and access requires `Access`, including exclusion of suspended parents. No
transition assumes after-state safety.

`Safe` combines Closed/Unique/Compatible with backing for every resource root,
an owner for each heap allocation, and byte values below 256. The kernel proves
`step_safe` and `walk_safe` for arbitrary steps and arbitrary finite walks of the
selected relation. Other theorems derive the original `HiaCapabilityBorrow.Trace`,
bound read values and preserve allocation extents on writes. These model
theorems are independent of sample counts and are not a universal VM theorem.

Finite Boolean guard reflection has kernel-proved `fresh_of_check`,
`free_of_check` and `access_of_check` implications. Kernel reduction checks the
actual finite pre-state. This replaces repeated elaborator simplification,
without omitting guards or trusting external assertions.

## Source and call correspondence

At every root operation boundary and terminator, the original source checker
provides a capability checkpoint. Actual frame bindings determine its physical
identity map. The exporter requires exact domain coverage and injectivity,
including parent and root names. Explicit swaps extend that finite map to a
total bijection; Lean checks injectivity and a `List.Perm` equality between the
renamed accepted checkpoint and the complete actual live capability state.

The map is selected from observed variable-to-object bindings, never merely to
make two graphs match. Different iterations may create new children for one
source declaration. All individual snapshot/event anchors remain in the
manifest even when identical mathematical facts reuse a proved lemma.

Independently observed caller/callee argument lists and callee/caller returned
value lists have separate reflected definitions. Lean checks their equality and
each source-declared returned-loan origin and permission against the actual
post-call graph. Formal callee external names are not physical allocations.

The physical Walk counts primitive effects, including post-return construction;
it does not count VM ticks. `Complete` counts every original entry, operation
and terminator. Their conjunction is tied to the same retained scalar observation
identity, while the original static resource graph remains independently checked.
This physical layer provides an observation/event-index binding plus a
`Complete ∧ Walk` conjunction. The additional
[memory-event layer](HIA_OBSERVED_MEMORY_EVENTS.md) couples every observed
`buffer.load`/`buffer.store` to the same Complete scalar environments, actual
resource slots and physical action indices in Lean. It also checks ordered
coverage of those source events. This finite extension does not establish a
general Python evaluator or heap implementation refinement.

## Qualification and original limits

The original counted qualifier runs its old cases and refusals first, including
the previous finite-Complete controls. Fresh physical observations then cover
all original inputs `0,1,3,17` in both original cases and the scalar-return case.
Each result must equal ordinary unobserved execution. Observed and ordinary
one-tick-short runs must preserve the same original failure and resource report.

Each case's single proof contains all four Complete and physical witnesses,
plus their source-bound memory-event couplings.
The original 60-second kernel timeout, 2 MiB proof bound, 1 MiB output bound,
observation limits and workflow timeout remain unchanged. Shared intermediate
proofs reduce duplicate elaboration; no input or event is omitted.

Six physical negative controls retain a checked positive prefix and require
non-timeout kernel errors solely in the intended changed declaration:

* change an actual byte read;
* change a store value while retaining the actual resulting heap;
* replace the post-return physical borrow with a stutter;
* replace a returned child with its parent, changing both return tables together
  so equality still holds and rejection reaches the origin obligation;
* write through a parent with live children;
* drop an owner with a live loan.

Observation unit controls reject missing construction, unattributed byte changes,
rewritten constructor counters, omitted registry entries, substituted call
identities and scalar retyping. Original budget exceptions and bounds traps keep
their class, code and complete public report; the profile hook is removed.

## Remaining boundary

CPython profiling, source checks, serialization/extraction and original admission
remain implementation trust boundaries. Finite traces are not a general
refinement. Other operations, chains, external resource entries, arbitrary call
or recursion shapes, abnormal heap paths, allocator success, native loading,
ABIs and broader devices need separate semantics and evidence. Previous device
qualification is not reassigned to this source. A qualification receipt grants
no execution, installation or deployment authority.
