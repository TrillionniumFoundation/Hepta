# Current Core workspace pipeline: declaration consistency candidate

## Result and scope

The current compiler pipeline has a **primitive v6–v9 source acceptance path**. Three retained declarations still say v6–v8. This candidate changes exactly one byte in each of three source files, from the upper-bound character `8` to `9`. It changes no parser, compiler, admission rule, capacity, timeout, process owner, test, HIA program, or qualification result.

The reviewed subject is commit `1c4823c96d1223ced35020124fc4467e92bdf9c5`, tree `d62ba5cbf0c34b6c2cd15e7ce6b7713ca0d4b2df`. Its normal package input was `c5ba1b963bc6c0b993c4b0ed79591526fa154d94`. The frozen subject was not edited. The candidate files are separate copies under this evidence directory.

This is a source/data conclusion. Neither the native pipeline tests nor any compiler, VM, installed fixture, Worker, or product workflow was run for this review. Source acceptance is not a substitute for a successful current-source native execution receipt.

## Actual source path

The builder `tools/build_hia_core_workspace_pipeline.py` (Git `b6fd5e94c65d40c225b948ac20be25497fc502b7`) selects the current workspace JSON program, full Core admission, Core JSON frontend, pipeline packer and `selfhost.hepta`. It already describes the emitted pipeline as primitive v6–v9. This is the explicit compiler-pipeline route; the separate scalar workspace materializer remains a v8-only route.

| Component | Actual source finding | Fixed source |
|---|---|---|
| Workspace JSON policy | Preserves the declared primitive schema and requires one schema across the workspace. Its primitive schema set includes 1 through 9; it does not by itself establish the narrower compiler range. | `generate_hia_core_workspace_json.py` Git `27616082a489fdc8fc7c52465098451f36c6fd17`; `hia_schema.py` Git `a8e23949c5db502fd77564915b95d19d0714bc8c` |
| Full Core admission | Uses the version decoder for 1 through 9 and the per-opcode minimum-version policy. Earlier schemas do not gain v9 operations merely by reaching this stage. | `generate_hia_program_shape.py` Git `ead0a5cedfb5427653405b8a5c69522d7e2a5d2f`; `generate_hia_core_admission.py` Git `34c16bc6e014e881bd008cd417eae85f61ebb673`; actual `core_admission.hepta` Git `9c5d0f678e06fad0875dbc729b5bf3e822dcb1ee` |
| Current frontend | Explicitly recognizes v9, v8, v7 and v6; rejects a zero/no-match selection; emits the selected original version. The actual HIA frontend contains those four matches and selections. | Author Git `6687faedaa735f31b596e2cfc7b1d54b35cc53dd`; actual `core_json_frontend.hepta` Git `143a5ab29f0aa007dce429744b9af15c0ad9d012` |
| Current compiler | Accepts the contiguous four-version range beginning at v6 and records the actual schema. The actual HIA entry implements the same range check. | Author Git `a44802ed7a96e21f4efa031980aaf12bec6ffdee`; actual `selfhost.hepta` Git `939ff2b759465793faab3d48725ef51a84fb9028` |
| v9 word operations | Opcode declarations require version 9; the compiler helper checks the recorded schema before accepting word-memory operations. | `hia_opcodes.py` Git `d707bf40cd234920954d5adf9fa1ec8069e8c731`; `hia_selfhost_word_memory.py` Git `e011abf973a365bc247bb4ba78103db5bab6ea41` |

The intersection of these selected stages supports the declaration v6–v9. The header schema of an implementation HIA program is a different fact from the range of input schemas that program parses. The primitive 1–9 leaf route and the v8-only workspace materializer were not substituted for the actual selected pipeline.

The candidate retains the requirements for one explicit version, nominal-type refusal, no silent upgrade, existing feature rules, mandatory admission, original capacity bounds, and the existing qualification gates.

## Existing positive and negative controls

The current `tests/test_hia_core_workspace_pipeline.py` (55,776 bytes, Git `92287dbe8b8daa74b649211141198c3e256f48b0`) contains both:

- original/modified multi-module projects across v6, v7 and v8;
- `test_real_SHA_multimodule_install_restart_saved_requests_and_rollback_without_host_compilation`, which builds the word-memory and non-word-memory SHA projects and explicitly iterates versions 8 and 9.

The same file contains `test_semantic_policy_and_feature_refusals_keep_empty_stdout` for older schema, mixed versions, nominal inputs and other semantic refusals. `tests/test_hia_word_memory.py` (Git `5c997db3d9a94e8b4a8845b4e0abb3f6a17dbe1e`) contains the refusal of word-memory operations when their input schema is changed to versions 1 through 8.

