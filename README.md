# F20 original cold CI failures — complete retained byte diagnostics

This is a data-only record of two original failed CI runs. No original gate was
rerun, no native artifact was executed, and no timeout or qualification scope
was changed to produce this record.

## Exact original source and runs

Repository: `TrillionniumFoundation/Hepta`.
Product: `7e7cbedc96730317de8a62b5d104f0a4651d8176`.
Tree: `4fbca596c6a6a6cd7fe5283852d44bf2fc5487e5`.

| Original workflow | Run | Job | Result |
| --- | --- | --- | --- |
| Formal | 47266229198 | 144817390891 | Failure at original native cold step 7 |
| Verified | 47266229156 | 144817390834 | Failure at original native cold step 7 |

Both complete original job logs, raw job/artifact metadata, whole ZIP inventories,
raw selected receipts and observer reports are retained. Both original ZIPs were
fully downloaded and their whole SHA-256 matched the original GitHub metadata.
The ZIPs remain identified by artifact ID, size and whole hash in
`download-manifest.json`; these large ZIPs are not duplicated in this Git tree.
Selected members, all inspected phase journals/archives, and every one of the
1,897 native source members were read completely through the ZIP CRC reader.
This does not claim that every other ZIP member received a separate full CRC scan.

The eight original CLI/multi journals and both complete exec traces are retained
as lossless gzip files with deterministic headers. Their decoded whole-byte
identities are in `phase-originals-manifest.json` and the selected/raw manifests.
The gzip carriers are original byte transport, not recreated execution results.

## Exact timeout and cleanup result

`HIACOR01` word 1 is **status**, not a version field. The actual original writer
`tools/generate_hia_cold_replay_owner.py` is retained whole, Git blob
`37283df71cac4ed842bd8545f56c7ee159452094`. The data reader checks the complete
32-word header, all six-word child records, all five-word event records and each
PID plus start-time reap pairing.

| Run | Request elapsed, ns | Cleanup elapsed, ns | Cold leader return code |
| --- | ---: | ---: | ---: |
| Formal | 180009449624 | 34472558 | -9 |
| Verified | 180004084750 | 32410205 | 124 |

Both recorded status 2 and request timeout, with the original 180-second request
and 3-second cleanup limits. Both have empty final children, kernel ECHILD,
leader reaped, no cleanup timeout, no owner error phase and no event overflow.
These fields describe these cold receipts only. They are not borrowed for any
Runtime JS acceptance.

The outer observers retained their original 756-second budget and returned 74
after 303614051188 ns and 304361653964 ns respectively. Neither outer observer
used up its own budget. The cold request timeout propagated to the outer result.

## What the original cold request actually completed

All 60 planned phases and all 479,882 planned nodes remain in the catalog.
The formal run completed 32 archives with full plan journals, representing
366,816 complete nodes. Its modified CLI journal ended after 805/836 nodes at
a complete record boundary; original CLI ended after 826/988 nodes with a
retained operation-5 failure 74. Twenty-six later phases have no retained output.

The verified run completed 31 archives. Modified multi completed its entire
23,937-node journal and matching plan hash, but its archive was created empty.
It therefore also has 32 full journals / 366,816 complete nodes. Its modified
CLI ended at 805/836; original CLI ended at 145/988. Twenty-six later phases have
no retained output. No final cold JSON or generations index was published.

Every completed journal plan was reconstructed in full from its original
records and compared with the original catalog hash. Every complete phase
archive was parsed to its final byte, its members hashed and compared with the
original standalone files. Partial work remains explicitly partial.

The complete native source inventories bind 1,897 files / 343,041,854 bytes to
the exact F20 contract. This excludes a source-domain mismatch as an explanation
for these two cold outcomes; it does not by itself qualify the product.

## Recorded CLI subprocess times

`profile_cli_processes.py` reads actual operation-5 result receipts and reconstructs
immutable handle provenance. It records all complete operation rows, actual
image/source hashes and sizes, and all complete subprocess elapsed values.
It executes no compiler, VM, producer or artifact.

| Run / phase | Complete calls | Sum of recorded subprocess elapsed, ns |
| --- | ---: | ---: |
| Formal / modified CLI | 49 | 6278919403 |
| Formal / original CLI | 52 | 4640646491 |
| Verified / modified CLI | 49 | 5182937439 |
| Verified / original CLI | 10 | 3095412883 |

These are within-phase sequential subprocess sums. Concurrent phases overlap,
so cross-phase sums are not a wall-time decomposition. Unretained operations
have no invented timing. Owned subprocess receipt prefixes provide timing only;
the full child/event audit in this packet applies to the outer cold receipts.

Formal original CLI's first owned call began at monotonic 376870881827, with
only 4644778849 ns left before the shared deadline 381515660676. Its failure at
node 825 was a flat-observer compilation of the retained eight-argument output
capacity source: 463854 bytes, SHA-256
`47ed45b537831c4353e7a735e2d9c51d63785fa78e331a3a3c7d4acb1947cec9`.
The original compiler was 641344 bytes, SHA-256
`acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`.
The actual timeout receipt covers 408331425 ns; the embedded subprocess request
deadline is exactly the outer cold deadline. This was not an independent full
20-second compilation timeout.

Modified CLI's corresponding same-source compilation at node 673 took
1080020621 ns and succeeded; its later twelve-argument 571398-byte capacity
witness at node 777 took 728137712 ns and succeeded. Source interpretation is
anchored in the complete original CLI plan/parts and fixture source, all retained.

## Concrete archive cost and bounded candidate

Actual complete formal archives contain 1,555,800 encoded chunks, 418,443,047
encoded bytes and 9,925,173,366 logical bytes. The exact original archive state
machine performs two `pread` transfers for each ordinary chunk and two more for
each back reference. Thus those 32 successfully completed archives traversed a
path requiring at least 3,469,592 reads and 1,555,800 per-chunk deadline checks.
Short transfers and interruptions can add calls. Verified's 31 complete archives
correspond to at least 3,228,076 reads. These are source-derived call counts over
actual retained chunks, not sampled CPU timings.

The proposed isolated repair batches the **forward physical reads of the already
sealed journal memfd** into the existing 64 KiB copy scratch area. It preserves
all encoded bytes, every per-chunk deadline check, all size/EOF bounds, every
independent decode and node check, all original backward-reference physical
reads and all complete SHA checks. The existing physical-copy stage must finish,
the memfd must have all original seals, and its whole SHA must match before the
buffer becomes live. Scope ends before the next archive phase.

For the complete formal files, 6405 full forward batches plus the unchanged two
back-reference reads would total 364397 reads. This is an arithmetic opportunity,
not an executed candidate or performance claim. No production source, budget or
gate was changed in this diagnostic packet. The subsequent isolated candidate
requires explicit lifecycle/bounds controls, source review and original native
acceptance before any benefit can be claimed.

The current source already contains word-specialized codec loops, complete-byte
digest memo validation and pre-encode back-reference checks. Those existing
optimizations are retained and are not presented here as new missing features.

## Reproduction and limits

`decode_owner_receipts.py`, `read_phase_progress.py`,
`profile_cli_processes.py`, and `profile_journal_chunks.py` are data-only readers.
Their complete outputs and stderr streams are retained. The full phase and chunk
inventory readers need the original ZIPs downloaded to `formal.zip` and
`verified.zip` and verified against `download-manifest.json`.

`FILE_MANIFEST.json` binds every retained file. It intentionally does not include
itself. This record does not qualify a successor source, an installed image,
the canceled F21 verified workflow, final R9 fusion, or any production activation.
