# Component builders: keep native and host source obligations separate

This source successor is based on D5 `6739528b8b3c8aae24270547b8ce7529db45296b`. It does not change that frozen candidate or grant a new cold qualification.

## Observed product failure

The actual AI395 composed gate job `1a23d66660c-e37d-6600` used the exact clean D5 source and its original admitted cold report (SHA-256 `707925e8d802310f4ec6022c0bc2805266bbf9d7f00983560a59aa67299d271f`). The in-process continuation builder exited 1 before construction because it required `tools/build_hia_native_continuation.py` to be present in the native source authority. Python authoring files are intentionally outside that authority.

The other three original composed gates each reached their component suite and had one error in the actual installed-wheel test: 11 emitter methods, 10 byte-wrapper methods, and 11 machine-object methods ran; 29 methods passed and the three wheel tests errored. Their later original-machine and original-core groups did not run. The captured-source entry's temporary stderr path had already been removed by its parent temporary-directory cleanup; this evidence does not invent its missing bytes or assign that original leaf a cause. A separate retained-output diagnosis belongs to the installation lane.

The original combined job is failed/exit 1, without an outer timeout, with durable complete output and unchanged source/cold bytes. Its observation and a projection of the three original reports are included here. They are not replacement success reports.

## Source change

Eleven builders covering 47 named roles now use the already-existing `capture_builder_inputs` implementation. This helper independently reads the original physical B1/B2/B3 generations and report/index, pins captured host authoring files to verified clean Git objects/modes, requires the same original cold campaign commit, and rechecks the inputs before publication.

Each builder retains its explicit cold binding for every non-Python input, including assembly and ABI JSON. A missing native resource cannot be reclassified as host authoring. Python inputs go through the separate host custody domain; the original complete-source legacy domain still requires every captured host file in its original source map. Build reports retain these separate domains and explicitly do not qualify host authoring or whole native delivery. The installed worker entry also retains its exact input custody alongside its build scratch evidence.

No HIA source, native source authority entry, ABI, compiler limit, 180+3-second process budget, 60-phase inventory, 479882-node workload, or release image is changed here. No original test method is removed or rewritten.

## Verification and limits

The old D5 functions were exercised at all 47 entry boundaries with synthetic, nonexecutable sources/compiler bytes and only the complete qualification decision substituted. All 47 reproduced their mixed-domain refusal. That result is `baseline.json`; it is a source control, not an additional native construction.

The final strict gate ran 43 methods without skips or failures: 10 new methods plus the original 33 component custody, SQLite input binding, and physical cold-generation controls. The new controls exercise all 47 actual production entry functions and verify native admission, missing-native refusal, dirty-host refusal, different-commit refusal, legacy host obligations, ABI data obligations, and publication readback. Physical files, Git trees/blobs/modes, and generation locations are real; synthetic compiler bytes are never executed. The two publication tests likewise use explicitly synthetic compile results solely to test custody before creating manifests or publishing an entry.

`strict43-report.json` retains exact source hashes before/after, the command, elapsed 8.199278070 seconds, exit 0, and log hashes. The original unit runner reports 43 tests in 7.992 seconds.

A fresh common source, its real native derivation, and the full original cold/composed/install gates are still required. This change does not turn any D5 CI/Desktop cold timeout, installed-wheel error, or continuation failure into a pass.
