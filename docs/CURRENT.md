# HIA: current implementation and acceptance

## Audit continuation and native module graph — 2026-12-17

This continuation starts from Hepta candidate
`0ff780faf809fc111aaa89a6531c34a2171e429a` and Runtime candidate
`e0a0837f9fd91a3b285d174d121e251369b2f8f9`. The first integrated change is
[`4742b7d`](https://github.com/TrillionniumFoundation/Hepta/commit/4742b7d37591ca1a444ea244168ff8b225250ffd);
standalone checker discovery follows in
[`362371f`](https://github.com/TrillionniumFoundation/Hepta/commit/362371f65196ad72d4f9d9452b53e602525c4365).
Later fixed-source observations below retain their original identity.

- The [real compiler closure experiment](../experiments/hia_compiler_modules_v4/README.md)
  now has an explicit native graph mode. Its actual HIA graph is compiled by the
  unchanged compiler and runs before whole resolved-Core admission, four native
  frontend/object pairs, native linking, and the real linked `f121` entry.
  The new retained observation has 58 application entry calls and 25/25 controls
  with zero skips. The graph rejects a private import, an unused dependency
  cycle and a missing module. Independent review also reran four graph controls.
  This is one fixed four-module/ten-function compiler closure; complete compiler
  module selfhosting and the original full cold qualification remain open.
- The [explicit supplied-ELF scalar-call checker](HIA_SAFE_CORE_SCALAR_CALLS_V1.md)
  checks two to four reachable single-block unsigned functions, an acyclic call
  graph, exact nested return sites, stack/ABI preservation and final object/image
  binding. Restored original artifacts cover 14 positive/adversarial tests.
  Its proof does not cover the ten-function borrowed/CFG compiler closure above.
- Agent discovery publishes `scalar_call_validation` and its packaged guide.
  It explicitly reports `available_via_hia_verify=false`: the standalone
  Python/checkout CLI checker has not been connected to the existing Agent
  receipt consumer. Seven discovery/package checks and 24 proof/legacy-boundary/
  support checks passed in the retained follow-up; wire catalog and old proof
  consumption remain unchanged.
- On the exact `4742b7d` tree, a restored focused integration run passed 29
  checks. One common affine Core generated Linux x86-64, Linux ARM64, Mac ARM64
  and Android ARM64 objects. Linux x86-64 and the actual LAN Mac each completed
  512 correct full-width ABI observations. The same Mac object was 521 bytes
  with SHA256 `39fbca75ddc1aa1e81182cfb930e4b8b803fc04779818e1686f482fdb29cabe0`.
  This is one scalar program, not whole-language/device or performance acceptance.
- A live installed discovery still reported the older eleven-tool
  `61325aad...` catalog and hosted backend. Two original live operations became
  UNKNOWN and their job-directory observations failed; they were not replayed
  under replacement keys. The Runtime
  [launch-state fix](https://github.com/TrillionniumFoundation/hepta-runtime/commit/71d6a5f1910b1942255328c25abe438658a2ef8d)
  handles `launch_unknown` without misreporting acceptance. It does not recover
  missing job directories or establish deployment.

An executor restart lost the first temporary evidence directories while the
workspace Git objects survived. New observations and archives explicitly record
the restart, retained reference provenance and fresh execution identities.
Historical pass summaries do not replace missing original bytes. Complete
new-head CI, exact paired qualification and production activation remain separate
acceptance gates; none is inferred from source tests or an old successful run.

## Architecture and implementation audit — 2026-12-16/17

This section records the current audit lineage. All later counts are tied to the source identity below; historical observations in subsequent sections retain their original scope.

- Audited main: Hepta `0ca4420df08f2223a8b8a8bcf83363d0ab7729d1`, Runtime `f9dfe4f4b7ddebe0f715c051b0a1dac31316fbf9`.
- Ordinary v9 interface, Agent profile and coherent slot-observation repair: [b7f26244](https://github.com/TrillionniumFoundation/Hepta/commit/b7f26244f45ec17e1224288190b1abebb208b3d9). It shares tree `fff034e429404465fda9a9866bc47e809e3caa6d` with independently tested local commit `8755980f6de731a3aae22df08c37b9f2133f42f8`.
- Follow-up [ca61c38](https://github.com/TrillionniumFoundation/Hepta/commit/ca61c38dc89cb3ede1e0396ee2cddaa733a59b0a) repairs one exact CI required-set entry and its generated source digest. The original full-source observation remains 916 passed / 1 failed out of 917 invocations; the complete affected workflow/selfhost contract modules passed 34/34 after this two-file correction.
- On b7's product tree: original cold 11/11 in 72.8184 seconds under unchanged 180+3 limits, 55 native interface and 24 derived-frontend tests, 265 verifier/ownership/Clang tests, 32 independent profile probes, and five coherent WAL snapshot cases on each reference/native path passed.
- Mac and Android each passed the original 11-program/868-case scalar gate after independently reconstructing all 3,450 b7 source files. Their 22 fixtures were byte-identical. This remains finite hosted scalar qualification, not whole ARM selfhosting, complete ABI proof or device deployment.
- The exact-b7 [formal run 49974424551](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49974424551) passed with original Lean, final-machine-byte, ARM object and loaded-image gates. Its original artifact has SHA256 `0fbccdd3705d72d17b055bd4c9942fe7e65bd95e79889af68dc8cd040e4b7ea6`. Later heads retain their own qualification obligations.

The b7/ca61 classic compiler is **126 functions / 1,515 blocks / 8,141 operations**, leaving 2 / 21 / 51 under the 128 / 1,536 / 8,192 limits. The keyword compiler is 126 / 1,504 / 7,699. The older 125 / 1,475 / 8,190 observation below is historical and must not be used as the current capacity.

Independent typed abstract assembly, direct object emission and bounded native selfhosting are real capabilities. Python source generators, remaining hosted owners, scalable separate compilation, complete machine semantics and full platform delivery remain separate unfinished work. Current canonical affine microbenchmark paths were about 1.9–2.0 times the GCC/Rust O3/LTO call latency; explicit leaf paths were approximately tied, without a measured strict advantage. These are workload-specific results.

New public slot-status development has a twelve-tool default catalog and preserves the eleven-tool historical views. The native journal ordinal is 13; the private resource-read ordinal remains 12. Original read-only snapshot replay, fresh request identity, zero slot/version/lease mutations, independent adoption authority, and actual journal/ledger execution provenance are required. A helper-selection digest by itself is not evidence that a native operation ran.

## Historical observations

## Fixed-source architecture audit — 2026-12-14

The [December 14 architecture audit](audit/HIA_ARCHITECTURE_AUDIT_20261214_FD4273_ZH.md)
examines Hepta `167e21a84ee86a46d62b0c9ec600eb25cfb42e14` and Runtime
`70ff5927b1605cef632ea5c15c2bd6847a2d4886`. Its first implementation commit is
[`f9d700967b7e2fdfe20e27c9a84b4d13892f623d`](https://github.com/TrillionniumFoundation/Hepta/commit/f9d700967b7e2fdfe20e27c9a84b4d13892f623d),
with public build discovery, actual assembly intake in reference/native-control
CLI paths, and final macro-budget checks with scoped ordinary/native replay.
The accompanying [result ledger](audit/HIA_ARCHITECTURE_AUDIT_20261214_FD4273_RESULTS.json)
records exact source identities, original runs, and remaining blockers.

**Independent typed assembly, direct machine code and bounded selfhosting are
implemented. Whole-language/worker ownership, absolute safety, universal
performance superiority and complete all-device delivery remain unestablished.**

The inspected classic compiler now contains **125 functions, 1,475 blocks and
8,190 operations**, leaving only **2** operations under the unchanged 8,192 limit.
The separate keyword core contains **125 / 1,466 / 7,791**, leaving 401 operations
but retaining the same function ceiling. The older 8,136 / 56 figure below is
historical and must not be used for current capacity decisions.

The audit re-executed original and modified-source generation chains, checked
114 abstract-model Lean declarations, and retained source-specific machine-byte
validation and scoped tests. These are separate guarantees, not a whole-system
proof. Both local full-cold timeout observations remain failures. Successful
GitHub steps and later complete runs retain their own environments and identities;
no test or original 180-second qualification budget was removed or relaxed.

The pre-existing Runtime audited failure tested **dafd797f + 70ff5927**, not the
new repair. An independent workflow at
[`162231c1dda26c5dddf2c0e52f658c06494f83d4`](https://github.com/TrillionniumFoundation/Hepta/commit/162231c1dda26c5dddf2c0e52f658c06494f83d4)
qualifies **f9d7009 + 70ff5927**, recording its orchestration identity separately
and preserving the original cold, Typed, MCP/SSH and lifecycle gates.

The original [exact-pair run 49455054684](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49455054684),
attempt 1, **completed successfully**. All eight stages passed: cold **11/11**
outer and **5,149/5,149** nested checks across **38/38** phases in **104.889 seconds**
under the original **180+3-second** budget; language **1,242/1,242** and selected
native integration **117/117**. Independent readback verified the original ZIP
digest, generation chains, Typed original artifacts, and every one of **1,143**
source-export files against both their manifest and the pinned GitHub tree.
This qualifies that declared Linux x86-64 MCP/SSH scope. It does not deploy the
installation, execute Typed or ARM targets, or retire hosted worker owners.

The original repair [push Core run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49453459560)
and [PR Core run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49453605056)
also both **completed successfully on attempt 1**: each native job has 92/92
successful steps and each source job 27/27, with no failed or skipped steps.
The PR checked out merge commit `bc8fa51798d2eb1bf174c84308ce1af5d11b1c5a`;
its tree equals the tested f9 repair tree. Original push/PR formal and PR NDU
research gates passed as well. These successful source-specific observations
do not replace the separately retained failed local or historical runs.

### Keyword producer successor and first-use evidence

The explicit complete-keyword compiler producer is implemented in candidate
[PR #1311](https://github.com/TrillionniumFoundation/Hepta/pull/1311), currently
`e71c27caf97847c8b0442f8edc25177c8ba455e8`, paired with Runtime candidate
[PR #472](https://github.com/TrillionniumFoundation/hepta-runtime/pull/472),
`cd828b0139bff7be183b8f614de28362eb5059b7`. Complete initialized B3 selection,
v2 provenance and installed resources are explicit; classic v1 remains separate.
Original b32 keyword qualification passed 5/5 outer and 5,163/5,163 nested
checks, followed by five successful native consumer observations. Original
b32 source/native resource-assertion failures and PR cold timeout remain failures;
e71 corrects only that stale exact resource expectation and its source digest.

The original [new exact-pair run 49471813877](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49471813877)
for b32 + cd828b **failed its unchanged cold prerequisite** and retained HOLD.
It did not execute the new keyword MCP scene. The earlier f9 + 70ff qualification
above remains valid only for that earlier exact source pair. New full-source and
123-check keyword-pair acceptance remains open.
R2 also passed its original audited 117-check workflow against the historical
Hepta dafd797f pin; that separate regression result does not exercise keyword selection.

A separate Agent with no inherited conversation completed 15 public CLI calls,
including two preserved format errors, and generated four target objects from
the same normalized Core. An independent C caller then checked the original
Linux x86-64 object on 4,108 inputs. ARM target objects were not executed; this
was a public hosted CLI experiment, not installed MCP or whole-device delivery.
See sections 13–14 of the audit and the result ledger for original identities,
artifacts, source boundaries and remaining acceptance.

### Repository ownership and cleanup

The December 14 audit retains original source contracts, fixtures, successful
and failed observations. Its archive manifest separates implementation evidence
from whole-product acceptance. The source and native owners that remain open are
listed in the current audit and result ledger; helper existence is not ownership
retirement. The dated snapshots below remain historical.

### Remaining product acceptance

The earlier f9 + 70ff exact source-pair gate is qualified within its declared scope.
The new keyword successor pair is not yet qualified. Current
acceptance work covers live installation identity, selfhost module capacity,
the broader typed lifecycle, actual default worker and durable owners,
target-specific delivery, implementation refinement and measured optimization
benefit. See the current result ledger for completed and open items. Older
acceptance lists below retain their original source and observation date.

## Historical fixed-source status — 2026-12-13

**The bounded HIA native leaf/selfhost integration is now merged. Whole-language and whole-worker HIA ownership, universal safety, general performance superiority and complete mobile/desktop delivery remain open.** Source implementation, observed execution and release qualification below refer to distinct fixed commits.

| Scope | Exact identity | Current result |
| --- | --- | --- |
| Qualified Hepta source | `ac8d09cc80808d2e6bbbe22e47b9f6d0f0426db6`; merged by [#1299](https://github.com/TrillionniumFoundation/Hepta/pull/1299) as `44db61ca06b9094353f4294f667818fd7a178c40` | Actual merge tree `c13edbbf427c654d3bb57204d96d7ae7f738225a` equals the qualified source tree; original PR Core, formal/final-byte and NDU workflows passed |
| Qualified paired Runtime | `07924d0829d47ad5c2bc30ec4fda80b7415c4c81`; merged by [#461](https://github.com/TrillionniumFoundation/hepta-runtime/pull/461) as `388d6685cab454080ddbe18b1998600a28bb0060` | Actual merge tree `ec4119c4fe1e2890d67b642d302bcba87c85f170` equals both original exact/prospective source trees; original common, audited, helper, hygiene and complete Rust CI passed |
| Native immediate-v2 candidate | `5bc75fe407f3dab364684cb4622b86dcbd486d4d`, [#1302](https://github.com/TrillionniumFoundation/Hepta/pull/1302) | Separate HIA-owned immediate producer is implemented; source controls, a final-source ROG cold and one installed consumer passed; complete original native/official qualification remains pending |
| ARM/leaf integration plus corrected preflight | `024b9111e2c9c70d15f267cf9e170a8323672e7e`, [#1303](https://github.com/TrillionniumFoundation/Hepta/pull/1303) | Integrates the existing #1301 source and explicit resource/pin preflight; 385 actual source members, 45 unit and 28 protocol fixtures passed; not a new native or device qualification |
| Paired ARM/retention Runtime candidate | `f293952e600d1116da9d474c770cafe19c6c1e8c`, [#463](https://github.com/TrillionniumFoundation/hepta-runtime/pull/463) | Preserves #462 and the original 184-line retention fix; both original joint workflows now pin 024b; new complete CI and actual joint results remain required |
| Observed configured worker | `2598f4309791d3a023cd5df585ad26810b20c744` | Read-only language discovery succeeded on the existing pinned installation; these source merges did not deploy a replacement |

The original [Runtime full run 49090454996](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49090454996), attempt 1, completed both exact-HEAD and prospective-merge jobs. Each job recorded **2,746 passed / 46 skipped** with all features and **2,701 passed / 34 skipped** without default features, using isolated processes, one thread and zero retries, plus its release and shipped-binary gates. Skips remain skips. The earlier ac8 push Core deadline failure remains a failed original observation; the successful original PR run does not erase it.

### Implemented lifecycle and remaining owners

The merged source pair has an explicit HIA-owned native v1 leaf producer and bounded shared/leaf evaluation, adoption, held/future leases, rollback and release refusal. The December 11 descriptions below saying these are unimplemented or unqualified describe those earlier sources only. Python public admission, worker/protocol/custody, SQLite transactions, Rust MCP/SSH and platform process/loader owners still perform real work. The implementation is not a whole-stack HIA rewrite.

At the inspected ac8/5bc sources, classic selfhost remains **125 functions / 1,470 blocks / 8,136 operations**; the separate keyword semantic component is **125 / 1,461 / 7,737**, saving 399 operations and 9 blocks while retaining the 128-function ceiling. The new v2 producer is a separate image (**22 / 272 / 1,151**), not space consumed inside the classic image. Per-image limits were not silently enlarged.

The ARM integration adds finite HIA-owned cross-production components and independent object validation. Those producer components execute on Linux x86-64 and generate ARM64 objects; this is not ARM-native compiler selfhosting. ARM object profiles still refuse evaluate/adopt/rollback. The new preflight includes the explicit `OBJECT_VALIDATION_FILES` group in source identity, but continues to reject all 15 ARM selector fields. Windows native delivery, whole Android applications/JNI/permissions, GPU/NPU and complete platform installation/recovery remain separate gates.

### Evidence and qualification limits

The original audited 079/ac8 archive retains leaf object/final bytes but omits the four actual shared-execution baseline/candidate object/final files. Their reports and bindings do not replace absent original bytes. Runtime #463 exports those exact files after the original lifecycle; it does not retroactively repair the older archive.

For 5bc, the ROG **Python 3.14.4** cold passed in **88.279255 seconds** under the original 180+3 budget with 3,215 source files unchanged. It does not erase the earlier local Python 3.12.16 timeout or substitute for official Python 3.14.10 CI. The following original ROG native-gate launch has a fenced **UNKNOWN historical outcome** and was not replayed.

A separately identified installed-only experiment completed sdist → wheel → isolated installed modules for one XOR255/simm32 leaf, with five recorded supplied-byte obligations, 1,024 full-RAX calls and before/after RX binding. Its initial missing-script setup failure and later successful original owner remain separately retained. This is not the complete native suite, MCP release or a timing benchmark. A later reconstruction of the local workspace lost the complete original files from two earlier cross-host experiments; their historical observations and recovered summaries must not be presented as a fully retained downloadable original artifact set. The ROG cold and installed-only originals are separate preserved evidence.

NDU remains explicit finite-plan advice. Its reassessment instructions now require the separately retained original comparison evidence and inspection of the new assessment; exit code 2 alone is not evidence of the intended HOLD result. No incremental real-task net benefit or universal safety/performance claim is established.

## Historical snapshot — December 11, 2026

**Everything below retains its original observation date and source identity. Older “current”, “pending” and implementation statements are historical; use the fixed-source table above for the December 13 state. Historical device and performance observations are not relabelled as new-source qualification.**


### 最新共同版本观察（2026-12-11 22:11 UTC）

Hepta 1775 原完整资格已通过并合入 3a418e4；审计与证据的53个文档路径随后由 #1266 合入 3e96c3f，不改 compiler/sourceauthority。配套 runtime b927 原完整 run48870000397 的 exact 与 prospective 全部成功，common/audited/helper/hygiene 也全部成功，已由 #449 合入 7f0d5f16，tree74b691 与两条原检查完全相同。每条 Rust 原测试计数为2736 passed/46 skipped与2691 passed/34 skipped。

[完整 runtime 原始 CI 证据](https://github.com/TrillionniumFoundation/hepta-runtime/blob/2d84698b51b5204a5db6e778e50c47d5f832e64c/docs/audit/2026-12-11-hia-b927-1775/full-ci.json)。shared delivery 仍拒绝 evaluate/adopt；新的执行配置与容量模块 successor 正在独立实现，尚未资格化。下方较早阶段保留其原始观察时点，不覆盖这里的最终结果。


As of **2026-12-11, America/New_York**. See the [current full architecture audit](audit/HIA_ARCHITECTURE_AUDIT_20261211_38B4_ZH.md), its [structured evidence and blocker ledger](audit/HIA_ARCHITECTURE_AUDIT_20261211_38B4.json), and the immutable [December 10 index](https://github.com/TrillionniumFoundation/Hepta/blob/89028d51093ad1f2aa4010bda62d7ae2c4285cb6/docs/CURRENT.md) for the earlier source-specific observations.

**HIA has an independent typed Core, direct machine-code generation, and a real bounded self-hosting compiler. The common candidate now has source-matched backend and finite Linux/Mac/Android hardware observations. Whole-language and whole-worker self-hosting, universal safety, general Rust/C++ performance superiority, and a complete release for every device remain unestablished.**

### Source identities and qualification boundaries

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

### Implemented boundaries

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

### CLI successor 1775

The original 890 full native CLI gate found unsynchronized help/choices and actual backend/target routing. The successor corrects HIA control/format, dispatch and kind/target forwarding while preserving selected-native refusals for hosted ARM producers. It retains every original CLI test and adds actual object/architecture and conflict controls.

Fresh matching-source cold: **11/11 outer, 5,049/5,049 nested, 80.755 seconds within 180+3**. Original CLI gate: **23 tests, zero skips, 8.879 seconds** on CPython 3.14.4. The exact-source push passed the original CLI step under official CPython 3.14.10; complete push/PR workflows remain required. The authority still has 968 members, with eight updated hashes plus normal contract regeneration; backend, selfhost compiler, Core API and Agent service implementation bytes are unchanged. No old hardware observation is relabeled as a new 1775 run.

[Exact-source CLI evidence](audit/evidence/cli-platform-sync-1775befa/PUBLIC_SUMMARY.json) and [environment scope](audit/evidence/cli-platform-sync-1775befa/PUBLIC_ENVIRONMENT.json).

### Current b927 / 1775 joint observation

Both original actual MCP/SSH integration lanes passed: **common 10/10, audited 18/18**, with new source-bound cold runs of 97.782 and 141.409 seconds within the unchanged 180+3 limit. Before/after source snapshots match the exact pair. The object control still executes all 256 u8 inputs; the shared scenario retains final-byte proofs but does not execute its function or enable evaluation/adoption. Original helper tests passed **49 tests in both feature modes**. Complete exact-source Rust CI passed; the prospective-merge workflow remains in progress.

[Original source-bound joint evidence](https://github.com/TrillionniumFoundation/hepta-runtime/blob/e1020f804aae1dabd903df4cc73b01c59b40895d/docs/audit/2026-12-11-hia-b927-1775/qualification.json).

### Retained 890 backend and platform observations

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

### One real fresh-context Agent observation

An Agent with a new conversation context received only the mathematical function `((x XOR 90) + 17) modulo 256`, fixed facade entry and a 30-minute / 60-call budget. It learned from actual public tools/resources, submitted one admitted HIA candidate, emitted a shared artifact with the actual HIA compiler and obtained a supplied-byte proof in **53 calls and 743 seconds**.

A separate consumer retrieved exact issued Core/object/final bytes, without rebuilding or relinking. It checked **256 independent Core-oracle cases, five fresh SMT obligations and 1,024 complete-RAX native calls**, with sealed and live executable bytes stable before/after. All 3,114 source files stayed unchanged. The approximately 0.630-second consumer preserved its separate 120-second budget.

The observation remains bound to **677/890**, not a later source. Model usage/cost is unknown, not zero. Preserved pagination and transport-read failures are described in the report. This is one simple task, not proof of general learnability, model prior-knowledge isolation, whole-language soundness, NDU benefit or production activation.

[Full bounded trial and actual reproducibility material](audit/evidence/fresh-agent-890-677/README.md).

### Performance and safety

On the retained tiny u8 ABI workload, the low-overhead leaf measured about 1.52 ns/call, similar to the matched Rust and C++ controls. Paired bootstrap intervals crossed a ratio of 1. Canonical routes took approximately 1.87–2.01 times the matched control time. The experiment did not establish universal superiority or a predefined statistical equivalence claim. CPU affinity was fixed but co-tenancy and frequency were not controlled; model/search/proof/deployment cost is excluded from the runtime-only timing.

[Public reproducibility material](https://github.com/TrillionniumFoundation/Hepta/tree/25c565627d74893583af8048899df6dd1330dd0a/docs/evidence/hia-audit-20261211/leaf-affine) preserves samples, command identities, scoped solver queries and artifact bytes.

The supplied-byte verifier proves stated properties in its declared finite Core/ISA/ELF model. It does not prove the full Python checker, full CPU ISA, foreign pointer liveness, concurrency, side channels or every HIA program. A narrow functional-correctness guarantee may be stronger than ordinary Rust type checking for that property; it is not a whole-language safety ranking. Rust verification tools can also establish additional specified properties; fair comparisons must use the same property, scope, assumptions and final execution object.

### Independent capacity candidate

[PR #1274](https://github.com/TrillionniumFoundation/Hepta/pull/1274) publishes the separate keyword initializer/semantic/packer design at `c39158c1c50959d364aba2b7dc41b9ac8b8f6035`, tree `78304618db4c5a196317a383796377d0becc4914`. The semantic component uses 125 functions / 1,457 blocks / 7,749 instructions: 387 fewer instructions and 13 fewer blocks, with unchanged per-image limits. The 128-function ceiling remains. Default classic cold, Core-JSON manifest and Agent/MCP producer are unchanged.

Independent source review found and corrected two ABI issues before the freeze: larger valid workspace rejection and changed first-error ordering for multiple invalid lengths. Frozen-source classic cold passed 11/11 outer and 5,049/5,049 inner checks in 78.14 seconds with all 3,127 tracked files unchanged. **The first full module qualification failed:** ten of 5,125 inner checks concern names-family alpha/module source image identities. The failure and complete cleanup are preserved. The old helper hard-codes the monolithic selfhost source, including its previously passing ELF reconstruction. A separate original CI attempt reached its unchanged 180-second deadline with complete cleanup. The candidate is not yet qualified or merged; component-aware reconstruction must retain every original relevant positive and negative control. Its successor is also restoring the original bounded archive lane and shared two-worker family schedule, including actual ELF/CLI delivery.

The [full audit](audit/HIA_ARCHITECTURE_AUDIT_20261211_38B4_ZH.md) records source identities, actual capacity, table/ownership assumptions and the original failure hashes.

### Shared execution lifecycle implementation

An independent candidate is now being implemented from qualified Hepta main. Its proposed operator selector is `selfhost-scalar-shared-execution-v1`; the existing build/proof-only delivery and default refusal remain unchanged. Evaluation, adoption and future lease invocation must share one captured Core/object/final/proof subject, fresh child-owned verification, sealed/live RX byte binding and complete-RAX observations. The original deadlines, durable request owner, budget, slot CAS and journal remain authoritative. The paired Runtime provider must accept exactly the same explicit profile. This work is not yet qualified. See the [source-based design and acceptance plan](audit/evidence/selfhost-scalar-execution-plan-1775/PROPOSAL.md).

### Historical remaining product acceptance — December 11

1. Complete one exact common release's original full CI and real Runtime/SSH callers; preserve every failed or unknown original observation. Do not combine different source pins into one success.
2. Migrate remaining Python/Rust/SQLite, foreign-object custody, durable journal, recovery, loading and release owners only after their original callers pass on one replacement.
3. Extend selfhost shared delivery to the supported evaluation/adoption/lease/rollback lifecycle, independently binding actual final and loaded bytes. Current scalar build/proof support does not close that lifecycle.
4. Relieve the real selfhost capacity boundary through explicit modular source/ABI/build contracts; preserve failure ordering, random rescans and original resource limits.
5. Move low-overhead lowering into a HIA-owned producer and then expose an explicit Agent plan; hosted leaf speed does not qualify selfhost canonical speed.
6. Extend target-specific lowering, ABI, object, system, installation and recovery checks. Windows, whole Android applications, GPU and NPU remain separate engineering tasks.
7. Extend the completed single fresh-context task to repair, multiple tasks/targets and real lifecycle use; assess NDU separately with complete costs and strong same-budget controls.
8. Expand exact formal properties and implementation refinement while retaining explicit OS/hardware/caller assumptions.

### Repository ownership and historical evidence

Historical source contracts, failure reports, unknown outcomes, deadlines and caller identities remain immutable. The old native-branch failures documented in the December 10 index remain attached to those commits; a newer common-source cold pass does not retroactively fix them.

This index and the audit evidence do not activate production, retire existing durable owners or authorize execution from a serialized receipt. Documentation-only updates outside source authority do not change the source identity of the qualified compiler.
