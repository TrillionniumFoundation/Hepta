# Original 379b package: ABI projection repair after the first actual validation failure

This is a new source candidate based on the frozen checkpoint in draft PR 1162, commit `301eef2c908e30b038011c8b0f6626d862325d7a`. It repairs the adapter’s interpretation of the already frozen public source and ELF ABI. The original package, profile inventory, command owner, budgets, inputs, copy layouts, compiler flags, and old checkpoint remain unchanged.

**The first actual episode failed. No validation case passed or ran in that episode.** The new source has passed pure replay and regression controls. A new actual episode must use its own frozen request and fresh output, after the operator releases the native window. Source controls do not authorize a study, parent admission, or private task.

## Original observed failure

The original AI395 job is `1a2411491a7-e37d-99ec`, key `hia-kernel-original379-untimed77-b1359-20261204-v1`. Its authoritative terminal is FAILED, exit 2, without a timeout. Complete stdout is 106 bytes and stderr is empty.

The original request is 1,564 bytes, SHA-256 `5eafa6a67a5c4f00abfc00da5f2eb4f865b60828ca1e5a3591600b3c69f22dcc`. All 23 dispatched commands completed and their original owners observed kernel ECHILD, reaped the original leader, and retained no direct children. This establishes the recorded process boundary; it does not turn the episode into a successful validation.

The commands identified the actual toolchain, compiled the three validation/runtime helpers and the C, C++, and Rust references, observed the runtime, and compiled the direct scalar, verified scalar, and SSE2 sum images. The native builder returned the complete SSE2 sum ELF and a successful build report. The adapter then rejected that report before dispatching zero/copy builds or any of the 77 numerical validation cases.

The concrete error was `CampaignError: only the frozen primitive public fixtures are admitted`. The original adapter required program schema v1 for every mode. The existing public span fixtures use v8. Two additional mismatches in that same path were established from the complete original sum bytes: all span images export `calculate`, while their filenames differ, and the original SIMD report binds the raw supplied source SHA rather than the canonical JSON SHA.

| Mode | Original source file | Original schema | Native export |
|---|---|---|---|
| scalar | multiply_add.hepta | hepta.hia.program.v1 | multiply_add |
| sum | sum_u8.hepta | hepta.hia.program.v8 | calculate |
| zero | all_zero_u8.hepta | hepta.hia.program.v8 | calculate |
| copy | copy_u8.hepta | hepta.hia.program.v8 | calculate |

The repaired adapter first verifies the exact frozen full bytes for the selected mode. It does not admit arbitrary v8 programs. It then checks the original export, final ELF function extent and text hash, source digest, original attached checker identity, ISA, unroll, tail, and validation scope. The verified scalar path retains its five original obligation roles and its raw supplied-core binding; both scalar paths retain their original canonical top-level source digest.

Both the measured-campaign dispatcher and the limited-validation dispatcher now use the same separate native export mapping. Source filenames stay unchanged. The validator pins the complete revised adapter file.

## Original evidence custody

`ORIGINAL-TERMINAL-ARCHIVE.json` is the complete read-only archive of 225 original files, totaling 8,529,444 uncompressed bytes. It contains all 161 files in the 23 original seven-file command receipt directories, all six actual compiled libraries, all three helpers, the original request, final result, validation plan, and original journal projections. Every archived file has complete bytes, SHA-256, and an actual nine-field physical tuple.

The archive collector read every original file twice and compared the archived command receipt tuples with the exact integers in the SHA-pinned original RESULT. Its output is 2,098,699 bytes, SHA-256 `2856dd9e8def47b53d038675a58e6dd9ce28b685daa07724dc74fc36488e1827`, Git blob `436ddb3280508840b48fc90175b03bffc9abec02`. Complete Git readback, every ZIP member byte/hash, and every original receipt tuple were independently checked locally.

The original RESULT is 1,584,467 bytes, SHA-256 `86390c54e275bde0a163f363e4232227d3d9fe683ec62f1e5fb2e6898e3afb86`, Git blob `d36425e3b62fb93eef439999cca06d1ee923e5bd`. The focused original sum replay corpus is 63,751 bytes, SHA-256 `cfecd4938366758118010dee5376957567cff7de36432ef06dee9529e9944685`, Git blob `6c0bcc2d13f45a0edc6bd12e9e4798b224d48b3f`.

