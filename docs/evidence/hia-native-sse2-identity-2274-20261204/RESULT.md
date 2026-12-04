# Actual native source contract for the 2274 selector source

This checkpoint installs the exact 371,573-byte contract produced by the original native source author on source commit `2274ed711e8e9141dd4175b7dbe539c28f20eb28`. It changes `docs/HIA_SELFHOST_CORE_SUPPORT.json` and adds the complete original evidence from that author and the same candidate's first source-control run. The contract was not rewritten by a Python projection.

## Original identity and source-control results

| Original episode | Original identity | Observed result |
| --- | --- | --- |
| Native source author, attempt 1 | Run 47367059496; job 145159596452 | SUCCESS; seven original root inputs, 53 preseed invocations, and the original preparation checks completed |
| Source-only control run, attempt 1 | Run 47367059426; job 145159596912 | 26 tests passed, no failures, errors, or skips; no native/provider dispatch |
| Ordinary Core source job | Run 47367059466; job 145159597555 | Actual HIA source regeneration and `check_hia_core_only.py` passed; the subsequent old release-contract check failed |
| Ordinary cold-transport job | Run 47367059466; job 145159597058 | Failed at the same old release-contract identity check |
| Ordinary verified-kernel job | Run 47367059610; job 145159596523 | Failed at the old release-contract identity check |
| Ordinary native job | Run 47367059466; job 145159597820 | Failed at `native product construction failed: native-owner`; the complete original log is retained. This record does not infer a deeper cause or a successful native construction |

The author wrote exactly one tracked source, the contract installed by this checkpoint. Its original stdout is byte-for-byte identical to that contract: SHA-256 `895dc4545ebb9f9053ac94f20a0bedc954990067b07b3d20cd9d4f281e8a5d36`, Git blob `7c9b4ae7462adfd24b9309d19de3247aff641bac`. The full original artifact retains the producer, its complete input and stdout/stderr, all preseed and preparation calls, and source inventories. The original author reported `whole_cold_qualified=false` and `whole_native_delivery_qualified=false`.

The actual source-control report is 1,865,787 bytes, SHA-256 `d3adc203c27908f240514c89d4cf4ec5b984edd46a2588a3ab37506428b87708`, Git blob `fa9a6a82291ed4394aa9f03972472e223084d475`. It preserves 5,944 before/after source entries, 100 loaded repository sources, all 28 candidate pins, and 409 Core VM calls. Unittest reported 38.340 seconds; the observer's measured span was 39.741265986 seconds. That span excludes final serialization and process exit, so it is not complete economic cost.

## Exact source closure

The actual contract retains the original 1,897-file native source domain. Only the 13 predeclared native source hashes differ from the original 2a contract. Each changed hash matches the exact published candidate blob. The other 1,884 source leaves have the original Git blob, mode, and type in both complete immutable trees. Every contract field outside `source_identity.files` is unchanged. `CONTRACT-CLOSURE-CHECK.json` records the complete comparison and all 13 old/new pins.

The two newly repaired dependencies are the checked nominal object-builder template and the link policy's role-zero source/object hashes. Their actual failing controls, fixed controls, exact whole-source inverses, and independent review remain in the parent checkpoint. The normal source regeneration success in this original CI confirms those checked sources are reproduced by the normal authors. It does not by itself qualify the selected native pipeline.

## Complete original artifacts

The original identity ZIP is 6,942,127 bytes with SHA-256 `318205b2debf9c1ed845d4d7588633c9923007e307d6632c224d80fbf4d28f72`. All 251 members and 40,913,174 uncompressed bytes were fully read and CRC-checked. Its 18 ordered base64 wrappers preserve every original ZIP byte. See `identity/ORIGINAL-ZIP.json`.

The original source-control ZIP is 609,262 bytes with SHA-256 `87f9821e2e21059550daf49f50adf7c31d8fbd78e979e79cb8b6380690064712`. All six members were fully read and CRC-checked; two ordered wrappers preserve every original byte. See `controls/ORIGINAL-ZIP.json`.

For either archive, decode each wrapper's base64, verify that chunk's SHA-256 and exact offset, concatenate all chunks in index order, and verify the complete ZIP length and SHA-256 before opening it. These encodings preserve data; they do not create execution authority. The separately stored raw reports, stdout/stderr, job logs, and original API response text allow review without decoding a whole archive. Physical integers inside original reports are retained as exact original text, without JavaScript JSON reserialization.

## Next original gate and limits

This contract change is a new immutable source candidate. The repository's existing native source-derivation workflow is triggered by this contract path and retains its original 180-second work, three-second cleanup, and outer observation limits. No result from that future original run is claimed here. No source-generation, proof, native-owner, or ordinary CI check was disabled to obtain this checkpoint.

The previous eleven-input identity run 47359528897 remains a distinct historical episode. The original 7341 local source-control session remains UNKNOWN, with no replay, replacement, or inferred terminal. Its unknown state is not resolved by this candidate's first CI. The original package validation failure and later ABI revision are independent episodes on package 379b; they are not evidence that this new selector pipeline executed.

No hidden maintenance task or model/provider turn was performed by these source controls. No ParentAdmission, complete study, selected native pipeline qualification, performance advantage, or complete economic cost is granted. The fixed maintenance budgets and denominators are unchanged. Complete economic cost remains null until the original measured boundaries and full coverage are available.
