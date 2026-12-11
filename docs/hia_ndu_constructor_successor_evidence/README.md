# NDU constructor successor evidence

The native records describe independent component construction on public source
`6727d9d655e8465c165568669fd1ea4976cdf773`, tree
`28a27036ad34cc40577b51fa37a986d781c162cf`. They do not qualify a later combined
checkout or transfer an older cold/release/install result.

| File | Meaning |
| --- | --- |
| [construction.json](construction.json) | Original observer report: 165 calls; two complete eight-member constructions; two independently constructed normalizers; source identities rechecked at completion. |
| [native-calls.json](native-calls.json) | Complete ordered call ledger, including program, input, stdout and stderr identities, original deadlines and physical observations. |
| [successor-contract.json](successor-contract.json) | Exact contract discovered before the two original stage constructions; byte-identical to the current rank contract. |
| [context-records.hiadat](context-records.hiadat) | Actual complete 192-byte context identity input. |
| [complete-native-checkpoint-manifest.json](complete-native-checkpoint-manifest.json) | Complete 152-file native directory: 119,743,554 bytes; all 129 distinct program/input/output streams decompressed and matched to the full 165-call ledger. |
| [complete-native-checkpoint-result.json](complete-native-checkpoint-result.json) | Location and exact identity of the full native checkpoint archive; no new execution qualification. |
| [source-controls-v1/result.json](source-controls-v1/result.json) | Preserved first source gate: 49/53 passed, two failures and two errors. Full stdout and stderr are adjacent. |
| [source-controls-v2/result.json](source-controls-v2/result.json) | Complete final source gate: 53/53 passed in 35.637840 seconds, original 240-second outer bound. Full stdout and stderr are adjacent. |
| [historical-f2b85b9-controls.json](historical-f2b85b9-controls.json) | Preserved unsuccessful complete historical snapshot check: one passed and three errors. |
| [historical-f2b85b9-controls.stderr](historical-f2b85b9-controls.stderr) | Complete original failure details; no failure was overwritten by the later snapshot result. |
| [historical-ddcf229-controls.json](historical-ddcf229-controls.json) | Four original package methods passed over the exact complete public ddcf229 snapshot. |
| [historical-ddcf229-controls.stderr](historical-ddcf229-controls.stderr) | Complete original four-control output. |

The native construction report is 75,216 bytes, SHA256
`02deede36f98ad094337a2887242bccbb2b04c622a2f63dbc7bb4cbc84482f8c`.
The call ledger is 112,547 bytes, SHA256
`2864e2abda0a5048ac1f4ce23686848e4e0e71d9c0885a1865ec587d4b72a09f`.
The actual context record is 192 bytes, SHA256
`5b949f2bcd7396be22b5705d0ac859fd720c414b27f03b3a136755d268ab6e8d`.

Complete emitted native files and the gzip content-addressed program/input/output
store remain in the original durable execution directory on ai395:
`/home/qq/hepta-runtime-ndu-successor-44de-v1/native-construction-v1`.
That directory contains `construction-1`, `construction-2`, `normalizer-1`,
`normalizer-2`, and `native-calls`. A path recorded here is a location for actual
bytes, not a substitute for matching those bytes to the complete identities.

An additional complete checkpoint is retained at
`/home/qq/hepta-runtime-ndu-successor-44de-v1/complete-construction-checkpoint-v1/complete-native-construction.tar.gz`:
66,375,816 bytes, SHA256
`f460bc3939017cdb1b7dad9e745af15f4e9ea7dec5b2527d0d12c6e9d1a7893d`.
It includes every original native-directory file and its complete manifest;
the original directory remains unchanged. The 35,370-byte manifest SHA256 is
`68a5f90520ef695174d87ca92681cc2fdb8dfdc9a871ccaba00fbb709f73585f`.

The new source relation retains complete original classes, IDs, ordering and
counts. Four methods select an explicitly historical public source-data tree;
their outcomes do not claim current source, native, cold, whole release, wheel
or Worker qualification. Current constructor and package assertions run
separately. See [the design and scope](../HIA_NDU_CONSTRUCTOR_SUCCESSOR_V1.md).
