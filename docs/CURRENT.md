# HIA: current implementation and acceptance

HIA has an independent typed abstract-assembly language, direct machine-code paths and a bounded selfhosting compiler. The whole backend/Core/product migration, unconditional safety and universal Rust/C++ performance superiority are not established.

Full findings: [Chinese architecture audit](audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md) and [structured audit and blockers](audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.json). This index records exact source revisions; a documentation update creates no new source qualification or production activation.

Observation snapshot: **2026-12-12 10:41:02 UTC**. CI observations were last refreshed at 10:28:34 UTC. Individual historical observations keep their original timestamps and identities.

## Current implementation work

| Slice | Exact source | Evidence and current limit |
| --- | --- | --- |
| Ordinary MCP with two native HIA ARM64 byte owners | [5e52a3f](https://github.com/TrillionniumFoundation/Hepta/commit/5e52a3f1f43f2de78d9ae132e8f6698a5c136e64), tree `3a85f6bcc36abb387b6e2a6a0a4de52fb92d251d`; [PR #1290](https://github.com/TrillionniumFoundation/Hepta/pull/1290) | Published exact qualified source tree: Source **39/39**, fresh cold **11 outer / 5049 nested / 38 phases**, Native **11/11**, zero skips. New official CI is queued. |
| Runtime for those ordinary MCP owners | Parent [46ee84c](https://github.com/TrillionniumFoundation/hepta-runtime/commit/46ee84c1810709fa28b0791a64f13d8303ffe542); final private tree `0b653d9600f9c9cd2c91a25a01f0f5e6009f74cb` | Twelve-file implementation and final metadata checked; both workflows now pin 5e52. Source, Rust and real stdio/SSH qualification are pending. Old Runtime acceptance cannot qualify this pair. |
| Remaining hosted Core admission | Existing HIA admission component; next versioned composition starts from 5e52 | Actual native admission must be observed and bound to canonical Core and all owners. Current two-byte-owner selection alone does not migrate this responsibility. |
| Observer overhead and module deadline | [c220037](https://github.com/TrillionniumFoundation/Hepta/commit/c22003762a181108dee9278aad86741fc70e0f9c); [PR #1288](https://github.com/TrillionniumFoundation/Hepta/pull/1288) | Separate original private classic/module passes and original PR native success; original push module timeout remains a failure. A narrow immutable-digest reuse successor is being prepared, with no speedup or deadline-closure claim. |

Hepta main was last read at **10:41:02 UTC** as [4eb5d124](https://github.com/TrillionniumFoundation/Hepta/commit/4eb5d1242f49745f5bceb2134e2db5f189952478); Runtime main was [7f0d5f16](https://github.com/TrillionniumFoundation/hepta-runtime/commit/7f0d5f16ed0a44fd111e906aad73dbc7cf90ec0d). Published candidates are distinct from these main refs.

## What 5e52 changes and proves

The ordinary worker can now select the finite HIA ARM64 lowerer and HIA object container through five operator-only fields. The exact source/schema/factory pair, manifest/source/image pins, common compiler, process/thread scope and original rejection rules remain enforced. Eleven caller tool schemas remain unchanged. No selected-owner failure falls back to a hosted producer.

The [qualification projection](audit/evidence/5e52a3f-native-arm64-ordinary-mcp-qualification.json) records the 3,201-file / 83,486,446-byte tree and all original gates. The private authoring HEAD was unborn; the official cold used a source-only export. Later publication does not change that execution identity.

| Gate | Result | Original limit |
| --- | --- | --- |
| Source/domain/VM | 39/39, zero skips | 120 seconds + 3 seconds cleanup |
| Matching-source cold | 11/5049 checks, 38 completed phases; official wall 71.083835537 seconds | 180 + 3 seconds |
| Matching native | 11/11, zero skips; unittest 16.653 seconds; owned lifecycle 17.4640132268 seconds | 180 + 3 seconds; test command 150 seconds |

Both targets used actual one-request workers: 17 fresh worker commands per target covering installation, Core admission, emission, actual object/receipt retrieval and equal same-key replay. Separate in-process counters observed two lower_packet and two wrap calls total, with no byte-entry calls for Core-only or replay. Those counters are not presented as across-process entry instrumentation.

The actual sdist-to-wheel isolated consumer produced two ordinary MCP objects. Two independent supplied-object proofs retained ten query execution records with five distinct query contents. The original bounded stack, integer callee state, restored return and Core-result assumptions remain explicit. There is **no new ARM target execution, whole-ABI/ISA/language proof, checker-soundness theorem or final/loaded-image proof**.

Core-only owner selection may map pinned RX images; it neither invokes byte generation nor grants a machine proof. Core decoding/admission, marshalling, storage and other hosted responsibilities remain separate owners.

## Original CI and failures retained

- [0aaaec2 / PR #1287](https://github.com/TrillionniumFoundation/Hepta/pull/1287): both original push/PR source jobs passed 584 tests each; both original native jobs are now SUCCESS. The push native job completed at 10:09:04 UTC. The independent retained-object evidence covers 22 objects, 110 query executions and 28 distinct query contents, with no ARM execution or re-emission.
- [3650c85 / PR #1289](https://github.com/TrillionniumFoundation/Hepta/pull/1289): the three-method discovery source slice passed. Its original PR source/native CI then failed because the generated language inventory was stale. Original logs independently identify a prospective checkout with the same 057201 tree. The generated inventory SHA is exactly the 948370b0… file already committed in 5e52. The old failures remain; the new commit still awaits its own CI.
- The first ordinary-worker candidate, tree 74a096, passed Source31 and fresh cold but **failed Native10 overall: nine passed, one failed** before the failing worker reached emission. The new tree's passes do not overwrite this result. Its separate metadata preparation failure is also retained.
- [c220037 / PR #1288](https://github.com/TrillionniumFoundation/Hepta/pull/1288): original PR native SUCCESS coexists with original push module timeout FAIL. Read-only analysis of the latter found 32/38 completed PASS phases, six unfinished, complete cleanup and no phase exceptions. Overlapping process-wall intervals are not CPU time or a proven bottleneck.
- [c6d8ea6 / PR #1285](https://github.com/TrillionniumFoundation/Hepta/pull/1285): distinct matching cold and 24 CLI controls passed, followed by original source/native and tracked formal/NDU success. Earlier a7 native failures at the CLI step remain.
- Runtime [46ee84c / PR #454](https://github.com/TrillionniumFoundation/hepta-runtime/pull/454) with **a7**: all three original HIA lanes and three broad jobs succeeded. HIA counts were common 10, audited 37, and Rust 75+75. Earlier c3 audited FAIL/HOLD and three cancelled broad jobs remain. These successes concern that exact old pair.

The [architecture report, section 11](audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md#11-本轮资格原始失败与外部状态) and [retained follow-up](audit/evidence/original-ci-and-worker-admission-followup.json) contain the original identities and readback limits. Earlier snapshots in that evidence describe their own times.

## Remaining acceptance

1. Complete the Runtime/5e52 pair on final published pins: original source assertions, Rust configurations, real stdio/SSH, supplied-object proofs, installed bytes and replay.
2. Move remaining Core and service responsibilities through actual callers. Preserve v1 selection semantics while giving any new composition an explicit version and real native-admission receipts.
3. Meet original module deadlines and develop general module ABI/linking; increasing fixed capacity constants alone is insufficient.
4. Establish canonical HIA authoring, clean installation, upgrade, persistence and recovery before retiring old owners or reference oracles.
5. Qualify each real OS/CPU/ABI and system interface. Finite Linux x64, Mac ARM64 and Android ARM64 kernels do not establish all mobile apps, Windows, GPU/NPU or every device.
6. Extend independently checked proofs and implementation correspondence with explicit TCB. Measure Agent/NDU net benefit and representative workloads with equal budgets and complete costs.

The whole-Runtime migration ledger remains **229 OPEN / 0 qualified / NOT_REVERIFIED**. This is a broader product goal, not 229 Rust compilation errors or proof that an external Rust MCP bridge invalidates HIA's language independence.

## Evidence and ownership

The [22 retained ARM objects](audit/evidence/0aaaec2-retained-arm64-proof/README.md) have a [summary](audit/evidence/0aaaec2-retained-arm64-proof/summary.json), [manifest](audit/evidence/0aaaec2-retained-arm64-proof/manifest.json) and [39,217-byte public archive](audit/evidence/0aaaec2-retained-arm64-proof/Hepta_HIA_0aaa_Retained_ARM64_Object_Proof_Public_20261212.tar.gz). Model proofs do not establish continuous raw custody back to the original production run.

The 5e52 full Git tree has 3,201 files, including 184 .hepta files and 213 Python files under hepta/. These counts and the historical [a7 inventory](audit/evidence/a7a68d6-language-inventory.json) describe file distribution, not migration percentages. HIA files under examples can be production inputs. Old helpers, authoring tools, proof oracles and source contracts should be retired only after their actual responsibilities and recovery paths are replaced.

The immutable [earlier index](https://github.com/TrillionniumFoundation/Hepta/blob/696f5667cf3f803f2bff4746edceeac68fac2030/docs/CURRENT.md) retains the longer campaign history. This update claims no new performance measurement, device execution, main merge or production activation.
