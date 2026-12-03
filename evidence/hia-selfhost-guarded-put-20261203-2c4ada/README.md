# Guarded selfhost put: bounded component result

This isolated candidate has a small measured component benefit. It does **not** close hosted full cold timeouts and is not included in the common receipt/cwd release candidate.

The frozen source and pre-measurement plan are commit `374695ed3744afafb9fa868827c60b2dc48ac0b9`, tree `6514c28317ff07af2b4f04ed931335b91a0298c9`, sole parent exact D6. All five published source/plan/driver files were retrieved and compared completely before measurement. `FROZEN-GIT-READBACK.json` retains their SHA256 and Git blob identities.

## Change and correctness

Only generated function `f36` (`put`) differs from D6. A whole eight-byte range uses the existing little-endian word store. The overflow-safe guard checks `at <= length` before `length - at >= 8`. Short and huge-offset cases retain the ordered byte stores and the original first bounds trap; local cursor/shift reuse keeps the source inside its original static admission limits.

The final source has 8,187 operations, 1,506 blocks and 127 functions, against unchanged maxima 8,192 / 1,536 / 128. The initially oversized guard-only proposal had 8,199 operations and was rejected during preparation, not admitted by increasing a limit. Both proposals and the original source are preserved.

The original source/VM method passed in the prior tool observation (19.636 seconds). Its terminal text was not written as a standalone raw file; it is not invented in this archive. The original two native methods passed in 4.597 seconds, with zero failures/errors/skips, including B0 → B1 → B2, 640 functional native entries and 36 actual SIGILL cases. Their raw files and exact test observer are retained. Three earlier incomplete dependency-preparation attempts ended in setUp before any method ran; their original reports remain failed. The first observer's inaccurate cleanup flag is preserved as an observer defect; the final observer explicitly verifies cleanup after both actual methods.

Baseline B1/B2 reproduce the original 641,344-byte compiler, SHA256 `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`. Candidate B1/B2 are 642,294 bytes, SHA256 `07d5a3523746aaf33f8a427a61eb092f893a5c416b7f5304447e41dd5f0ba9bf`. These are component fixed points, not a new cold admission.

## All 64 registered measurements

Eight complete A/B/B/A blocks used both complete original and changed compiler sources in the frozen order. Each arm has 16 samples per source. Every invocation used the unchanged child, original 10-second CPU / 256 MiB address / 8 MiB stack limits, one-MiB output/workspace and original 20-second per-call observation. The additional component-wide observer was 240 seconds plus 3 seconds cleanup; it is not a replacement for any release gate.

Every emitted image was compared byte-for-byte with its registered complete fixed point, independently of which compiler produced it. No observation was removed, retried or substituted. `COMPONENT-REPORT.json` retains all native ABI-entry timings, child wall times and complete observed call wall times separately.

| Identical input for both arms | Baseline mean ms | Candidate mean ms | Candidate/baseline | Baseline median ms | Candidate median ms | Faster ABBA blocks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original complete compiler source | 535.328992 | 528.287587 | 0.9868465854 | 530.368541 | 524.882480 | 6 / 8 |
| Changed complete compiler source | 534.351798 | 527.435764 | 0.9870571528 | 529.968042 | 526.266102 | 7 / 8 |

The means correspond to 1.315% and 1.294% lower native compile time. Block ratios and full timing ranges include slower candidate blocks; this is descriptive evidence from one run, not a statistical significance claim. A component reduction of this size does not explain or resolve the larger hosted cold timeout.

## Environment and cost scope

This was a local Linux x86-64 container named `72045bd5d6b6`, reporting AMD EPYC 9V74 and affinity CPUs 0–8. Physical machine ownership or exclusivity is not asserted. Python 3.12.16 and its executable SHA, kernel/uname, start/end load and available cgroup observations are in the report. This is not the earlier physical AI395 full-cold ABBA environment or the hosted four-CPU runner.

The complete observer exited 0 after 43.448035956 seconds; the internal measurement loop took 36.873717387 seconds. Baseline and candidate B0/B1/B2 preparations took 3.150954686 and 3.125162339 seconds, and their original native times are retained separately. No deployment or model call was executed. General author/model cost is unknown and is not entered as zero. Archival/transport costs are separate from compiler timing.

## Original evidence

`guarded-put-all-originals.tar.gz` is 2,783,817 bytes, SHA256 `ab0405e605c171cd982ba41b9a559781215ff5482dfe4a7368b9f49522e1d579`. Its original tar is 15,575,040 bytes, SHA256 `50bd44ad149e0434adaf23462565f3b492947f740aae9ae4276bde748e6c9c9c`.

The tar stores 650 content-addressed objects and a complete mapping for 1,043 logical files / 163,755,471 bytes: all 64 raw requests, inputs, full output buffers, emitted images, receipts and stdout/stderr; both preparations; final and earlier failed native-control observers; frozen plan/driver; exact changed and baseline sources; and all materialized public component dependencies. Only Python bytecode caches are omitted. Every object and mapped original file was read again completely, with exact EOF, SHA, byte equality and physical mode checks. No product was executed during archival.

The component tree is explicitly a materialized subset, not a complete source checkout. The retained D6 support contract or delivery files do not admit the changed source. Integration still requires normal source manifest/contract authoring, original seven-stage derivation, and all original fresh cold, regression and installed gates against one common candidate.
