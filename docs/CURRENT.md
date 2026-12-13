# HIA: current implementation and acceptance

As of **2026-12-13, America/New_York**. This index supersedes the older current-state prose. The [full architecture audit](audit/HIA_ARCHITECTURE_AUDIT_20261213_38B4_ZH.md) and [structured evidence and blocker ledger](audit/HIA_ARCHITECTURE_AUDIT_20261213_38B4.json) distinguish source, original execution evidence, and remaining product goals. Earlier observations remain available in the immutable [previous index](https://github.com/TrillionniumFoundation/Hepta/blob/4eb5d1242f49745f5bceb2134e2db5f189952478/docs/CURRENT.md).

**HIA has an independent typed low-level language, direct machine-code backends, and real bounded self-hosting. Whole-language and whole-product HIA closure, absolute safety, universal Rust/C++ performance superiority, and a complete release for every device are not established.**

## Exact versions

| Scope | Source | Status |
| --- | --- | --- |
| Merged Hepta baseline | `4eb5d1242f49745f5bceb2134e2db5f189952478` | B04 scalar shared execution is merged |
| Merged Runtime baseline | `13867ae583a924c8b969216fb89fe423967b6cda` | #452 original six workflows passed; actual merge tree matches qualified tree |
| Common Hepta candidate | `ac8d09cc80808d2e6bbbe22e47b9f6d0f0426db6`, tree `c13edbbf427c654d3bb57204d96d7ae7f738225a` | [#1299](https://github.com/TrillionniumFoundation/Hepta/pull/1299); fresh local qualification passed; official source, Formal and NDU passed; native still running |
| Current Runtime leaf candidate | `07924d0829d47ad5c2bc30ec4fda80b7415c4c81`, tree `ec4119c4fe1e2890d67b642d302bcba87c85f170` | [#461](https://github.com/TrillionniumFoundation/hepta-runtime/pull/461); two harness files corrected, 51 controls passed; own official gates pending. Parent 4fa retains targeted 59 + 59 and separate local v3 PASS |
| Native ARM candidate and proof repair | `e857745f58af1d253158047b5130b1995ccaef57` → `837f428583b8c2c781385220b2e18531b9cfc2ed` | [#1298](https://github.com/TrillionniumFoundation/Hepta/pull/1298) advanced normally to 837; e857 original seven jobs remain historical; 837 fresh Linux33, Mac6 + two actual CLI + adapter12, and its own classic cold passed; new official gates pending |
| Larger native rewrite snapshot | `ce6da18ea09206692bcc4c7b38050ef2cbe975e5` | Native default distribution, Worker/MCP, NDU and ARM-host components exist; whole matching-source release qualification remains separate |

The common source has **3,207 tracked files**, including 185 `.hepta` files and 212 Python modules under `hepta/`. The complete per-path mode/blob/SHA256 inventory is public. File counts are not self-hosting percentages, and a complete path inventory is not a claim of manual semantic review of every historical line.

## Common-source execution evidence

Every completed local group bound the same ac8 source, checked all 3,207 tracked files before/after, and retained original limits and failures.

| Original local qualification | Result |
| --- | --- |
| Fresh classic cold | 11 outer and 5,049 nested checks passed, 77.4 seconds within 180 + 3 |
| Source controls | 24 passed, zero skipped |
| Native scalar producer/frame | 16 passed, zero skipped |
| Agent native leaf lifecycle | 11 passed, zero skipped |
| Existing shared/program/installed regression | 46 passed, zero skipped |
| Linux ARM supplied-object validation | 21 passed, zero skipped after correcting external driver directory preparation |
| Mac ARM supplied-object proof | Six focused controls plus two real CLI calls; proof-only |
| Keyword module bundle | Five outer and 5,163 nested checks passed, 81.3 seconds within 180 + 3 |
| Keyword delivery controls | Four passed, zero skipped |
| Complete source workflow command set | All 14 original commands returned zero; final 555-test suite passed |

Groups overlap and are not summed into unique coverage. Local Python was 3.14.4; the official workflow requests 3.14.10. Local command success does not claim official CI success. The first ARM driver failure, prior EDQUOT failures, and original keyword push timeout remain recorded.

Public [Linux full evidence](https://github.com/TrillionniumFoundation/Hepta/tree/ee2466f8e22d1301b80c9b162a94a1dcab600daf/docs/audit/evidence/common-ac8d09cc-linux) includes complete parsed cold/module report fields, selected full logs, full source inventory, and explicit redaction/original-hash declarations. Public [same-source Mac evidence](https://github.com/TrillionniumFoundation/Hepta/tree/a61030752bc677fa653bd4691d5c433ade15f4ca/docs/audit/evidence/common-ac8d09cc-mac-arm64-proof) retains supplied objects, SMT files and ownership receipts. Neither archive claims all separate generated binaries and per-case phase archives are public.

## What the implementation establishes

| Area | Actual capability | Boundary |
| --- | --- | --- |
| Language | Independent typed SSA/CFG, ownership, borrowing, capabilities and effects | An abstract assembly language; no whole implementation soundness proof |
| Direct code generation | Own x86-64 encoding and ELF objects; new HIA-authored explicit scalar leaf producer | The narrow leaf profile does not implement arbitrary register allocation or every Core operation |
| Self-hosting | HIA scanner/parser/checker/emitter, original and modified-source fixed points | In ac8, hosted orchestration, installation and persistent coordination remain; ce6 has broader native owners requiring separate whole-release acceptance |
| Shared lifecycle | Explicit bounded evaluation, adoption, retained leases and rollback merged under B04 | New leaf/ARM sources need their own matched Runtime qualification |
| Agent discovery | Eleven tools and bounded resources; one actual fresh-context task completed | One task does not establish universal learnability or NDU net benefit |
| Formal checking | Explicit finite Core/final-byte properties and some loaded-image bindings | Proof assumptions, checker, OS/hardware, unsupported features and whole-program properties remain |
| Capacity | Keyword initializer/semantic/packer preserves original limits and saves 399 semantic operations | A bounded three-component bundle, not an arbitrary module linker |
| ARM candidates | e857 has HIA object producers; ce6 separately has actual ARM-host self-bootstrap components | The e857 object producers run on x86; broader Darwin/Android historical components do not grant a current whole-platform release |

The common ac8 classic source uses 125/128 functions, 1,470/1,536 blocks and 8,136/8,192 operations. The separately qualified keyword semantic component uses 125 functions, 1,461 blocks and 7,737 operations, leaving 455 operations. Its machine image increased by 2,457 bytes; capacity savings are not a performance result.

The self-host compiler accepts more than the narrow pure-u8 leaf API, including integers, branches, loops, direct calls, limited tail recursion and resource operations. Its compiler correctness and whole-HIA support flags remain false. Fixed-point equality does not prove correctness on every input.

## Runtime and original joint observations

B04's actual merged source has successful original common/audited/helper/hygiene/full/dynamic workflows. The two full jobs each retained 2,740 passed / 46 skipped with all features and 2,695 passed / 34 skipped without defaults. See [original terminal evidence](https://github.com/TrillionniumFoundation/hepta-runtime/blob/2faa24dd60fd99df9b274ee7214af51f02bb5122/docs/audit/2026-12-13-hia-b04-original-ci-terminal-26cc-748/qualification.json).

New 4fa targeted Rust tests passed **59/59 in each mode, zero ignored**. They use a `hia_` filter and are not the full repository suite. All 5,364 tracked files stayed unchanged; the new development binary is bound by SHA256. See [exact-source controls](https://github.com/TrillionniumFoundation/hepta-runtime/blob/179725fe5ce1a877a0af99d9932e5b992947703b/docs/audit/2026-12-13-hia-b11-runtime-controls-4fa/qualification.json).

The first actual local joint stopped before MCP on strict import-inventory bytecode refusal. Original v2 completed generation/evaluation but adoption hit the unchanged 120000 ms deadline after client evidence export. Both remain HOLD. A new v3 driver moved independent immutable export after the business lifecycle: adoption dispatched at 21.489 s, rollback at 25.204 s, under the same 120 s budget. The actual 4fa Runtime/ac8 worker performed two 256-input runs and three lease calls: 515 results, 2060 full-RAX probes and five fresh execution processes. All later observer checks completed before PASS. Held/future lease generations, durable replay, rollback and released-lease refusal were retained.

Successor 079 changes only the repository harness and its test file, retaining all earlier controls and adding four read-only context-clock tests. The independent v3 driver did not call 079 harness `main()`. Its local result is not qualification of the new source's complete official MCP/SSH gate. Those original successor gates are queued. Repository concurrency cancelled the old 4fa full/hygiene/dynamic runs after the PR source update; cancellation is not PASS. No manual cancellation or rerun was requested. See [all three original reports and exact successor relationship](https://github.com/TrillionniumFoundation/hepta-runtime/tree/95b77601d287fdbe7cbf7caffef73b64863430cf/docs/audit/2026-12-13-hia-b11-local-lifecycle-4fa). Complete v2/v3 JSON is losslessly recoverable.

## Larger native implementation and ARM-host scope

At ce6, ordinary PEP 517 builds select the native distribution unless the reference wheel is explicitly requested. Native CLI, Worker, MCP and process owners have actual source and construction paths. A Python/pip build frontend does not imply a Python runtime continuation. Default native distribution admission remains Linux x86-64. Its complete tree lists 10971 files, including 1776 `.hepta` and 4848 Python files; this is a complete Git path/blob inventory, not a local SHA256 reread of all 691.5 MB.

Finite module and import resolution, typed workspace v3-v6, complete nominal input owners, separate scalar multi-image composition, and native static/shared ELF linkers are implemented. The v6 development path still uses hosted byte orchestration; its existence is not a qualified single-executable pipeline. The v96 compiler includes bounded non-tail and mutual recursion with up to six internal results. Experimental kernel/atomic/thread components, finite binary64 conversion, and three SIMD loop families also exist outside the ordinary profile's general guarantees. The [full audit's eight-area matrix](audit/HIA_ARCHITECTURE_AUDIT_20261213_38B4_ZH.md) distinguishes these actual capabilities from missing generality and current whole-release qualification. A proof-graph linker is not the ELF object linker; opcode-name coverage is not all type combinations or execution proof.

The branch also has a HIA NDU evaluator and rank entry, native full-cost arithmetic, ledger control and evaluation control. A pinned evaluator has historical component/rebuild qualification. Current rank construction records do not transfer historical semantic, whole-cold, installation or Worker qualification. The macro policy remains the same finite supplied-cost policy as ac8. Native implementation does not establish learned macro dynamics or real-task net benefit.

Optimization is not exclusively performed by an Agent in current code. The A64 compact HIA compiler still makes explicit, inspectable constant-sequence and addressing selections. An Agent can choose workload-dependent transformations while the backend retains deterministic encoding policy; making every local selection explicit to the Agent requires broader machine-plan and validation interfaces.

A later read-only delta review reached `eb32aa90ef7df194503c1eac79a9ec8800d0d124` (two commits, 11 changed files). It fixes native Candidate JSON role classification and adds an explicit two-HIA-encoder source profile. Its actual authority/cold lists contain 1885/1884 entries while the retained release contract still contains 1883 source hashes and an older Candidate hash. The real contract gate therefore remains `HOLD_FOR_SAME_SOURCE_NATIVE_CONTRACT`; correct source-test refusal is not release acceptance. Normal native contract production, matching cold and installed Candidate business qualification remain required. This review did not run the successor's new tests or transfer ce6 counts and historical qualification to it.

Darwin compact fixed-point, Mach-O, native packer and six-stage construction/receipt owners exist. Historical Android records include actual compiler/packer self-bootstrap and compact finite-Core execution. Historical Darwin receipt admission includes 6198 buffer calls and seven native CLI cases. Explicit seeds and narrow component scope remain; these do not grant ce6 complete matching-source Darwin cold/install acceptance. See the [ce6 source contract](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/docs/HIA_SELFHOST_CORE_SUPPORT.json), [native MCP owner](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/docs/HIA_NATIVE_MCP_OWNER.md) and [ARM compact scope](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/docs/HIA_AARCH64_COMPACT_PROFILE.md).

## Cross-host proof repair

837f corrects environment inheritance and pins the actual selected non-Linux capture helper in the public CLI/Agent owner identity. Exact dictionary comparisons and refusal of unknown, missing or modified helpers remain. Fresh Linux CLI21 + adapter12, Mac focused6 + two actual target CLI calls, and Mac adapter12 all passed with zero skips and unchanged 3231-file source identity. Original 15000 ms + 3 s cleanup limits were preserved. These checks do not execute supplied ARM bytes or qualify Windows, linked/live ARM images or complete ARM delivery. See the [fresh proof/adapter evidence](https://github.com/TrillionniumFoundation/Hepta/tree/585b1a1fdc84ffeeec31ded1f7eb2734e1350ccd/docs/audit/evidence/arm64-cli-adapter-837f4285).

A subsequent single matching-source Linux classic cold also passed 11/11 outer and 5049/5049 nested checks in 80.595 s under the original 180 + 3 budget; its own source map remained unchanged. The [new cold result and all named checks](https://github.com/TrillionniumFoundation/Hepta/tree/a4f4ed05948411fdc0b62e6fbbafcc25dbe41cb5/docs/audit/evidence/arm64-cli-adapter-837f4285/cold-v1) are separate from the earlier immutable proof/adapter snapshot. The full 33.6 MB nested original is retained and hashed, not wholly published. This does not claim the complete ARM target chain or official CI passed. ac8 and 837 remain separate candidates until an exact combined tree and its consumers are qualified.

## Performance, safety and device limits

Historical source c9f3 measured about 1.52 ns/call for narrow hosted leaves, close to matched Rust/C++ controls, with ratio confidence intervals crossing 1. Canonical routes were approximately 1.87–2.01 times slower in that tiny test. HIA also required full-RAX normalization beyond the C/Rust narrow-u8 return ABI. This is neither general superiority nor fresh performance evidence for the new native MCP producer. Search/model/proof/deployment costs were excluded.

Historical source 890 executed the same 11 finite scalar programs on Linux x86-64, macOS ARM64 and Android ARM64: 868 calls per platform. Mac proof CLI evidence is distinct from actual execution. Android mapping permissions and ordinary app/JNI/MCP delivery were not fully qualified. The earlier wider Linux AArch64 evidence used QEMU; the larger branch's later Android physical self-bootstrap and Core records are separately scoped above. Windows, iOS, GPU and NPU need separate backend/delivery acceptance.

A verifier can establish stated properties under stated assumptions. It does not provide unconditional absolute safety. Narrow functional correctness can exceed ordinary Rust type checking for a particular property; Rust with additional formal tooling must be compared using the same property and assumptions. Compiler, checker, loader, runtime and hardware trust remain explicit.

## Remaining acceptance

1. Finish the exact common source's original official gates and matching Runtime MCP/lifecycle qualification, then verify actual merge trees. Previous-source success does not transfer.
2. Complete 837f's own official native/formal acceptance; its new CLI/adapter and Linux classic cold results do not inherit or replace all e857 gates.
3. Qualify ordinary installation, upgrade, persisted owners, recovery, leases, rollback and retirement before replacing production installations.
4. Bind the larger native implementation to one complete source/product set; extend modular core and authoring coverage while distinguishing implemented owners from remaining end-to-end qualification.
5. Qualify each target ISA/ABI/loader/system interface on actual devices; CPU results do not qualify accelerators.
6. Expand formal properties and checker implementation assurance; measure whole-program performance and NDU net benefit with complete cost and failure accounting.

This index neither activates production nor retires existing durable owners. Documentation descendants do not inherit whole-tree execution qualification merely because compiler source authority is unchanged.
