# Archive validated back-reference source candidate

This source-only child retains the complete D3 semantic-refusal fix from `a7f57465153a84749ded9855ce8b8f1858851e08` and adds one archive policy optimization. Generated archive bytes, a newly produced source contract, the independent 13-file derivation, and full cold and installed gates remain pending when this candidate is created.

## Exact change and preconditions

The stopped-phase archive still copies and completely hashes the original journal, seals its private copy, hashes that copy, and clears the existing back-reference table at admission phase 24. Phase 503 always validates a first physical chunk before inserting its complete fingerprint, original physical offset, and encoded extent in that table. Phase 507 still performs the two original direct reads, all extent and prior-order checks, and the complete fingerprint comparison.

For that same validated physical chunk only, when the journal parser's remaining opaque payload is at least the promised decoded size, phase 507 uses the size already checked on the first visit. The parser does not read the decoded workspace in this case. If any header byte is needed, the original archive decoder still runs. No extra cache, descriptor, workspace, relaxed deadline, skipped hash, or reduced phase count is introduced. Fingerprint equality alone is not an integrity argument: the original sealed descriptor, physical-offset/extent match, private cleared table, and first successful decode are required. The host syscall and private-workspace assumptions remain unchanged.

## Actual controls and original failures

The final source-control episode `1a244191c11-e37d-cf1a` completed 18 tests with no failures or skips in 1.217742012 seconds. The original F3 duplicate-decode control preserved nine failing subcases; those failures show redundant decode work, not a native correctness failure. Raw/RLE/LZ, equal/greater payload thresholds, the size-minus-one fallback, split headers, invalid first chunks, exact cache matching, a real slot collision, and original read errors/partial/EINTR resumption are covered. The full 440943-byte original report and all stdout/stderr readback are retained.

Two preceding episodes remain separate: v1 was killed by the original 256 MiB memory limit, confirmed by its original systemd journal; v2 exposed a test adapter that confused syscall number 60 with the exit-status argument. The product transform did not change to hide the v2 failure. The fixed adapter reads the actual second word and preserves the entire original result.

The unchanged historical component reader first failed with the new author composition. A separate bounded episode `1a2442524ef-e37d-cfee` preserved that actual NameError and passed three strict compatibility controls. The reader recognizes the complete current author OID and reverses exactly its two edits to the complete pinned F3 author. All original 30 component test bodies remain unchanged and continue to test their historical component. They do not establish A4's new cache behavior; the current 18 controls and later original native gates cover that behavior. Both whole author-runner and workflow forward/inverse relations were checked, including all four embedded Python blocks.

## Normal author and remaining gates

The new workflow calls the existing normal archive author under its original 120+3 owner, then the original 53 native preseed calls and normal source-contract producer. It requires 1910 sources, 1909 contract inputs, 60 phases, and 479882 nodes, retaining the original 20-minute authoring limit. The four already-frozen native refusal-fix inputs are bound by old contract SHA, current whole bytes, SHA256, Git OID, and exact HEAD bytes; they must all appear in the normally generated contract. No contract digest is manually supplied.

The original F3 cold run exceeded 180 seconds (180.003596608 seconds of work, 0.019291146 seconds cleanup). It remains a failed original observation. This candidate does not claim that reduced duplicate parsing will meet the deadline, does not turn component results into full cold qualification, and does not transfer any old installation or Worker result. Native cold work remains 180+3 with two phase workers and one archive worker. Costs remain attributable to the individual original episodes; complete study economics remains unset.
