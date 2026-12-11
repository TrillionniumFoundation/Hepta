# HIA: current implementation and acceptance

## 最新共同版本观察（2026-12-11 22:11 UTC）

Hepta 1775 原完整资格已通过并合入 3a418e4；审计与证据的53个文档路径随后由 #1266 合入 3e96c3f，不改 compiler/sourceauthority。配套 runtime b927 原完整 run48870000397 的 exact 与 prospective 全部成功，common/audited/helper/hygiene 也全部成功，已由 #449 合入 7f0d5f16，tree74b691 与两条原检查完全相同。每条 Rust 原测试计数为2736 passed/46 skipped与2691 passed/34 skipped。

[完整 runtime 原始 CI 证据](https://github.com/TrillionniumFoundation/hepta-runtime/blob/2d84698b51b5204a5db6e778e50c47d5f832e64c/docs/audit/2026-12-11-hia-b927-1775/full-ci.json)。shared delivery 仍拒绝 evaluate/adopt；新的执行配置与容量模块 successor 正在独立实现，尚未资格化。下方较早阶段保留其原始观察时点，不覆盖这里的最终结果。


As of **2026-12-11, America/New_York**. See the [current full architecture audit](audit/HIA_ARCHITECTURE_AUDIT_20261211_38B4_ZH.md), its [structured evidence and blocker ledger](audit/HIA_ARCHITECTURE_AUDIT_20261211_38B4.json), and the immutable [December 10 index](https://github.com/TrillionniumFoundation/Hepta/blob/89028d51093ad1f2aa4010bda62d7ae2c4285cb6/docs/CURRENT.md) for the earlier source-specific observations.

**HIA has an independent typed Core, direct machine-code generation, and a real bounded self-hosting compiler. The common candidate now has source-matched backend and finite Linux/Mac/Android hardware observations. Whole-language and whole-worker self-hosting, universal safety, general Rust/C++ performance superiority, and a complete release for every device remain unestablished.**

## Source identities and qualification boundaries

| Scope | Exact source | Meaning |
| --- | --- | --- |
| Qualified and merged Hepta source | `1775befa43cdb540e5083e4201cb906ad9ad28e8`, tree `bbbeb7a46971a24c865aeb847f33d11d6dce9456` | Integrated producers plus native CLI target/dispatch correction; matching-source cold, CLI, full exact push and original PR Core/formal/NDU pass; merged by #1269 as 3a418e4cd05aab4fd255be9631b013bb2244eb31 with the same tree |
| Retained backend/device/Agent subject | `89028d51093ad1f2aa4010bda62d7ae2c4285cb6`, tree `305d8545846ddbabdd9d759a038f41f1becb44ff` | Original source for observations below; not relabeled as a whole-tree 1775 rerun |
| Current paired Runtime candidate | `b927111f0c2086d5c7a2ac2ff8b10b9d35732b1f`, tree `74b69169476bc46bcfff00640363e1a89c72c734` | New joint pins to 1775 plus merged inventory documentation; fresh joint/helper gates passed; full Runtime gate pending |
| Retained Runtime observation | `6774115f7563ec69d32bd4ee0d83eb5119c2ddf0`, tree `a6e60b06b28cf223dbcb43a18e06b379bb571200` | Actual successful common/audited MCP/SSH pair with 890, and fixed binary for the fresh-context Agent trial |
| Matched performance experiment | `c9f3ca809e96df6832f797cce9139e970fd787dc` | Tiny scalar ABI comparison, not a new measurement on the common candidate |
| Separately inspected native branch | `3a14d407e174ac7e337b8325e851679f673673b4` | Fresh bounded v95 cold success; historical full installation/source/native failures are not erased |
| Existing configured worker | `2598f4309791d3a023cd5df585ad26810b20c744` | Source and current installation pins checked separately; no production activation by this audit |

Complete common-source inventory: **3,114 tracked files, 181 .hepta files, 201 production Python modules under hepta/**. Counts are not migration percentages. Sources under examples can be actual production build inputs.

**Final merge and complete CI status:** see the [audit integration record](audit/HIA_ARCHITECTURE_AUDIT_20261211_38B4.json). Individual local tests, previous branches and finite hardware observations do not qualify the whole paired release.

## Implemented boundaries

| Area | Actual capability | Remaining boundary |
| --- | --- | --- |
| Language | Typed SSA/CFG, ownership, borrowing, capabilities and effects | Not one physical instruction per operation; full implementation soundness remains open |
| Direct x64 backend | Own x86-64 encoding and ELF object writing, without LLVM or an external assembler | Shared output can use GNU ld; ABI, loader and hardware assumptions remain |
| Selfhost compiler | Real source scanner/parser/checker/emitter; original and modified-source fixed points | Bounded profile and trusted seed; not the entire service or every backend |
| Default selfhost API/Agent producer | Explicit operator-pinned primitive-v8 canonical x64 object, no Python-emitter fallback | Hosted admission, CLI, protocol, custody and persistence remain |
| Explicit selfhost scalar shared | One pure u8 parameter/result, one block, at most 64 operations; actual HIA compiler, GNU linker and independent final-byte checking | Separate administrator selection; evaluate/adopt unavailable; no leaf plan or whole-worker claim |
| Low-overhead leaf | Explicit hosted pure-u8 leaf and immediate forms with independent supplied-byte proof | Not yet owned by the HIA selfhost compiler or the default MCP producer |
| Agent discovery | Eleven versioned tools and bounded resources; one real fresh-context task completed through independent downstream execution | One bounded observation, without model-prior-knowledge attestation or general learning proof |
| Formal checking | Scoped Core-to-final-byte properties and actual loaded-image binding | Whole checker/ISA/language/concurrency/FFI soundness and hardware assumptions remain |
| NDU | Caller-side explicit finite-plan advice with retained costs and strong ordinary controls | Not an implicit compiler optimizer; learned macro dynamics and net real-task benefit are not established |
| Linux AArch64 | Explicit hosted primitive Core v1-v8 ELF object production | QEMU and encoding evidence only for this wider path; no HIA-owned A64 selfhost or complete ISA proof |
| Mac/Android arm64 | Explicit hosted narrow unsigned scalar object profiles, actual same-source hardware calls | No general calls/loans/FP/SIMD, Bionic/JNI/App lifecycle or platform MCP qualification |

The selfhost source still uses **125/128 functions, 1,470/1,536 blocks and 8,136/8,192 operations**. Only 56 operations remain. Modularization and explicit multi-image boundaries are preferable to silently increasing the resource contract.

## CLI successor 1775

The original 890 full native CLI gate found unsynchronized help/choices and actual backend/target routing. The successor corrects HIA control/format, dispatch and kind/target forwarding while preserving selected-native refusals for hosted ARM producers. It retains every original CLI test and adds actual object/architecture and conflict controls.

Fresh matching-source cold: **11/11 outer, 5,049/5,049 nested, 80.755 seconds within 180+3**. Original CLI gate: **23 tests, zero skips, 8.879 seconds** on CPython 3.14.4. The exact-source push passed the original CLI step under official CPython 3.14.10; complete push/PR workflows remain required. The authority still has 968 members, with eight updated hashes plus normal contract regeneration; backend, selfhost compiler, Core API and Agent service implementation bytes are unchanged. No old hardware observation is relabeled as a new 1775 run.

[Exact-source CLI evidence](audit/evidence/cli-platform-sync-1775befa/PUBLIC_SUMMARY.json) and [environment scope](audit/evidence/cli-platform-sync-1775befa/PUBLIC_ENVIRONMENT.json).

## Current b927 / 1775 joint observation

Both original actual MCP/SSH integration lanes passed: **common 10/10, audited 18/18**, with new source-bound cold runs of 97.782 and 141.409 seconds within the unchanged 180+3 limit. Before/after source snapshots match the exact pair. The object control still executes all 256 u8 inputs; the shared scenario retains final-byte proofs but does not execute its function or enable evaluation/adoption. Original helper tests passed **49 tests in both feature modes**. Complete exact-source Rust CI passed; the prospective-merge workflow remains in progress.

[Original source-bound joint evidence](https://github.com/TrillionniumFoundation/hepta-runtime/blob/e1020f804aae1dabd903df4cc73b01c59b40895d/docs/audit/2026-12-11-hia-b927-1775/qualification.json).

## Retained 890 backend and platform observations

| Observation | Result | Exact scope |
| --- | --- | --- |
| Fresh source-only cold | 11/11 outer and 5,049/5,049 nested, 77.196 seconds | Original 180-second qualification + 3-second cleanup; new B1=B2=B3 and a distinct modified-source fixed point |
| Actual selfhost shared | 9/9 programs, 45 original SMT obligations, 9,216 actual calls | New current B3 and compiler manifest; full RAX and loaded bytes observed |
| Primitive/leaf regressions | 132/132, zero skips | Original targeted backend controls |
| Selfhost shared/object/CLI/wheel regressions | 31/31, zero skips | Current compiler and original public callers |
| Source/CLI/ABI/leaf/MCP configuration controls | 85/85, zero skips | Source integration checks; overlapping suites are not added as unique tests |
| Linux x86-64 hardware | 11 programs / 868 calls | This campaign does not separately attest integer ABI or loaded mapping permissions |
| macOS arm64 hardware | Same 11 programs / 868 calls | Integer registers, stack alignment, object/linked/loaded bytes and RX mapping observed |
| Android arm64 hardware | Same 11 programs / 868 calls | Integer registers, stack alignment and object/linked/loaded bytes observed; mapping permissions unobserved |
| Wider Linux AArch64 | 34 independent Clang encoding groups; 467 positive QEMU cases | Earlier integration with unchanged declared production-source closure; not new whole-tree hardware qualification |

All three hardware campaigns used the same 22 fixture files and the same complete 3,114-file tree. There were **2,604 original native calls**; independent arithmetic/hash review did not re-execute consumers. The physical scalar observations do not qualify the wider Linux AArch64 lowerer.

Evidence: [backend summary](audit/evidence/final-89028d51/PUBLIC_SUMMARY.json), [capacity](audit/evidence/final-89028d51/PUBLIC_SELFHOST_CAPACITY.json), [platform summary](audit/evidence/final-89028d51/PLATFORM_SUMMARY.json). Public summaries declare redaction and preserve original capture identities; they are not new execution or proof receipts.

## One real fresh-context Agent observation

An Agent with a new conversation context received only the mathematical function `((x XOR 90) + 17) modulo 256`, fixed facade entry and a 30-minute / 60-call budget. It learned from actual public tools/resources, submitted one admitted HIA candidate, emitted a shared artifact with the actual HIA compiler and obtained a supplied-byte proof in **53 calls and 743 seconds**.

A separate consumer retrieved exact issued Core/object/final bytes, without rebuilding or relinking. It checked **256 independent Core-oracle cases, five fresh SMT obligations and 1,024 complete-RAX native calls**, with sealed and live executable bytes stable before/after. All 3,114 source files stayed unchanged. The approximately 0.630-second consumer preserved its separate 120-second budget.

The observation remains bound to **677/890**, not a later source. Model usage/cost is unknown, not zero. Preserved pagination and transport-read failures are described in the report. This is one simple task, not proof of general learnability, model prior-knowledge isolation, whole-language soundness, NDU benefit or production activation.

[Full bounded trial and actual reproducibility material](audit/evidence/fresh-agent-890-677/README.md).

## Performance and safety

On the retained tiny u8 ABI workload, the low-overhead leaf measured about 1.52 ns/call, similar to the matched Rust and C++ controls. Paired bootstrap intervals crossed a ratio of 1. Canonical routes took approximately 1.87–2.01 times the matched control time. The experiment did not establish universal superiority or a predefined statistical equivalence claim. CPU affinity was fixed but co-tenancy and frequency were not controlled; model/search/proof/deployment cost is excluded from the runtime-only timing.

[Public reproducibility material](https://github.com/TrillionniumFoundation/Hepta/tree/25c565627d74893583af8048899df6dd1330dd0a/docs/evidence/hia-audit-20261211/leaf-affine) preserves samples, command identities, scoped solver queries and artifact bytes.

The supplied-byte verifier proves stated properties in its declared finite Core/ISA/ELF model. It does not prove the full Python checker, full CPU ISA, foreign pointer liveness, concurrency, side channels or every HIA program. A narrow functional-correctness guarantee may be stronger than ordinary Rust type checking for that property; it is not a whole-language safety ranking. Rust verification tools can also establish additional specified properties; fair comparisons must use the same property, scope, assumptions and final execution object.

## Independent capacity candidate

[PR #1274](https://github.com/TrillionniumFoundation/Hepta/pull/1274) publishes the separate keyword initializer/semantic/packer design at `c39158c1c50959d364aba2b7dc41b9ac8b8f6035`, tree `78304618db4c5a196317a383796377d0becc4914`. The semantic component uses 125 functions / 1,457 blocks / 7,749 instructions: 387 fewer instructions and 13 fewer blocks, with unchanged per-image limits. The 128-function ceiling remains. Default classic cold, Core-JSON manifest and Agent/MCP producer are unchanged.

Independent source review found and corrected two ABI issues before the freeze: larger valid workspace rejection and changed first-error ordering for multiple invalid lengths. Frozen-source classic cold passed 11/11 outer and 5,049/5,049 inner checks in 78.14 seconds with all 3,127 tracked files unchanged. **The first full module qualification failed:** ten of 5,125 inner checks concern names-family alpha/module source image identities. The failure and complete cleanup are preserved. The old helper hard-codes the monolithic selfhost source, including its previously passing ELF reconstruction. A separate original CI attempt reached its unchanged 180-second deadline with complete cleanup. The candidate is not yet qualified or merged; component-aware reconstruction must retain every original relevant positive and negative control. Its successor is also restoring the original bounded archive lane and shared two-worker family schedule, including actual ELF/CLI delivery.

The [full audit](audit/HIA_ARCHITECTURE_AUDIT_20261211_38B4_ZH.md) records source identities, actual capacity, table/ownership assumptions and the original failure hashes.

## Shared execution lifecycle implementation

An independent candidate is now being implemented from qualified Hepta main. Its proposed operator selector is `selfhost-scalar-shared-execution-v1`; the existing build/proof-only delivery and default refusal remain unchanged. Evaluation, adoption and future lease invocation must share one captured Core/object/final/proof subject, fresh child-owned verification, sealed/live RX byte binding and complete-RAX observations. The original deadlines, durable request owner, budget, slot CAS and journal remain authoritative. The paired Runtime provider must accept exactly the same explicit profile. This work is not yet qualified. See the [source-based design and acceptance plan](audit/evidence/selfhost-scalar-execution-plan-1775/PROPOSAL.md).

## Remaining product acceptance

1. Complete one exact common release's original full CI and real Runtime/SSH callers; preserve every failed or unknown original observation. Do not combine different source pins into one success.
2. Migrate remaining Python/Rust/SQLite, foreign-object custody, durable journal, recovery, loading and release owners only after their original callers pass on one replacement.
3. Extend selfhost shared delivery to the supported evaluation/adoption/lease/rollback lifecycle, independently binding actual final and loaded bytes. Current scalar build/proof support does not close that lifecycle.
4. Relieve the real selfhost capacity boundary through explicit modular source/ABI/build contracts; preserve failure ordering, random rescans and original resource limits.
5. Move low-overhead lowering into a HIA-owned producer and then expose an explicit Agent plan; hosted leaf speed does not qualify selfhost canonical speed.
6. Extend target-specific lowering, ABI, object, system, installation and recovery checks. Windows, whole Android applications, GPU and NPU remain separate engineering tasks.
7. Extend the completed single fresh-context task to repair, multiple tasks/targets and real lifecycle use; assess NDU separately with complete costs and strong same-budget controls.
8. Expand exact formal properties and implementation refinement while retaining explicit OS/hardware/caller assumptions.

## Repository ownership and historical evidence

Historical source contracts, failure reports, unknown outcomes, deadlines and caller identities remain immutable. The old native-branch failures documented in the December 10 index remain attached to those commits; a newer common-source cold pass does not retroactively fix them.

This index and the audit evidence do not activate production, retire existing durable owners or authorize execution from a serialized receipt. Documentation-only updates outside source authority do not change the source identity of the qualified compiler.
