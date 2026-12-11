# HIA: current implementation and acceptance

As of **2026-12-11, America/New_York**. See the [current full architecture audit](audit/HIA_ARCHITECTURE_AUDIT_20261211_38B4_ZH.md), its [structured evidence and blocker ledger](audit/HIA_ARCHITECTURE_AUDIT_20261211_38B4.json), and the immutable [December 10 index](https://github.com/TrillionniumFoundation/Hepta/blob/89028d51093ad1f2aa4010bda62d7ae2c4285cb6/docs/CURRENT.md) for the earlier source-specific observations.

**HIA has an independent typed Core, direct machine-code generation, and a real bounded self-hosting compiler. The common candidate now has source-matched backend and finite Linux/Mac/Android hardware observations. Whole-language and whole-worker self-hosting, universal safety, general Rust/C++ performance superiority, and a complete release for every device remain unestablished.**

## Source identities and qualification boundaries

| Scope | Exact source | Meaning |
| --- | --- | --- |
| Common Hepta candidate | `89028d51093ad1f2aa4010bda62d7ae2c4285cb6`, tree `305d8545846ddbabdd9d759a038f41f1becb44ff` | Integrated leaf/immediate, selfhost scalar shared, explicit Agent delivery, Linux AArch64 and narrow Mac/Android producers |
| Paired Runtime candidate | `6774115f7563ec69d32bd4ee0d83eb5119c2ddf0`, tree `a6e60b06b28cf223dbcb43a18e06b379bb571200` | New catalog/schema/router alignment; both real MCP/SSH workflows pin the common Hepta source |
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
| Agent discovery | Eleven versioned tools and bounded language/profile/example/proof resources | Successful scripted transport is separate from actual unfamiliar-Agent learning |
| Formal checking | Scoped Core-to-final-byte properties and actual loaded-image binding | Whole checker/ISA/language/concurrency/FFI soundness and hardware assumptions remain |
| NDU | Caller-side explicit finite-plan advice with retained costs and strong ordinary controls | Not an implicit compiler optimizer; learned macro dynamics and net real-task benefit are not established |
| Linux AArch64 | Explicit hosted primitive Core v1-v8 ELF object production | QEMU and encoding evidence only for this wider path; no HIA-owned A64 selfhost or complete ISA proof |
| Mac/Android arm64 | Explicit hosted narrow unsigned scalar object profiles, actual same-source hardware calls | No general calls/loans/FP/SIMD, Bionic/JNI/App lifecycle or platform MCP qualification |

The selfhost source still uses **125/128 functions, 1,470/1,536 blocks and 8,136/8,192 operations**. Only 56 operations remain. Modularization and explicit multi-image boundaries are preferable to silently increasing the resource contract.

## Current common-source observations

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

## Performance and safety

On the retained tiny u8 ABI workload, the low-overhead leaf measured about 1.52 ns/call, similar to the matched Rust and C++ controls. Paired bootstrap intervals crossed a ratio of 1. Canonical routes took approximately 1.87–2.01 times the matched control time. The experiment did not establish universal superiority or a predefined statistical equivalence claim. CPU affinity was fixed but co-tenancy and frequency were not controlled; model/search/proof/deployment cost is excluded from the runtime-only timing.

[Public reproducibility material](https://github.com/TrillionniumFoundation/Hepta/tree/25c565627d74893583af8048899df6dd1330dd0a/docs/evidence/hia-audit-20261211/leaf-affine) preserves samples, command identities, scoped solver queries and artifact bytes.

The supplied-byte verifier proves stated properties in its declared finite Core/ISA/ELF model. It does not prove the full Python checker, full CPU ISA, foreign pointer liveness, concurrency, side channels or every HIA program. A narrow functional-correctness guarantee may be stronger than ordinary Rust type checking for that property; it is not a whole-language safety ranking.

## Remaining product acceptance

1. Complete one exact common release's original full CI and real Runtime/SSH callers; preserve every failed or unknown original observation. Do not combine different source pins into one success.
2. Migrate remaining Python/Rust/SQLite, foreign-object custody, durable journal, recovery, loading and release owners only after their original callers pass on one replacement.
3. Extend selfhost shared delivery to the supported evaluation/adoption/lease/rollback lifecycle, independently binding actual final and loaded bytes. Current scalar build/proof support does not close that lifecycle.
4. Relieve the real selfhost capacity boundary through explicit modular source/ABI/build contracts; preserve failure ordering, random rescans and original resource limits.
5. Move low-overhead lowering into a HIA-owned producer and then expose an explicit Agent plan; hosted leaf speed does not qualify selfhost canonical speed.
6. Extend target-specific lowering, ABI, object, system, installation and recovery checks. Windows, whole Android applications, GPU and NPU remain separate engineering tasks.
7. Validate actual unfamiliar-Agent task delivery and NDU benefit with public discovery, complete costs, strong same-budget controls and actual downstream use.
8. Expand exact formal properties and implementation refinement while retaining explicit OS/hardware/caller assumptions.

## Repository ownership and historical evidence

Historical source contracts, failure reports, unknown outcomes, deadlines and caller identities remain immutable. The old native-branch failures documented in the December 10 index remain attached to those commits; a newer common-source cold pass does not retroactively fix them.

This index and the audit evidence do not activate production, retire existing durable owners or authorize execution from a serialized receipt. Documentation-only updates outside source authority do not change the source identity of the qualified compiler.
