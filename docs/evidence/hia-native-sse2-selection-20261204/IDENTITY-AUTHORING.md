# Native source identity repair profile

The original verified gate for source commit `1653b57c808afc73c4f641a6aa2d3f9031dde049` failed because its inherited native source contract still describes the exact 2a source closure. The evidence-only child `9287a42f4d61ea18bc87df5bc0af3ced61dbb362` retains that failure and the separate 23-control source-CI pass. Neither result is overwritten here.

This development workflow invokes the **unchanged original native source-contract producer**. It does not handwrite expected source hashes into the published contract or change the original release check.

## Frozen differences

The original 2a authority has exactly **1,898 paths** and the native contract lists **1,897 files**, excluding the contract itself. Its complete 114,089-byte authority is pinned by SHA256 `5f55bc5620576b2fc89d0016d4de31d7e1715c0555145e571038e3e2c4031e51` and Git blob `982b56ee2cbd4ebcd24746bdb0845d5eaca59bbf`. The selected capture profile is the already published `common-1898`.

Only eleven existing native inputs differ in this candidate: the ten checked HIA outputs and `tools/hia_core_edit_build_object.S`. Their complete new pins and the original contract hashes are frozen in [IDENTITY-AUTHORING-PROFILE.json](IDENTITY-AUTHORING-PROFILE.json). The native path set, metadata, language acceptance and budgets stay fixed.

The existing general authoring workflow retains older F8-specific constants: 1,882 paths, three Worker input pins and an older Page record. Those values cannot be used for the 2a/SSE2 source closure. The new separate workflow selects the actual frozen 1,898-path profile and eleven input pins. It reads the actual current Page record, with its 220,902-byte complete scheduler and unchanged 1 MiB maximum. It also retains complete byte equality for both the original legacy Page record and the current Page record. No existing workflow is edited.

## Original execution and output boundaries

The same seven original bootstrap roots are captured from commit `10d5d035788cf61cad9db5cb83063d4d0e777fa7`, with its exact sole parent and all complete root pins. The original preseed must produce its actual **14-source, 53-call** result. No target or successor compiler may be substituted.

The original `capture_hia_native_source_manifest.py` reads every committed source through its descriptor and Git binding before preparation. The preparation must use that same source identity and all 1,898 paths. The original `hia_native_cold_prepare.py` performs native contract production, deterministic repeated recipe generation, complete source checks and unchanged acceptance comparison.

The exact 60 qualification phases and 479,882 qualification nodes remain. Original per-call timeouts remain: 30 seconds for preseed calls and the native contract producer, and 120 seconds for the preparation's ordinary invocation boundary. The later real cold qualification still owns its original 180-second work and 3-second cleanup gate. This authoring job has the same original 20-minute orchestration bound.

The authoring output must preserve the eleven selected input byte strings, regenerate only the original narrow allowlist of derived Worker/cold contract outputs, keep every unrelated tracked file unchanged, and export every actual changed output with complete bytes and hashes. The native contract's metadata must exactly equal the original metadata after replacing only the source-file hash map with the actually produced new map. Failed, unknown or skipped steps remain in the original report and artifact.

This source authoring does **not** run the selected SSE2 kernel path or a performance workload. The native tools it runs construct the source-contract producer and serialize the source identity through that producer. A successful authoring result would still need independent normal source derivation, fresh native construction, actual installed package acceptance and the actual selected object/link/proof chain. The authoring result grants no whole cold, delivery, installed package, study or performance qualification.

The original 379b package, failed 77-case attempt, UNKNOWN ABI staging job and UNKNOWN local session 7341 keep their original identities. No provider, model, hidden heldout task or AI395/ROG workload is introduced.
