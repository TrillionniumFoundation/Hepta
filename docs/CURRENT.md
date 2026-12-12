# HIA: current implementation and acceptance

This index records evidence for exact source revisions. Updating it creates no new source qualification, activates no production worker, and retires no existing owner.

Full findings: [Chinese architecture audit](audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md), [structured audit and blockers](audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.json), [exact a7 local qualification](audit/evidence/a7a68d6-qualification-summary.json).

Observation snapshot: 2026-12-12 04:24 UTC (2026-12-11 America/New_York). Each result retains its original source and process identity.

## Current source identities

| Scope | Recorded revision | Status |
| --- | --- | --- |
| Hepta main baseline | [4eb5d124](https://github.com/TrillionniumFoundation/Hepta/commit/4eb5d1242f49745f5bceb2134e2db5f189952478) | Main baseline; separate from the candidate |
| Runtime main baseline | [7f0d5f16](https://github.com/TrillionniumFoundation/hepta-runtime/commit/7f0d5f16ed0a44fd111e906aad73dbc7cf90ec0d) | Main baseline; separate from the candidate |
| Hepta candidate | [a7a68d6f06dac75012c8d49970a3984231c27a42](https://github.com/TrillionniumFoundation/Hepta/commit/a7a68d6f06dac75012c8d49970a3984231c27a42), tree `2d904fd4dfbccc3442c0aeeeb150f291dd03f042` | [PR #1285](https://github.com/TrillionniumFoundation/Hepta/pull/1285); local gates and both original official source jobs passed; full native CI remains pending |
| Runtime candidate | [c3ad0db7857a8f257a8f8f4ba42f0a8ba409d876](https://github.com/TrillionniumFoundation/hepta-runtime/commit/c3ad0db7857a8f257a8f8f4ba42f0a8ba409d876) | [PR #454](https://github.com/TrillionniumFoundation/hepta-runtime/pull/454); source controls, private Rust 75+75 and official common MCP/SSH passed; original audited lane failed with HOLD and remains unresolved |

The earlier Runtime `84b83a352c0ec92070a2f5594007909313318a18` candidate in [PR #453](https://github.com/TrillionniumFoundation/hepta-runtime/pull/453) completed its full original CI with producer pin [7fedbee0f186ea3cc1d67987912697d6ce0f30a2](https://github.com/TrillionniumFoundation/Hepta/commit/7fedbee0f186ea3cc1d67987912697d6ce0f30a2). Those successes qualify that original pair, not the new `c3ad0db` / `a7a68d6` pair.

## Current local qualification

These observations belong to the exact Hepta candidate above. Original assertions and declared limits remain in force; overlapping suites are not added as unique tests.

| Gate | Result | Scope |
| --- | --- | --- |
| Fresh source-only cold | **11/11 outer, 5,049/5,049 nested PASS**, 74.640 seconds within **180 + 3 seconds** | Original and modified-source fixed points; 998-member cold source closure; full 3,195-file tree stable; matching current B3 |
| Original official push and PR source | **576 tests PASS in each job**, 540.845 / 863.287 seconds respectively | Original jobs `150464693955` / `150464700762`; full native CI remains pending |
| Targeted source and Core VM controls | **53/53 PASS** | Current integration, component and source-binding controls |
| Workflow controls | **16/16 PASS** | Original workflow obligations and corrected two-suite journal harness; overlaps the 53-method gate |
| Native A64 encoder | **6/6 PASS**, attempt 02 | Actual selected HIA encoding owner, object controls and installed use |
| Native ARM object container | **6/6 PASS**, attempt 01 | Same-compiler HIA owners; 22 fixture objects, frame boundary, custody/publication and actual sdist → wheel → isolated installed use |
| Explicit selfhost shared execution | **10/10 PASS** | Original opt-in evaluation/adoption/lease/rollback and budget/journal/slot controls |

The first encoder attempt failed in setup and executed **zero tests**: group-writable files in the private checkout were rejected by the existing loader. The failure remains recorded. A distinct attempt passed after removing only group/other write permission, with source bytes, owner, execute bits, Git tree and index unchanged. Loader restrictions and budgets were retained; cold was not repeated.

Matching B3 SHA256: `9f5b9d548974b60156912bc56a9660a62a87b8021f8be3db305ad99d0c0e9c3e`. Cold report SHA256: `188a4f397e2bc9598377461f91c24179536a9a508acbc364f190f389dc4dad15`.

Runtime `c3ad0db` passed its three new targeted source/control groups: **11/11, 61/61 and 29/29**. These source/control groups are not Rust test results. A separate original private Rust gate passed **75/75 in each feature mode**, zero failures/ignored, including both actual router controls, in **1783.310 seconds within the original 2640-second total**. Full 5,362-file source and tool identities were stable. The original common lane, run `48925914504` / job `150476238089`, succeeded with the exact c3/a7 pair and actual stdio MCP/SSH/native consumer. The separate audited run `48925914533` / job `150476238328` **failed with HOLD at step 12**. The original report identifies an AttributeError: the new harness accesses raw_stderr on a subprocess.CompletedProcess after installation discovery, before new execution MCP requests. A minimal successor fix is in progress; the new execution scene and later ARM scenes are not signed off. Common and private Rust success do not replace that failed lane. Original official helper and broad CI remain separate.

## Implemented scope

HIA has an independent typed Core, direct machine-code generation, and a real bounded self-hosting compiler. These do not establish whole-language or whole-product self-hosting.

The new [native ARM object-container path](HIA_ARM64_NATIVE_OBJECT_CONTAINER.md) gives HIA components ownership of both instruction bytes and finite ELF64/Mach-O container bytes, using the same compiler. Core admission, SSA/slot traversal, marshalling and publication remain hosted. These components run on Linux x64; their qualification is not a new ARM-hosted compiler or target-device execution campaign. Default/MCP producers and the wider Linux AArch64 route are not expanded by this slice.

The explicit scalar selfhost shared-execution profile now has the local lifecycle results above. This does not retire durable service, foreign-object custody, Python/Rust/SQLite or release owners, or by itself qualify the new Runtime pair. The [native stdio application](HIA_AGENT_STDIO_NATIVE.md) has six commands; command presence and component installation do not constitute complete native Agent delivery.

Supplied-byte verifiers prove specified properties within finite Core/ISA/object/final-image models. Universal safety, full implementation soundness and general Rust/C++ performance superiority remain unestablished.

## Separate capacity candidate

[PR #1274](https://github.com/TrillionniumFoundation/Hepta/pull/1274) has advanced to [b99917c0358956ce653837136d72f3f4c64d4242](https://github.com/TrillionniumFoundation/Hepta/commit/b99917c0358956ce653837136d72f3f4c64d4242). The earlier `c39158c` names-component issue is historical, not the current implementation state. The successor's local module report records **5,163 checks PASS**.

The [original official run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/48901569016/job/150393656636) retains its **180-second timeout FAIL**. The local module result does not close that original qualification deadline, and the `a7a68d6` cold does not qualify this separate capacity candidate. Preserve source identities, original limits and failed attempts when assessing the remaining timing work.

## Remaining product acceptance

1. Diagnose and fix the original audited HOLD from its retained artifact, then qualify the exact successor pair through the original full CI and real Runtime/SSH callers; preserve the failed c3/a7 run.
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
