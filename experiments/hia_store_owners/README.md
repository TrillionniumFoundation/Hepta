# Managed leases in one native HIA Store transaction

The ordinary Agent at `c3c44092470b22cca50bf97e709bd76947d97232`
requires three managed lease tables in addition to the ten tables understood
by the [private Store fixture](../hia_store_current/README.md). This
[adapter](owner.py) maps the managed tables to one bounded record in the
same HIA journal. It uses the original service, ownership API, adoption
workflow, native Store and Store transport. A Python audit hook rejects
SQLite connections in the fixture and its child drivers.

The [AMD](amd.json) and [Intel](intel.json) trials both passed. Each
parent opened 23 native connections to 12 fresh stores, issued 1,375
statement operations and sent 3,042 messages. All 29 statement plans ran.
The largest persisted projection in either trial was 3,832 bytes. The
write counter includes the deliberate precommit rollback.

## Ordering and limits

The adapter creates a private `owner-v1` subdirectory under a fresh test
root. It uses an internal key `@hia/owner-v1`, outside the ordinary digest
namespace. An existing private Store must already have that record. The
adapter checks the fixed schema, key uniqueness, active and released lease
receipts, call references and pending-call fences. On open and before a
changed projection commits it reads the indexed native leases by ID and
checks active counts by slot. The index covers only leases created through
this fixture, which has no database import path.

An acquisition first inserts the ordinary lease into the native table.
The owner projection is materialized before the same native COMMIT.
An invocation persists the intent in an earlier transaction than the
user-code call. Only a matching confirmed result completes it. Closing
one owner cannot release a pending call, a lease owned by another session
or a lease outside an explicit close plan. Observation uses a serialized
read and rollback without writing a missing owner. An ambiguous commit
propagates to the caller without retry.

The [fixed statement set](plans.py) covers the pinned API, two fixture
seed statements and four test counts. It implements no general SQL
engine. The canonical projection has a 262,144-byte limit and is rewritten
on change. This is suitable for small isolated experiments. Full scans,
allocation and reference checks still use Python. The adapter has no
production selector, public Worker release, preexisting SQLite migration,
power-loss qualification or demonstrated scaling to large journals.

## What the tests exercise

* The original native test compiles, verifies, evaluates and adopts an
  actual HIA u8 transform. Inputs 10 and 255 return 17 and 6. A repeated
  request does not invoke user code twice. Repeated release, close and
  reopening preserve the terminal result.
* The original crash and concurrency drivers use real process death and
  a simulated user-code body. Two SIGKILL windows before commit left zero
  ordinary and zero managed leases. SIGKILL after commit retained exactly
  one of each. Three independent six-process acquisitions each returned
  one common lease ID.
* Killing an in-progress invocation preserved one pending call. Replay,
  another invocation and premature release were refused. Closing the owner
  released only the other lease and reported the blocked one. An exception
  and an unconfirmed return gave the same pending state in separate trials.
* Fifteen [additional controls](test.py) check scoped close, missing and
  mismatched owners, read-only observation, rollback, capacity and ledger
  consistency. The [offline verifier](check.py) also exercises thirteen
  invalid projections. Counters record the parent process only.

## Reproduction

Use private, clean checkouts of the current and historical revisions from
the [Store trial](../hia_store_current/README.md). Prepare its ten-file
release and native transport. Run on Linux x86-64 with a C compiler
available for the ordinary native test. `OUT` must be a fresh absolute
directory and `CODEC` must point at the directory containing the transport
manifest. No HIA selector should be present when starting the driver.

```bash
set -euo pipefail
D="$PWD/experiments/hia_store_owners"
python3 -IB "$D/check.py" "$PWD"
mkdir -m 700 "$OUT"
cd "$OUT"
TMPDIR="$OUT" python3 -IB "$D/test.py" "$CURRENT" "$OLD" "$BUILD" "$CODEC" "$OUT/cases"
```

The driver checks both repository commits and all selected images before
opening the HIA Store. PIDs and lease IDs are fresh on each run. Compare
states, counts, identity constraints and outcomes across fresh journals.
