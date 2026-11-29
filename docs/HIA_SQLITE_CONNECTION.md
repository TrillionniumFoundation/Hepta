# Ordinary HIA SQLite connection — explicit development domain

This separate v6 component executes the fixed ordinary AgentStore SQL vocabulary
through an HIA owner. The v5 private release-slot / agent-transaction entry and
its original tests remain unchanged.

The current public selection is `AgentStore(root, native_sqlite=selection)`,
where `selection` is exactly `NativeSqliteSelection`. The selection captures the
complete build and accepts development builds only when its caller explicitly
sets `allow_development=True`. It cannot be combined with `native_store`,
which owns a different durable namespace. Runtime connection errors never switch
to Python SQLite.

## Ownership

One actual native process owns both SQLite connections. Role 1 is the official
AgentStore connection; role 2 is the dedicated execution-budget connection.
The latter shares the same admitted native image, source custody and serialized
continuation stream. Both retain actual SQLite handles and native-issued
generations. HIA chooses statements, binding, stepping, finalization, rows,
autocommit observations and uncertain-COMMIT fencing. The closed mechanical
bridge invokes the existing system SQLite C ABI; SQLite remains an explicit
external dependency.

The ordinary 37 statements are retained exactly: 17 selects, 11 inserts and
9 updates. The four existing
main-qualified native-budget statements are already included in those 37.
Separate fixed entries retain initialization SQL, the main-database identity
query, the changes() observation and the exact schema script. Unknown SQL has no
execution route. This is a fixed AgentStore connection vocabulary, not a
general SQL service.

The original Store lifecycle HIA image remains byte-for-byte unchanged. An
explicit selected frame changes only port 23's actual connection provider,
under the same real state-directory claim. All other lifecycle ports and the
original unselected route remain in place. Native budget policy uses the same
official database identity, sidecar custody and actual autocommit checks.

## Framing

Requests use HIASQCQ2; events HIASQCE2; effects HIASQCF2; state HIASQCS2.
The original 128-byte fixed header and exact counted field extents remain.
Operations are attach/create (0), whole close (2), execute (7), observed
autocommit (8), exact schema script (9), and budget-role close (10).
Operations 7–10 require the exact main or budget role, with schema restricted
to the main role and budget close restricted to role 2.

Rows use HIASQRS2 followed by the exact statement identifier, row/column count,
affected count, complete extent and typed SQLite cells. The host adapter only
turns these values into immutable named rows. It does not select SQL or
reconstruct transaction state.

HIASQCG2 growth preserves the complete workspace and re-enters with the same
input or acknowledged event and sequence. HIA requests growth before appending
a cell or advancing the row/column cursor. The mechanical bridge cannot claim
that a new effect has occurred during this re-entry.

## Current qualification boundary

The source author retains the original 64-function, 8192-operation,
2048-SSA-per-function and 1-MiB compiler input/output limits. Complete fixed
SQL literals are divided into four helpers without removing statements or
changing their write sequences.

New development component and ordinary-method gates are separate from the
original v5 13-method / 256-control gate. This component does not claim matching
current-source cold qualification, installed-default service selection,
whole-native delivery or retirement of a legacy entry. Those require their
own actual integrated evidence.
