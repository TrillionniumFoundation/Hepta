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
