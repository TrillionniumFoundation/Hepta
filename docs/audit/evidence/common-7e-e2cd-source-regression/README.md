# Original source and regression receipts for 7e and e2

This capsule preserves the original failed source run, two successful native regression runs, the narrowly scoped caller-schema test repair, and the original successful source run on its new commit. It is an evidence-only addition. No source file or qualification job was changed or rerun by the archive process.

## Exact source and observed results

| Source | Original run | Result | Scope |
| --- | --- | --- | --- |
| `7e9761f656f1ebb271f60927faa6514afbc70fcd` | `1a26f2e097c-10ced-134fc` | **FAIL** | Commands 1–19 returned 0; command 20 ran 607 tests with 2 failures, 0 errors and 0 skips. Whole run: 456.896491 s. |
| Same 7e source | `1a26f45ed84-10ced-13694` | **PASS** | Original Agent scalar-leaf gate: 11 tests, 0 skips. Whole run: 80.895364 s. |
| Same 7e source | `1a26f48d4c5-10ced-136c9` | **PASS** | Original selfhost execution, shared delivery, program selfhost and installed-resource source regression: 46 tests, 0 skips. Whole run: 117.632834 s. |
| `e2cd33240dcf50f92512ccdb38bd4916fcf92706` | `1a26f4b268a-10ced-136f5` | **PASS** | All 20 commands returned 0. The last command ran 607 tests with 0 failures, 0 errors and 0 skips. Whole run: 479.094369 s. |

The source map contains 3,250 tracked files in each run and is unchanged between that run's before and after observations. For 7e, the exact tree is `79ab2458cdaed38d9da9e82bf6454c5ec4ad0eca` and map SHA256 is `8a506f5d2108a843afa6788193c693533672c3ee07e9d951a66c76363ccd2b81`. For e2, the tree is `01d3d160be48cfd33d1d0331763248e1593c5621` and map SHA256 is `ae085da60acbe5c87bcfd030591b95284cd80575a2458f084f64e0f5d0801ca7`.

These are local observations using Python 3.14.4. They are not the official GitHub workflow's Python 3.14.10 results. The source-run driver checked the exact preinstalled jsonschema 4.26.0 prerequisite rather than reinstalling that dependency. All recorded workflow command bodies and actually executed script bytes are retained.

## Why the two original tests failed and what e2 changes

The combined catalog includes the explicit scalar-leaf caller choice. Two ARM source tests still expected the earlier complete input-schema hash. Independent comparison of the historical ARM catalog at `837f428583b8c2c781385220b2e18531b9cfc2ed` with the combined catalog found one precise difference: the additional closed `explicit_scalar_leaf` choice.

The repair adds the new full 11-input-schema digest, `de48ac1d973d6b0aba726ed9e3adb497354748f41908e1743675eeb35c27653b`, checks the exact choice order and the closed leaf fields, then deep-copies the inputs and removes only that choice. The entire remaining 11-schema object must equal the previous digest, `b8b6dce501e9c2410fa89070853d2c76bf7eb336601850c9f9274e5feb928dd6`.

Both old digest assertions and all existing caller/operator separation assertions remain. Each test adds 12 lines; all parent test bytes remain in order. Production code is unchanged. Normal source-contract generation changes only the corresponding two test hashes. The full Git comparison confirms exactly three changed paths and 3,247 unchanged source blobs.

`INDEPENDENT_SOURCE_REVIEW.json` records this source review. Its statement that a fresh e2 source run remained necessary describes the review stage; the subsequently completed original e2 run is separately retained in `SUMMARY.json` and the archive. This does not transfer 7e's earlier cold, native, device or Runtime results to e2.

## Retained originals and custody

`source-regression-originals.zip` contains 159 original members, 4,664,507 uncompressed bytes. The ZIP itself is 1,672,105 bytes with SHA256 `860455a17eda9bf16b4a7067824d5d9cc61d323a9dac6c8b8b4260173a815c68`. It retains both full 20-command runs, every command's script/stdout/stderr, both source maps, both native regression runs, normal contract preparation, the original patch, exact public Git commit body, source binding, independent review and terminal receipts.

`RETAINED_FILES.json` lists every member's byte count and SHA256. The archive builder reread the originals, checked each retained member, tested ZIP CRCs and compared all extracted bytes with those originals. Publication also verifies all transfer chunk hashes and the full ZIP digest. The retained environment records contain a closed set of host facts; inherited environment requests and secrets are not included.

Two archive-preparation failures are retained under `archive-attempts/`. The first identified a bookkeeping distinction between the report-hashed command body and its executed script file with the driver's final newline. The second used an incorrect guessed checkout directory for an archive-only Git read. Neither reran qualifications or modified their outputs. The successful archive reads the actual checkout and verifies e2's Git SHA1 and raw commit SHA256. `ARCHIVE_TERMINAL.json` preserves these scopes and the successful archive terminal.

## Boundaries

The source and native receipts remain attached to their respective exact commits. This capsule does not claim that all project, Runtime or official CI gates passed. The old 7e source failure remains a failure. The e2 result establishes this local source-command set only; fresh native qualification for a different source identity must be established separately.
