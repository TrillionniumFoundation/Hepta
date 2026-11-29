# Strict package failures and resource inventory repair

This evidence preserves the complete 343c failures from AI395 and ROG, the complete cdc4 ROG failure, and the separately qualified five-file resource inventory repair. No failed whole installation is relabeled as successful.

| Actual scope | Result |
| --- | --- |
| 343c on AI395 | Same-source cold deadline failure; master 124, original 180 + 3 seconds retained. |
| 343c on ROG | Same-source cold passed; the later strict package source boundary rejected before a wheel was produced. |
| Original MachineObject 112 qualification on 343c | Incomplete and failed: the first 11 methods included 1 failure and 1 error; remaining groups did not run. |
| cdc4 on ROG | Fresh same-source cold passed (reported wall 138.043283777 seconds); PEP517 then failed at the unchanged setup resource duplicate guard. No strict wheel or installed 17 + 3 qualification resulted. |
| Resource inventory candidate source controls | Original 46 methods plus 6 new methods: 52 passed, zero skipped, 8.831 seconds. |
| Candidate actual original base wheel component | Passed in 9.881165786995552 seconds under the original 60-second subprocess budget; 723 members, 377 declared resources, complete input bytes and RECORD checked. |
| Candidate whole strict PEP517 / native wheel / pip / original 17 + 3 | Not yet executed by this evidence. A fresh matching-head run is required. |

The production change removes exactly one duplicate selfhost resource declaration from NATIVE_SOURCE_FILES while preserving it in SOURCE_BUILD_FILES. The unchanged setup guard still rejects duplicate, absolute, and parent-relative resource paths. Five existing package resources absent from MANIFEST.in are explicitly included. The native 1488 authority, setup source, all original test bodies, fixed compilers, and budgets remain unchanged. Two new QA paths are registered as host inputs.

## Complete originals

strict343c contains all 221 logical original files (2,043,859,202 bytes), retained through 145 content-addressed objects and exact members of the complete original archives. Its portable reader checks every original archive member and all 9,523 actual source files against the immutable normal Git tree.

strictcdc4 contains all 83 logical original files (1,304,054,293 bytes), retained through 81 content-addressed objects and two exact complete-archive member references. It includes the 693,647,628-byte outer archive, the complete 589,717,868-byte backend archive, both prelaunch failures, all three base-wheel component attempts, and the actual source-control drivers and output. Its portable reader checks the full outer and nested archives and all 9,569 actual cdc4 source files against the immutable normal Git tree.

Both original workspaces, all product failures, all original timings, and their complete captured input/output bytes were retained. These are data-only custody readers; they do not execute a compiler or repeat a product qualification.

## Replaying custody verification

Git stores regular file modes as 0644 or 0755. The exact captured packet modes, including read-only 0400 CAS objects, are recorded in PACKETS.json; no Git checkout mode is represented as an original execution mode.

Run materialize_packets.py --check-only to verify all stored packet bytes. To use the unchanged portable readers from a fresh Git checkout, run materialize_packets.py --output /absolute/new-private-directory. This recreates every packet member with its recorded original mode in a new directory. Then run each packet's verify_originals.py with --packet pointing to that recreated packet, --repository pointing to a complete normal repository that contains the corresponding immutable source commit, and --report pointing to a new report file.

The original 343c portable reader and its successful readback are retained unchanged. The cdc4 reader additionally checks the full 6,268-entry nested backend archive. No source fixture is rewritten by either reader.

Source commits: 343c73d286f93fc46629da47a244d2879eb087f3 and cdc4f9a918436ed06ae6a1c92ff21dbb7016f629. The final candidate pins are in candidate-source-pins.json.
