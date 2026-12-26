# Independent review of the native F32 patch qualification

The saved qualification passes this independent review. The review executed a Python standard-library evidence checker once; it made no native calls, imported no candidate implementation and ran no model. It read the already isolated 9,988-byte adapter snapshot, the retained synthetic outputs, tool receipts and the immutable SQLite backup. No live checkpoint was accessed and no original evidence was modified.

## Verified result

The original run contains 29 synthetic calls and four calls on an isolated adapter payload. Seven synthetic cases succeed and 22 refuse. The refusal distribution is eight extent/header errors, eight non-finite errors, three index/order errors and three preimage errors. Every retained synthetic output matches its frozen expected bytes. All 22 refused buffers remain byte-identical, including malformed late records and the final-record preimage failure in the maximum-size fixture.

The actual-copy sequence is stage, stale stage, inverse and stale inverse, with return codes 0, 13, 0 and 13. Stage changes exactly two words in the ACT_B tensor. The inverse restores all 9,988 original bytes, including the full safetensors header. The other 2,377 payload words remain unchanged. Both stale operations preserve every payload byte. These assertions were checked against the retained request arguments, native response artifact identities and saved files, not only the top-level result flags.

The saved database has one closed owner, one released lease, 33 completed owned invocation records, no pending records and no active leases. Every invocation is bound to the same adopted image and generation, its original acquisition request and its persisted arguments. The review checks all 33 complete responses and their output-buffer artifact hashes. The frozen driver performs one completed-key replay and asserts that the native call count remains unchanged. The final database has exactly 33 rows; there is no separate replay timestamp, so the evidence for that replay is the frozen driver, its successful terminal result and the retained final count.

## Source, compilation and receipt boundary

All frozen local source/fixture pins and all 324 compiler-source pins match the protocol. The compiler is bound to Hepta commit `4c1b7b8775acbbf4d68b36a42a313bb3a362e7a3`. The saved Core and encoding checks report proved, and the normal evaluation/adoption route completes for the operator. Its three formal workload cases are separate from the 33 owned qualification calls.

The complete tool journal has 14 completed operations. The driver creates the SQLite backup before its final image-export `hia_read`; the database therefore has 13 corresponding cost rows. The review checks this chronology and separately verifies the last read's exported image against the saved native image hash. It does not incorrectly require the earlier database snapshot to contain a later read.

The recorded original run exits zero with empty stderr. Its wrapper wall time is 8.708971091 seconds, internal wall time is 8.423892059 seconds and CPU time is 3.609436334 seconds. The independent saved-evidence checker exits zero separately; its command and timing are in the private execution receipt.

## Meaning and limits

The source review verifies the two-phase structure: all payload finite checks and all record validation precede the first store. The stable, non-aliasing read buffer and exclusively owned mutable payload are host preconditions. This is not a crash-atomic persistent-file transaction; an interruption during the write phase needs the caller's retained preimage/inverse and recovery protocol. Full-checkpoint identity, tensor-site authorization, exclusive access, durable adoption and quality acceptance remain host responsibilities.

The two-word zeroing operation was selected only to exercise mechanism and exact reversal. It is not a proposed beneficial edit. There was no model forward or backward pass, quality evaluation, resident-policy replacement, broker action or production adoption. This result establishes the saved bounded payload edit/refusal/rollback behavior; it does not establish model improvement, semantic defect localization, safe arbitrary 159-parameter editing or complete end-to-end Weight-Space Programming.

## Public and private evidence

`audit_saved_evidence.py` is portable and takes explicit paths. `INDEPENDENT_AUDIT.json` contains hashes, counts and privacy-clean verification outcomes. The full adapter payload, its original words, patch byte records, raw invocation JSON, SQLite database and generated native image remain in the private evidence bundle. Public reproduction can use the frozen synthetic fixture; reproducing the exact historical four adapter-copy cases requires the separately authorized matching private snapshot.
