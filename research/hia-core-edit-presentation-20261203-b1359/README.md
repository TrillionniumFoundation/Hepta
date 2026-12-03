# Native Core edit presentation diagnosis

This evidence explains the source correction in [Hepta #1105](https://github.com/TrillionniumFoundation/Hepta/pull/1105), frozen production head `d9d8e465703fa1cbb866b1d05b98a4ee6b54184e`. The diagnosis itself used the earlier exact `d10c0bf86a84590871a2382ba9a2068aa6078030` source and its admitted native compiler. It does **not** establish a completed installation or real business MCP campaign for the new common source.

## Observed defect and cause

The original complete `tests.test_hia_core_edit_runtime.check_release` function fails at its first valid `hia-apply-edit` call. The actual inner ELF returns 4 with empty stdout/stderr. The same failure already occurred in the [original exact-head native CI](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47099510995/job/144229248123). Running the inner ELF establishes that this failure precedes the packed launcher.

The unchanged response adapter invokes `public_presentation_start` with the edit syntax operation. The common input map incorrectly supplies `core_nominal_build_hash.hepta` for all ordinary CLI roles. That specialization accepts only the hash operation and returns `0xfffffffd` for the edit operation. The adapter interprets it as failure. Complete source inspection and the syscall trace agree on this boundary.

The source correction selects complete nominal component inputs for ordinary roles and retains the specialized object-build map for `build_object`. One role-specific map now determines the compiled source union, linked parts and embedded-image verification.

## Actual comparison

Both runs build the original eleven ordinary inner ELF roles through the existing sealed native source and link stages. The original full Core release builder is not invoked or retried.

- **Original**: 48.893873984 seconds, exit 1 from the unchanged original comparison. Its first valid apply returns 4 and no output.
- **Counterfactual**: 55.359793906 seconds, all **56 unchanged edit and impact comparisons pass**. Only the private diagnostic process's presentation map is changed. No production source file, original assertion or budget is edited.
- Both runs retain the original diagnostic wall limit of 180 seconds and 3-second child cleanup limit. Both reach ECHILD and verify every original source file's bytes and physical mode after execution.
- The same 1,908-byte first input has SHA-256 `1c5c02d8d9d75b702ac3d2d3dcc179c6572384759d789e132f83e3d8b24d734b`. The counterfactual output is the complete independently expected 3,474 bytes, SHA-256 `cc5e3d6b0219114b948b0bc2c7726e6aa1f9d196172c842676448e55555355c0`.
- A separate strace observation reproduces each corresponding return code and complete stdout. Each PRODUCTS.json records every actual ELF size, SHA-256, raw ELF header and native adapter/link identities. The full native ELF files remain with the corresponding immutable diagnostic task directory; this evidence commit contains their complete identity records, not copies of those binary files.

The native cold input is the previously fully reread d10 report (261,557 bytes, SHA-256 `e209ec746f5abb30df5541f43f6f7054d5399e1a9e4f3de547df95fd9bc73897`) and B3 compiler (641,344 bytes, SHA-256 `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`). The source inventory has 8,594 files. This historical diagnosis is not relabelled as the common 1,898-input native campaign.

## Files and provenance

The original and counterfactual directories contain complete raw owner reports, original comparison reports, product identities, process stdout, syscall traces and the exact commands executed. The original input and independent expected output are retained, alongside the counterfactual's actual output. OBSERVED-FILES.json records sizes and SHA-256 from complete no-follow operator readbacks.

The observed-process-status.json files contain full authoritative runtime observations for the original job `1a23c4a2cb4-e37d-52aa`, counterfactual job `1a23c4e7314-e37d-52e0`, and first observer attempt. They confirm terminal publication and complete durable logs. They are observations of the durable owner, not substituted native exit witnesses.

The observer-v1 directory preserves an earlier setup failure: the observer accidentally called a public private-artifact-descriptor inspector on an ordinary inner ELF. That attempt failed before comparisons. The subsequent observer records the actual inner ELF header and relies on the unchanged native linker/image checks plus actual original execution comparisons.

The older unknown full-Core build is untouched. The exact d9 common source still requires its own cold build, complete packed release/object tests, installation, loaded-machine-code checks, and real MCP adoption, rollback and restart evidence.
