# Native cold core source-statistics controls

This directory preserves the complete original records for the source-derived structure binding in source commit `9ccb3c5d3c71ace0f4095f1ce3fea7951784b3df` (PR #1127). This is an independent component control; it does not qualify a full cold build or an installed release.

## Original archive

`complete-originals.tar.gz`: **5308667 bytes**, SHA-256 **57d695166e7ca5828d81aa357f02b7e1c3528d71bd25944e3dcdc7503f4b1892**.

The complete archive contains 78 regular files / 12755632 logical bytes. Its full GZIP/TAR extent, CRC and every member hash were read back before publication. The external manifest is 13446 bytes / `c5ed91171959dedef35f6ca7a1175d0b99b3432772d0377891c3aa1bf49499a8`.

The frozen plan is 7337 bytes / `f458cc094cb9839708f2f219a0fc7b9ab2e24b536b8846c0b51f66d501d7590b`; the observer is 10334 bytes / `e0e5dcab35a3abcd7e8c9e578b4d2509a678b5a56c89e93b873ebd90e91985b1`.

## Actual five original native controls

All cases ran the complete 504-node reference-core plan using the original retained toolchain, the original per-node budget and 180-second driver / 3-second cleanup. The plan retains all 33 target calls in each case. Expected values came from the exact assembly and the pinned original pure source-structure counter, never from the native result being tested.

| Case | Driver exit | Wall seconds | Complete journal nodes | Observed boundary |
| --- | ---: | ---: | ---: | --- |
| Current source-derived 128 / 1503 / 1153 / 1 | 0 | 0.696009252 | 504 | HIAQOK01 and HIAQST01 pass |
| Historical 127 functions | 1 | 0.671478473 | 497 | Refuses original stale function count |
| Historical 1502 blocks | 1 | 0.661414542 | 498 | Refuses original stale block count |
| Incorrect 1154 backward calls | 1 | 0.659618324 | 499 | Refuses changed backward-call count |
| Incorrect 2 direct self-tail calls | 1 | 0.672060812 | 500 | Refuses changed self-tail count |

Every original owner cleaned up and reaped its children. The independent reader decoded each complete AZ01/AZ02/AZ03 physical stream, live cache, backreferences and cross-chunk records. Its original three positive and six negative decoder controls passed. The exact native source-statistics bytes are `HIAQST01 / 128 / 1503 / 1153 / 1`.

Native suite report: 31106 bytes / `a632ae93162d0d4b8a60176fcf9f0ebc647ef34b1191ab746b5a430ca762e0be`.

Independent readback: 110996 bytes / `d56a232fef456ec169f697a18bc07e7db58db29a724c49207a86e27c85e21323`.

## Retained observation failures and scope

The first preparation rejected a metadata file as though it were an executable protected input; the second embedded JSON `null` in Python. Both held before any native call and their stderr records remain in the archive. The named third attempt passed without rewriting either failure.

The preceding independent full-cold candidate actually failed its stale node-497 assertion in two runs. Those failed runs and the two baseline passes remain separate evidence; this component does not convert them into passes and yields no performance conclusion. The corrected source must still pass normal authoring, original seven-stage derivation, complete fresh cold, and all installed-product gates on one candidate.
