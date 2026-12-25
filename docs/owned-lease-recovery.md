# Observe and resume an existing owned-lease session

`OwnedSlotLeases.observe(service, owner, binding)` reads a durable owner without
creating one. `OwnedSlotLeases.close_existing(...)` resumes only safe cleanup
of an existing owner under the original binding and an explicit acquisition
plan. These APIs support recovery after a provider has lost its in-memory
mapping or returned an unconfirmed cleanup response.

## Read-only observation

Observation holds the store lock and uses one deferred read transaction. It
does not call the constructor, create a schema, acquire, invoke, release, or
close a lease. A missing owner returns `exists=false`, `closed=false`.
Partial schemas, orphaned ownership rows, conflicting bindings, missing
release receipts and pending calls attached to released leases are rejected.

The snapshot binds the immutable owner/session/implementation identity and
includes retained acquisition requests, lease descriptors, release records
and pending invocation identities. It is an observation of existing state,
not permission to execute an old process's lease or proof of worker death.

## Cleanup without recreating an owner

`close_existing` constructs a non-creating view and delegates to the ordinary
close transaction with `expected_acquisitions`. Before writing the closing
fence or releasing anything, that transaction verifies every already recorded
acquisition against the fixed request and lease identity. Missing planned
acquisitions are allowed because an open may have stopped part-way through;
unplanned or conflicting acquisitions are rejected before cleanup effects.

Checking the acquisitions and publishing the admission fence in the same
transaction prevents an intervening new acquisition. Missing owners are not
recreated as empty successful cleanup. The existing invocation uncertainty
rules still apply: pending native work is neither replayed nor forcibly
released; unrelated safe leases may be released independently.

Existing `owner.close()` calls retain their prior signature behavior because
the additional keyword argument is optional. Owner names and digests remain
identity bindings, not an authorization mechanism. The caller must already
hold access to the explicitly selected service.

## Qualification

The paired Runtime `NativeOwnedSession` qualification completed 10 cases in
one final run, using these exact module bytes (SHA256
`fd698d6609ec02df5fc2bcd3e6378d04d2bffb00c3e768bf287cbcfe4e7217bc`).
Nine cases exercise real SQLite/owned APIs with counted test kernels; one
uses two actual HIA services, two compiled and exhaustively evaluated u8
operators, three fresh role leases, and three real native probe calls.
The suite includes two real SIGKILL recovery cases, missing-owner refusal,
unplanned acquisition refusal, read-only SQL/state checks, immutable first
false ACK, and explicit safe cleanup resumption. No Torch was imported.

Independent review found and corrected two earlier design problems before
the final qualification: recreating a missing owner via the constructor, and
checking unplanned acquisitions only after releases. The final source
validates and fences in the original close transaction.

The original six owned-lease compatibility tests also pass unchanged against
this module, including actual compile/adopt/invoke/replay/release/restart and
multi-process acquisition. An executor outage interrupted the first attempt
after three completed tests; the complete recovery run used identical source
and test bytes in fresh isolated test states, exited zero, and passed all six
in 7.305 seconds (7.864 seconds including the process wrapper). The interrupted
run has no invented exit code or passing suite summary.

Bounded public summaries are in `examples/hia_owned_recovery/`. Full original
results, failure logs, static reviews and source manifests are in the private
research archive. The paired portable entry is
`hepta-runtime/workers/weight/qualify_native_lifecycle.py`; its typed API slice
does not by itself register a Runtime MCP provider or qualify the 159-word
scientific policy.