The first read-only collector failed independently. JavaScript parsed and serialized a nanosecond timestamp above 2^53, changing the original integer `1796388199799690894` to `1796388199799691000`. The physical gate correctly refused that changed declaration. Job `1a2411e94ba-e37d-9aa4` remains FAILED exit 1 with its complete 230-byte stderr. The revised collector directly parsed the original SHA-pinned RESULT bytes inside Python and preserved every integer. Its distinct job `1a241265136-e37d-9b2d` succeeded, exit 0, with complete output. Neither collector ran native business code, read the large package, or granted a new capability. The failed collector is not erased.

`OWNED-EVIDENCE.json` retains the original host/staging/execution requests and tool returns, both collectors’ original requests and terminal output, and the complete before/after control records. Raw original JSON is retained as raw text; parsed floating-point projections are not used as physical authority.

## Controls and their limits

A test using the full actual sum stdout, actual 13,560-byte ELF, original source, and original packed-builder identity reproduced the failure on the unchanged 71,592-byte adapter (SHA-256 `52902ffc73b38d3bc01e02f48b80322c977a08905ec6e477053c15b1fa93bbfe`). The first result is one error, with all six recorded input files stable. That original evidence is retained.

After the repair, 60 targeted controls passed with zero failures, errors, or skips in 0.453 seconds (0.561148960 seconds outer local interval); all 28 source/input files were unchanged. These comprise 14 new actual-byte/data controls and 46 existing adapter/limited-validator controls. They cover the actual sum and two actual scalar reports, rejection of a canonical SIMD digest, changed raw source, another mode’s source, a filename substituted for the export, mutated ELF function bytes, a changed dynamic symbol, missing validation fields, unchanged fixed denominators, and exact original archived integer tuples.

No native image was executed and no provider was called by those controls. No PackageReadback or OwnedCommand is fabricated. The actual sum report’s parsing success is a data check, not a proof of all-input behavior or a completed performance comparison.

## Costs and fixed denominators

The original RESULT records a known interval union of **18.922945743 seconds** on the original host/boot. The source/request/package setup interval and the active caller interval overlap, so their union counts the overlap once. Nested original command, proof, and receipt-read intervals are retained and are not added again to that enclosing union. The original complete package/member read occupied 1.901793101 seconds within the recorded setup.

The successful later archive operation records a separate 0.704112997-second read-only interval on that same boot. The failed archive, external staging, tool/API reads, later controls, final serialization, and outer caller termination retain their own recorded or missing boundaries. No missing interval is filled with a deadline or inferred from process absence. **Complete economic cost remains null.** These wall times are not measured kernel performance.

The first episode keeps all 77 validation rows unattempted. All 2,489 measurement rows remain present, including the same 1,242 source-unsupported rows. Zero measured samples exist. A fresh revised source episode does not replace or improve the old failed episode.

## Registered next finite episode

`PROTOCOL_PACKAGE_ABI_REVISION_V1.json` freezes the revised complete source pins and the intended next public episode before dispatch. It retains the same 77 cases, five native build modes, three span lengths, C/C++/Rust/SSE2 arms, every original copy layout, 257 scalar intermediate checks, 120-second command allowance plus the original 3-second cleanup, 10,000 ms internal proof allowance, and 10-second identity commands. The original 2,489-row measurement inventory and all maintenance budgets remain unchanged.

The new request must identify this revised adapter and validator, use the original 379b package and its 369 actual members, and name one fresh output directory. It stops on the first failed or unknown original command. It cannot retry an unknown request, replace a case key, add model calls, or run a timing campaign. Operator coordination is not a proof of host exclusivity.

The revised source does not make the current parent qualified, create any of the eight private tasks, authenticate a whole study, retain otherwise missing internal original proof queries, prove hardware/ISA correctness, or establish an Agent/NDU advantage. Those limits remain explicit even if a later finite public validation succeeds.
