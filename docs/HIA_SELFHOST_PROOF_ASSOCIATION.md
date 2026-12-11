# Retained selfhost proof associations

This internal publication record is not execution admission. Only a fresh
successful `hia_verify` response containing the independently proved selfhost
scalar refinement can publish it. Public tool schemas and the selfhost
`evaluate`, `adopt` and `rollback` guards are unchanged.

The service rechecks the retained proof receipt, actual Core, object and final
ELF, selected producer and linker, source closure, solver identity and all five
query artifacts. It freezes the origin context, complete signature inventory
and symbol file offset derived from the actual independent ELF binder:
`linked_text_file_offset + entry_offset`. An Agent-supplied map or a serialized
offset in a build receipt cannot supply this binding.

## Publication boundary

Proof computation and scope validation occur outside the write transaction.
`_hia_verify` itself does not register an association. After the completed output
passes its schema, the service freezes the association material as canonical
bytes. A short transaction on one SQLite connection retains the binding artifact,
association row, original exact success response and cost record. The last
context-deadline check follows file retention and the tentative association insert.

The native journal's `finish` transition is stateful and runs only once. A late
result before that transition rolls back the association and durably journals
the original rejection. Once `finish` starts, a protocol, SQL or COMMIT exception
cannot invoke it again or write a replacement terminal response. An active
SQLite transaction rolls back; a COMMIT that already became durable is preserved
even if its acknowledgement was lost. The caller's outcome can remain unknown;
observation of the original request uses the actual durable row. This does not
promise a hard wall-time bound for returning from COMMIT. An interrupted BEGIN
also rolls back only the transaction opened by this publication operation.
Unconfirmed rollback cleanup is not an ordinary rejection: it cannot run a
second journal transition or report a durable terminal response. The original
request remains observable through its durable state.

Content files written before rollback may remain unreferenced. Without committed
artifact metadata and an association row they have no binding authority. The
witness fixes the original request key, digest, request ID and response bytes.
A later fresh request whose identical receipt deduplicates cannot overwrite the
first publisher.

## Replay and future consumers

Existing successful receipts without an association remain replayable under
their original scope checks. Replay never creates, repairs or upgrades an
association. An existing association is rechecked against its exact scope and
original completed journal witness. Strict internal lookup rejects missing
associations instead of backfilling them.

Recorded offsets are evidence for a future consumer. They do not establish that
every live executable byte equals the proved file. Each association explicitly
grants no execution authority and records no live-byte observation. Future
admission must consistently consume an exact association for both evaluation
inputs, generation zero, retained versions and actual lease invocation, and
separately close live-RX/private-COW byte binding. Existing slots or leases cannot
be automatically grandfathered. Loader initialization can precede a symbol
check; hostile hosts and unmodeled loader effects remain outside the assumptions.

`tests.test_hia_agent_proof_publication` uses actual compiler-produced shared
bytes, the independent checker and the actual HIA journal. Deterministic faults
cover output validation, late retention, immutable snapshots, old replay,
receipt deduplication, SQL, BEGIN/COMMIT acknowledgement and `finish`. Development
fixtures never constitute a new matching-source cold qualification.

This protocol assumes the current worker's one request per service and
connection. The transaction lock alone does not qualify arbitrary concurrent
service calls sharing that connection.

## Read-only consumption of both images

`_observe_selfhost_proof_pair` is an internal observation method. It does not
implement `hia_evaluate`, and no public tool schema or lifecycle guard invokes
it. It freezes the existing evaluation selection fields and returns canonical
immutable JSON bytes. The result contains prospective request identity, not a
created durable request or execution capability. There is no target load,
reference/target execution, producer build, new solver run, association repair,
budget-owner claim, cost write, slot change or lease creation.

The service first resolves each complete native artifact reference through its
own store. The baseline's origin context comes from retained native metadata.
The operation context must freeze that exact nonempty baseline Core reference
and canonical Core identity. For this first consumer, the candidate's origin
must equal the operation context. This does not imply that the baseline is an
active slot; no slot selection authority is introduced.

Both images require existing server proof associations even when the objective
omits `lowering_refinement` from its required claims. A bounded scan of the
server-owned association table supplies lookup hints. Each matching association
is then checked through the complete retained proof, Core/object/final bytes,
independent ELF binder, source/solver/query identities and original successful
journal witness. A second lookup and image observation reject changes during
preparation. Corrupt matching entries are not skipped in favor of another proof.
Equivalent valid entries are ordered by verification ID; the chosen original
publication and all eligible binding references are frozen. Candidate build
receipt selection must also match its retained association. A digest or an
Agent-supplied offset map cannot substitute for this chain.

The scan admits at most 128 rows and 8 MiB of accumulated association records
and content. Individual artifact reads retain the existing store's bounded
read rules; an over-limit read is rejected before it can qualify an observation.
The final canonical observation is at most 8 MiB and retains the original JSON
wire limits. These bounds do not promise hard real-time filesystem or SQLite
operations. The original operation deadline covers lookup, revalidation,
freezing and the final check. Origin contexts retain their original provenance;
their subsequently expired budgets are neither renewed nor borrowed for the
new operation. Current operation expiry or context identity drift rejects the
observation.

The returned bytes include the exact observed Core, object and final image,
selected proof association and original publication witness, ABI and independently
derived entry binding. They also freeze workload, objective, cost policy and
the current operation identity. Caller dictionaries and dictionaries decoded
from the result cannot mutate those bytes. These observations remain data:
`execution_authority_granted`, `live_execution_bytes_observed`,
`execution_budget_owner_claimed`, `global_safety_proved` and
`net_optimization_benefit_proved` are all false. Two independent refinements do
not prove baseline/candidate equivalence; the original objective claim checks
remain additional requirements. Unknown external costs remain unknown.

Existing administrator-selected native storage/JSON helpers keep their original
selection and no-fallback behavior. The absence of target execution is not a
claim that every installation uses only Python helpers. Future protected
execution still needs same-child live RX/private-COW binding, execution-budget
ownership, termination/UNKNOWN handling and final publication controls. Stored
observations cannot be replayed as authorization for those future effects.

`tests.test_hia_agent_proof_consumer` uses real compiler-produced images and
independently proved receipts. Its read-only controls cover both required
associations, exact origins and the current deadline, old missing associations,
corrupt query/scope/witness observations, deterministic multiple-proof selection,
lookup bounds, caller alias freezing, objective claims and unchanged lifecycle
guards. The new module joins the original explicit native CI inventory; all
previous module entries and strict inventory/result checks remain present.
