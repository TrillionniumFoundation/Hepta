# HIA: current implementation and acceptance

This index records evidence for exact source revisions. Updating it creates no new source qualification, activates no production worker, and retires no existing owner.

Full findings: [Chinese architecture audit](audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md), [structured audit and blockers](audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.json), [exact a7 local qualification](audit/evidence/a7a68d6-qualification-summary.json).

Observation snapshot: 2026-12-12 05:58 UTC (2026-12-12 00:58 America/New_York). Each result retains its original source and process identity; individual CI observations below retain their own timestamps.

## Current source identities

| Scope | Recorded revision | Status |
| --- | --- | --- |
| Hepta main baseline | [4eb5d124](https://github.com/TrillionniumFoundation/Hepta/commit/4eb5d1242f49745f5bceb2134e2db5f189952478) | Main baseline; separate from the candidate |
| Runtime main baseline | [7f0d5f16](https://github.com/TrillionniumFoundation/hepta-runtime/commit/7f0d5f16ed0a44fd111e906aad73dbc7cf90ec0d) | Main baseline; separate from the candidate |
| Hepta original qualification | [a7a68d6f06dac75012c8d49970a3984231c27a42](https://github.com/TrillionniumFoundation/Hepta/commit/a7a68d6f06dac75012c8d49970a3984231c27a42), tree `2d904fd4dfbccc3442c0aeeeb150f291dd03f042` | Local gates and both original official source jobs passed; both original native jobs failed at step 45; those failures remain recorded |
| Hepta CLI control successor | [c6d8ea6d0a6406a43aaa4227992510ee8f3374d3](https://github.com/TrillionniumFoundation/Hepta/commit/c6d8ea6d0a6406a43aaa4227992510ee8f3374d3), tree `091c5aa3a13fd750f8796743bd210524ee4c8cd1` | Same [PR #1285](https://github.com/TrillionniumFoundation/Hepta/pull/1285); README, CLI test and generated contract only; 24/24 development CLI controls retained; distinct matching-source cold 11/5049 and CLI 24/24 passed; its original full CI remains pending |
| Runtime original candidate | [c3ad0db7857a8f257a8f8f4ba42f0a8ba409d876](https://github.com/TrillionniumFoundation/hepta-runtime/commit/c3ad0db7857a8f257a8f8f4ba42f0a8ba409d876) | [PR #454](https://github.com/TrillionniumFoundation/hepta-runtime/pull/454); private and official HIA Rust each passed 75+75; common MCP/SSH passed; audited retains FAIL/HOLD; three original broad jobs ended CANCELLED |
| Runtime successor | [46ee84c1810709fa28b0791a64f13d8303ffe542](https://github.com/TrillionniumFoundation/hepta-runtime/commit/46ee84c1810709fa28b0791a64f13d8303ffe542), tree `590467540e01a5463ecd5e3f0514a9b2b744114f` | Same [PR #454](https://github.com/TrillionniumFoundation/hepta-runtime/pull/454); two-file CompletedProcess correction; source groups 11/65/29 passed; original common run SUCCESS; audited, HIA Rust and three broad jobs in progress as of 05:52 UTC |

The earlier Runtime `84b83a352c0ec92070a2f5594007909313318a18` candidate in [PR #453](https://github.com/TrillionniumFoundation/hepta-runtime/pull/453) completed its full original CI with producer pin [7fedbee0f186ea3cc1d67987912697d6ce0f30a2](https://github.com/TrillionniumFoundation/Hepta/commit/7fedbee0f186ea3cc1d67987912697d6ce0f30a2). Those successes qualify that original pair, not the new `c3ad0db` / `a7a68d6` pair.

## Current local qualification

These Hepta observations belong specifically to a7a68d6 above. They are not new qualification of c6d8ea6. Original assertions and declared limits remain in force; overlapping suites are not added as unique tests.

| Gate | Result | Scope |
| --- | --- | --- |
| Fresh source-only cold | **11/11 outer, 5,049/5,049 nested PASS**, 74.640 seconds within **180 + 3 seconds** | Original and modified-source fixed points; 998-member cold source closure; full 3,195-file tree stable; matching current B3 |
| Original official push and PR source | **576 tests PASS in each job**, 540.845 / 863.287 seconds respectively | Original jobs `150464693955` / `150464700762`; both native jobs later failed at the separate CLI step |
| Targeted source and Core VM controls | **53/53 PASS** | Current integration, component and source-binding controls |
| Workflow controls | **16/16 PASS** | Original workflow obligations and corrected two-suite journal harness; overlaps the 53-method gate |
| Native A64 encoder | **6/6 PASS**, attempt 02 | Actual selected HIA encoding owner, object controls and installed use |
| Native ARM object container | **6/6 PASS**, attempt 01 | Same-compiler HIA owners; 22 fixture objects, frame boundary, custody/publication and actual sdist → wheel → isolated installed use |
| Explicit selfhost shared execution | **10/10 PASS** | Original opt-in evaluation/adoption/lease/rollback and budget/journal/slot controls |

The first encoder attempt failed in setup and executed **zero tests**: group-writable files in the private checkout were rejected by the existing loader. The failure remains recorded. A distinct attempt passed after removing only group/other write permission, with source bytes, owner, execute bits, Git tree and index unchanged. Loader restrictions and budgets were retained; cold was not repeated.

Matching B3 SHA256: `9f5b9d548974b60156912bc56a9660a62a87b8021f8be3db305ad99d0c0e9c3e`. Cold report SHA256: `188a4f397e2bc9598377461f91c24179536a9a508acbc364f190f389dc4dad15`.

Runtime `c3ad0db` passed its three targeted source/control groups: **11/11, 61/61 and 29/29**. Its original private Rust gate passed **75/75 in each feature mode**, including both actual router controls, in **1783.310 seconds within the original 2640-second total**. The distinct official HIA Rust run `48925914588` / job `150476239021` also passed **75+75**, with exact c3 checkout. The original common run `48925914504` / job `150476238089` passed its **10 checks** with the exact c3/a7 pair and actual stdio MCP/SSH/native consumer. Audited run `48925914533` / job `150476238328` retains **FAIL/HOLD at step 12**: installation discovery succeeded, then the harness accessed `raw_stderr` on a standard `subprocess.CompletedProcess`, before the new execution MCP requests. Its 21 preceding successful checks do not qualify the failed or later scenes. After the successor publication, the three original broad jobs—`150476238426`, `150476242174`, and `150476058925`—ended **CANCELLED**, not PASS. The push job had completed all-features nextest with 2,762 passed / 46 skipped, but its no-default suite did not complete. The PR exact and prospective checkouts remain separately recorded.

The two original Hepta native jobs, `150464694306` and `150464700940`, both ended in failure after 44 successful main steps. At step 45, 24 CLI tests ran with one failure (18.846 / 18.772 seconds). The test supplied an ARM target with the default x86 native backend, but expected the later native-helper refusal instead of the correct explicit backend/target mismatch. The following 26 main steps were skipped. The [terminal evidence](audit/evidence/a7a68d6-hosted-native-terminal.json) preserves raw-log hashes, artifact identities and all step states. PR checkout `0aea1da8c5a6067204d58c41f8fa8b845947bd08` has the same tree as a7 and a distinct commit identity.

The CLI refusal correction is now published as **c6d8ea6**, parent a7, with only `README.md`, `tests/test_hia_cli_native.py`, and the official generated source contract changed. Production modules and the capability catalog are unchanged. Its original module ran **24/24, zero skips** (21 native / 3 source methods), **8.505 seconds**, under the declared 60-second build, 150-second command and 180+3-second whole limits. This was explicitly **DEVELOPMENT_ONLY** with the original a7 B3; it is not a matching-source c6 cold qualification. Both new Core runs remained queued in the retained 05:20 UTC observation. See the [c6 CLI evidence summary](audit/evidence/c6d8ea6-cli-refusal-summary.json).

A distinct qualification then used the actual published **c6d8ea6 / 091c5aa** source, HEAD and index. Original cold job `1a268bc9c73-10ced-c861` passed **11 outer / 5,049 nested checks and all 38 phases**, with a **75.924243340-second CLI wall time within the original 180+3-second limit**. The matching B3 has SHA256 `9f5b9d548974b60156912bc56a9660a62a87b8021f8be3db305ad99d0c0e9c3e`; the new cold report has SHA256 `68ff173cae0aa0c08440fa3ac1261964b9af6381f991f0cbf0cfe2495f608b77`. Original CLI job `1a268c4f8d1-10ced-c930` then passed the same **24 methods, zero skips** using **MATCHING_SOURCE_COLD_BUILD**, including the real installed wheel: **8.867 seconds unittest / 9.563234833 seconds whole**, with command 150 / whole 180 / cleanup 3 seconds unchanged. The 3,195-file source, HEAD/index, method and tool identities remained stable. These are separate current-source receipts; the earlier development result and a7 failures remain recorded. They do not establish whole native delivery, ARM target-device execution, full hosted CI, or a new Runtime pairing.

Runtime `46ee84c` changes only the integration harness and its controls. It reads standard `CompletedProcess.stdout/stderr`, requires retained byte streams, and preserves exit-code/diagnostic/JSON rejection. Source groups passed **11/11, 65/65 and 29/29**; the original 61 controls remain and four result-contract controls were added. Rust, catalog, REA and the **a7** producer pin are unchanged. At the **05:52:59 UTC** observation, the original **46ee/a7 common run `48932744556` / job `150498733835` was SUCCESS** (completed at 05:50:07 UTC). Its complete original log confirms actual checkouts **46ee84c / a7a68d6**, **11/11 cold checks**, **1,242/1,242 language checks** and **10/10 common MCP/SSH/native checks**. The log is 130,544 bytes, SHA256 `02084bef844bdde4274f6f836c13d4d5c371e4ba4bd09ef186a2fd3f7d7d23f4`; original artifact **16601019885** is **68,743,371 bytes**, API digest `16bfb09a0880dc55915c83e8530823361e65c8bef50687055d835b7cb7ef17a7`. Archive readback is being retained separately and is not implied by the log review. At the same observation, audited had completed the Rust build and was running its original cold stage; HIA Rust was running all-features controls, and all three broad jobs were in progress. Those lanes had no terminal qualification yet. The push-only prospective job retained its original event-conditioned skip. The prior queue snapshots remain historical.

The original a7 evidence archive was separately checked for custody integrity: **159,502,642 bytes**, SHA256 `cfaf8035f66eb6fc332a66f36d91317d0c672579a821a38d9df86f2dfcba4294`, with **6,477 outer and 1,336 nested members**. This performed zero new qualification. Deleted temporary execution fixture images were not reconstructed, and the two approximately 629 MB hosted-native ZIPs were not downloaded by that review. The original 17,737-byte public qualification summary and language inventory remain byte-for-byte unchanged.

## Implemented scope

HIA has an independent typed Core, direct machine-code generation, and a real bounded self-hosting compiler. These do not establish whole-language or whole-product self-hosting.

The new [native ARM object-container path](HIA_ARM64_NATIVE_OBJECT_CONTAINER.md) gives HIA components ownership of both instruction bytes and finite ELF64/Mach-O container bytes, using the same compiler. Core admission, SSA/slot traversal, marshalling and publication remain hosted. These components run on Linux x64; their qualification is not a new ARM-hosted compiler or target-device execution campaign. Default/MCP producers and the wider Linux AArch64 route are not expanded by this slice.

The explicit scalar selfhost shared-execution profile now has the local lifecycle results above. This does not retire durable service, foreign-object custody, Python/Rust/SQLite or release owners, or by itself qualify the new Runtime pair. The [native stdio application](HIA_AGENT_STDIO_NATIVE.md) has six commands; command presence and component installation do not constitute complete native Agent delivery.

Supplied-byte verifiers prove specified properties within finite Core/ISA/object/final-image models. Universal safety, full implementation soundness and general Rust/C++ performance superiority remain unestablished.

## Separate capacity candidate

[PR #1274](https://github.com/TrillionniumFoundation/Hepta/pull/1274) has advanced to [b99917c0358956ce653837136d72f3f4c64d4242](https://github.com/TrillionniumFoundation/Hepta/commit/b99917c0358956ce653837136d72f3f4c64d4242). The earlier `c39158c` names-component issue is historical, not the current implementation state. The successor's local module report records **5,163 checks PASS**.

The [original official run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/48901569016/job/150393656636) retains its **180-second timeout FAIL**. The local module result does not close that original qualification deadline, and the `a7a68d6` cold does not qualify this separate capacity candidate. Preserve source identities, original limits and failed attempts when assessing the remaining timing work.

The retained original artifact now yields a [phase timing summary](audit/evidence/b99917c-capacity-timing-summary.json): **32 of 38 phases completed; 6 did not complete** before the original limit. The first family started at **55.2267 seconds**, the last completed process ended at **175.369 seconds**, and the 32 completed process durations sum to **239.0839 seconds**. Their intervals overlap, so that sum is neither total campaign elapsed time nor CPU time. Unfinished does not mean never started. CPU attribution and a specific optimization have not been established.

## Remaining product acceptance

1. Complete the original 46ee/a7 hosted runs and c6d's own full CI, then explicitly freeze and qualify any successor pairing; preserve both failed a7 native runs, the c3 audited HOLD and the three cancelled c3 broad jobs.
2. Retire remaining hosted Core traversal, service, custody, persistence, recovery and release owners through their actual callers and explicit replacement contracts.
3. Complete the separate capacity candidate's original qualification within unchanged limits.
4. Carry efficient explicit lowering into the relevant HIA-owned producers; evaluate Agent/NDU decisions with complete costs and same-budget controls.
5. Extend target-specific lowering, ABI, system, installation and recovery acceptance. Finite objects do not establish support for every LAN device, mobile application or accelerator.
6. Extend formal properties and implementation refinement with explicit caller, OS, loader and hardware assumptions; broaden actual Agent tasks and lifecycle observations.

## Repository ownership and cleanup

The `a7a68d6` snapshot contains **3,195 tracked files**, **183 `.hepta` files**, and **211 Python files under `hepta/`**. These path counts are not migration percentages. Files under examples can be production build inputs; source contracts, package resources and caller fixtures must be checked before removal.

Preserve generated-source provenance, exact contracts, original failed and unknown outcomes, and source-specific observations. Cleanup and documentation updates do not select a worker, change deployment, or turn a previous receipt into authority to execute new bytes.

## Historical evidence

The [previous index, frozen at a7a68d6](https://github.com/TrillionniumFoundation/Hepta/blob/a7a68d6f06dac75012c8d49970a3984231c27a42/docs/CURRENT.md) retains earlier observation dates and source pins. Its historical “pending” statements describe those campaigns, not the status table above.

Use its immutable sections for earlier [backend/device observations](https://github.com/TrillionniumFoundation/Hepta/blob/a7a68d6f06dac75012c8d49970a3984231c27a42/docs/CURRENT.md#retained-890-backend-and-platform-observations), the [fresh-context Agent trial](https://github.com/TrillionniumFoundation/Hepta/blob/a7a68d6f06dac75012c8d49970a3984231c27a42/docs/CURRENT.md#one-real-fresh-context-agent-observation), and [performance/safety analysis](https://github.com/TrillionniumFoundation/Hepta/blob/a7a68d6f06dac75012c8d49970a3984231c27a42/docs/CURRENT.md#performance-and-safety). This index claims no new performance measurement, device execution or whole-product formal qualification.
