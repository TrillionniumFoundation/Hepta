# A12-r2 source and current-component evidence

This evidence belongs to producer `a6f51265b222ef9491b5ef9b222d742d8ead0b91`, tree `70b6e2cff7ab7b8e09a65775c18a34ca56c68ef7`. It records **87 source controls** and **368 actual component calls**. Complete ordinary-entry qualification remains separate.

## Original results

| Gate | Original job | Result | Original budget |
| --- | --- | --- | --- |
| First A12 source | `1a2733471a7-10ced-16d02` | 86 passed, 1 failed, 0 skipped | 900 + 3 seconds cleanup |
| A12-r2 source | `1a2734a3ff4-10ced-16e73` | 87 passed, 0 skipped; 363.233149637 seconds outer | 900 + 3 |
| A12-r2 components | `1a27351ec81-10ced-16f28` | 17 checks true, 368 actual calls; 153.822557845 seconds outer | 1830 + 3; 120 per call |

The first failure remains verbatim. Its historical-tail assertion needed to undo the five exact named definitions and unique hookup before checking the unchanged full 20,842-byte old tail. The r2 change is test-only; production bytes did not change. Neither the first A12 failure nor the earlier B8 whole-entry timeout is rewritten as a pass.

The source gate runs the source-history check, contract check and full constructor module. The native gate performs all three graph stages twice, preserves all 368 ordered calls, and completes the full zero-native CAS byte replay. Its 2,209 actual captured source inputs include all 13 canonical assets. All 11,027 tracked files, physical identities and five supplier inputs match before and after. Both owned gates completed before the original deadlines with complete cleanup and final kernel ECHILD.

## Archive and readback

`SELECTED_ORIGINALS.zip` is 2,122,694 bytes, SHA256 `178860c0f279a2e6eccb726e0d246ea3c16d294b8a9b734a9f464dbe5cafa7fb`. Its 21 members total 10,984,447 uncompressed bytes. The complete component JSON is 3,938,762 bytes, SHA256 `74d77862994b0d951968a50dcdbfb9f4b42484968ca361473505177e6b0f9d0b`.

The archive contains the complete component report; original result, owner, stdout and stderr; full before/after source hash and physical maps; full supplier maps; source-gate result and log; source freeze; both actual audit drivers; and the first A12 source failure. `ARCHIVE_MEMBERS.json` lists every member size and hash. It is explicitly a selected archive, not the entire on-disk CAS. Raw inherited-environment requests remain private; their hashes are preserved in the original results. Absolute paths in retained records identify original custody.

`ZIP_READBACK.json` records lossless local verification of all regular safe paths, CRCs, sizes, hashes, full-map equality, 2,209 capture hashes and all 368 records. This post-execution readback performed zero new native calls and does not grant execution authorization.

## Scope

The implementation shares one actual Root input owner across three acquisitions only within one synchronous `original_profile`. Original comparisons and source, physical, loaded-identity, callback and finally checks remain. The owner closes before the retained-reader callable is returned; each later profile or graph operation constructs its own owner.

The evidence does not establish a general speedup, whole ordinary preparation, whole native delivery, execution authorization or absolute safety. B9 is a separate three-file consumer tree and requires its own full source gate and unchanged ordinary 1830-second entry.