These are reviewed test sources, not newly executed tests. Two retained workspace logs (Git `570a5a38a516f319c0313c564f55bb0c29fb30a0` and `5278e36793ae280ce1f31f6ba9485fddb7d3a851`) each record 19 source/custody/input controls. They do not include the named native v9 pipeline method. The separate 132-test primitive-leaf log (Git `41fc3c1d85094d02cc8aa00ee4f68283b036c116`) has a different product scope. None of those reviewed logs is promoted to current `1c4823` native v9 pipeline qualification.

An exact current-source native v9 pipeline execution receipt was not established by the reviewed records. That is a specific evidence limit, not a claim that no such record exists elsewhere.

## Three exact candidate changes

| Source path | Original Git blob | Candidate Git blob | Size |
|---|---|---|---:|
| `docs/HIA_CORE_WORKSPACE_PIPELINE.md` | `f95b5763bb72a18494c7f57630169ceeba77f316` | `5b99c6e4158dc02812555a80f4537dbab602bd06` | 9,225 bytes |
| `tools/hia_selfhost_contract.py` | `790376c30ecd4ecf86938c8d1bb85e4d26223887` | `a4f602e5f2f603ab1fbe6761b1f9bfa68648a5bf` | 445,143 bytes |
| `docs/HIA_NATIVE_SELFHOST_METADATA.json` | `4eba09f3558dafc3c0fcf8701b06a03ea09161b9` | `16a6fa974628337a89cf6f8545e61ceae32bba8d` | 142,625 bytes |

The documentation changes its one compiler-pipeline sentence. The author and native input metadata change only `core_workspace_pipeline_application.Core_profile`. The 2,160-byte complete diff has Git identity `f2dd0dd00abc34a3cee04d3bb17bda99bca9a0f5`.

The checker independently requires the complete original bytes after the exact reverse substitution, identical lengths, exactly one changed byte per file, identical Python AST after restoring the one string, and identical JSON after restoring the one field. The metadata's empty `source_identity.files` remains empty. It also verifies all 37 reviewed original files against the complete original normal-run source map, whose full content identities were already compared with the fixed final Git tree. This does not assert a new physical observation of that old runner.

## Why the native input metadata is part of the correction

Changing the Python support author alone would leave the native path's declaration stale.

`generate_hia_source_release_cold_admit.native_authority_contract` (Git `f863059df3f8c69d54fdbc833b96b682b5b5343e`) reads the actual native input metadata, requires its initially empty source-file map, copies that metadata and fills the actual source identities. It does not replace the workspace description from the hosted support author.

`hia_native_cold_prepare.py` (Git `08800aee233cae347831b5ec079745c4f2665634`) reads the metadata bytes, passes them with the inventory to the actual source-contract producer, compares the actual product with the expected native authority contract, and checks that the metadata input stayed unchanged during prepare.

There is also a narrower metadata writer in the normal preparation chain: `generate_hia_cold_source_phase_plans.source_outputs/generate` (24,643 bytes, Git `470542459105883d292d6e1b968bc91a1f229e3b`). It validates the complete 60-phase catalog, updates only `native_cold_qualification.phase_plan_catalog`, and serializes the metadata. This writer does not regenerate the workspace pipeline description. Therefore, “prepare reads metadata” must not be generalized into “nothing in normal11 can write metadata”; the correct fact is that these existing stages do not synchronize this particular field from the hosted author.

The hosted `generate_hia_selfhost_contract.py` (Git `f6da215967fe8ee310778fb4a89ab92213a53724`) explicitly refuses to overwrite a native-domain contract. This candidate does not bypass that restriction.

## Generated support and qualification boundary

The current generated `docs/HIA_SELFHOST_CORE_SUPPORT.json` remains exactly Git `06846a494c6ce0d6f35ae76f816dc4c35cac3c68`, 376,045 bytes. It was not edited. Its native source map contains 1,912 other files. The native input metadata is in that map; the documentation and hosted author are not. A candidate with the metadata correction therefore changes a native authority input even though it changes no executable rule.

A pure comparison with the retained contract shows four existing differences for the frozen `1c4823` subject, and five for this prospective three-file candidate. The additional difference is exactly `docs/HIA_NATIVE_SELFHOST_METADATA.json`. The full lists are retained in `SOURCE_CHECK_RESULT.json`; this calculation is not a newly generated contract.

A future integrated source must go through its existing package/source relation and normal native contract-production sequence with its own exact input identity. Current source53, normal-generation, construct, cold, or installed receipts must keep their original subjects. This review creates no replacement product receipt and requests no product execution.

## Check originals

`SOURCE_CHECK_RESULT.json` records the actual standard-library source/data check. The first observer attempt is retained under `failed-attempt001/`: it incorrectly expected the original snapshot's empty error collection to be a list. The pinned original snapshot uses an empty object. The follow-up changes only that exact schema assertion to `errors == {}`; it does not accept nonempty errors. The candidate source bytes did not change between observer attempts.

The successful source/data check returned zero in 0.419996795 seconds and records 37 fixed original files, three candidate files, three changed bytes, complete inverse checks, and no product execution. The earlier failure remains an observer failure and is not attributed to Hepta.
