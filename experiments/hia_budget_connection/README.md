# Dedicated execution budget connection liveness

The previous liveness check read `official.in_transaction` and discarded the result. On CPython 3.12.16 with SQLite 3.54.1, a concurrent ordinary writer held SQLite’s connection mutex while waiting for the dedicated budget transaction. Reading the ordinary connection's transaction flag at that point blocked the budget thread itself. The five-second caller deadline expired on both original and selected builds.

The runtime now opens and closes an empty cursor on the original official connection. This checks that it is still open without executing SQL. The transaction ownership check remains in `_drive` before the dedicated transaction starts. The original connection identity, PID, file and WAL identities, lock, commit and rollback handling, timeouts and budget policy remain unchanged.

Three new methods cover twelve combinations of ordinary or dedicated connection, same or different thread, an already closed connection, closure after UPDATE and before COMMIT, and a pre-existing caller transaction. They check no unauthorized write, no committed owner after closure, cleanup failure fencing, and preservation of the caller’s transaction. The earlier concurrency test still requires a queued ordinary insert to complete.

## Reproduction

Apply the three product files to the preceding Worker revision. Run from the repository root with the Worker and native filter audit directories available. Supply the reviewed `SEED`, `HEPTA_CLANG` and CPython 3.12 `CHECK_PYTHON` with offline packaging, jsonschema and Z3. `EFFECTS_PYTHON` selects a CPython 3.14 environment with a distinct SQLite, jsonschema and Z3. If omitted, the script uses system Python 3.14 with system packages and the installed Z3 package. Provide an executable temporary filesystem with adequate space.

```sh
bash experiments/hia_budget_connection/run.sh
```

The product-only Git index was `3eb234275f018ed251dcd2a9fbc8719ae89a2f4e`, based on `6f21467e0d01d10db329e00a95acd2602fa11d73`. The 180-second cold gate passed 11/11 in 157.845 seconds after a quota error on the original temporary filesystem. The interrupted run is retained separately and supplies no passing evidence.

Each of CPython 3.12.16 with SQLite 3.54.1 and CPython 3.14.4 with SQLite 3.46.1 passed 59 methods and all 47 native consumer repetitions. Removing just the three new methods reproduces both predecessor test-ID hashes (56 original and 44 repeated). Each interpreter also passed eight independent runs per builder of the original contested write test, for 32 successful repetitions in total. The historical images and manifests are identical. Successful replay summaries have the same content on both interpreters. The separate log hashes and interpreter-specific contention observations are recorded.

The first four-way run exposed three nested Agent timing failures in the selected suites. Both complete selected suites passed in separate runs under the same time limits. `trial_history.json` retains initial diagnoses and log digests. The standalone probe records the old and new observations on the local SQLite implementation and does not require a particular outcome for the old probe. The successful aggregate is scoped to the two tested versions. There was no service activation.
