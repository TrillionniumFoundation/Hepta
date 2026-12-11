# Canonical cold-catalog source repair

Base: public commit `055720fb344fd5f768b7782f56703752505d3eb7`, tree `a008d0da093cf2b160d97a71325aa30b756c8ff7`.

The first ordinary four-stage prepare reached a real native contract output but failed its final construction check. The original generic JSON writer changed only the cold catalog's top-level key order. The strict final-domain reader correctly rejected those different bytes. The original failed execution and generated output are retained separately; no native phase was rerun during this repair.

## Three-file repair

`tools/hia_native_final_native_prepare.py` adds one explicit statement replacement to its existing complete AST selector. That cold-catalog write uses the existing final-domain canonical encoder, validates the complete result with the existing `inverse_cold()`, and writes those bytes. The generic writer remains intact for other artifacts. The existing whole-function inverse restores the original AST after undoing every selected change.

`tools/hia_native_final_policy_prepare.py` retains the original `ENTRYPOINT_PINS` and adds one exact selector endpoint. Its full byte pin and unique complete edits-table relation reconstruct the previous whole selector before the original import inverse and original endpoint pin can pass. Both the complete prior endpoint and this explicit complete successor remain readable. This is necessary because the policy reader pins the entire producer entrypoint.

`tests/test_hia_native_final_publication.py` adds two ordinary positive checks. One uses the actual original `source_files` assignment and the actual selected writer statements with an in-memory destination; the output must equal the already-admitted canonical catalog byte-for-byte. The other checks complete `invoke`, `module` and generic writer AST bodies, the native-producer call, both whole entrypoint endpoints, and the full preparation factory. The existing publication factory test is also included.

## Verification and scope

The three final selected tests passed in 33.133 seconds. No native executable was started. `source_tests_v2.json` and logs retain exact commands, bytes and hashes. The first development run, before adding the policy entrypoint relation, correctly failed the existing endpoint pin; its `source_tests.*` files remain separate.

`scope_and_unchanged.json` verifies the three changed paths and eleven protected files. The original cold catalog, native contract, native authority, metadata, final source profile, original preparer, process-owner implementations, and current consumer profile/archive/reader remain unchanged. Old `COLD_PIN` and `ENTRYPOINT_PINS` are unchanged. No time limit, cleanup condition or qualification flag was relaxed.

The current consumer profile deliberately still describes its earlier publicly bound source. Both changed producer helpers and the existing test file are pinned by its added-source relation. This patch therefore needs a public source commit first, followed by an explicit pending re-freeze of the consumer profile/history/reader against that public commit. Default no-write checking must not silently absorb these bytes.

After review and that second public freeze, a fresh independent ordinary prepare must produce new inputs, native stdout and stage receipts. The prior `786a712c...` output belongs to the failed noncanonical-catalog run and cannot qualify the repaired source. The consumer native-production HOLD remains in force; a later admitted production successor needs its own genuine source/output relation.

## Files

- `patch.diff`: exact three-file patch against public 055720.
- `source_tests_v2.*`: final positive checks.
- `source_tests.*`: retained first development failure.
- `scope_and_unchanged.json`: protected-file identities.
- `failure_evidence_archive.json`: identity of the separate original prepare failure bundle.

The failed source worktree remains `/workspace/scratch/aafc30a1b256/Hepta-native-final-contract-20261211`. Its original stage output remains `/workspace/scratch/aafc30a1b256/native_final_contract_prepare_20261211`.
