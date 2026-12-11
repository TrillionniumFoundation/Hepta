# HIA verifier / formal / cross-platform evidence publication

## Scope and source

This package publishes existing audit results; packaging did not rerun tests or device operations and did not edit Hepta-main. The verifier source is exactly `421c2ca28c664cedc14fe3b840bedaa29f9d47c8`, tree `e87aa4d35be4c1f717f0d456f72157618256535d`. The independent worktree was clean. The formal run recorded 2,888 tracked files and source inventory SHA-256 `c96fb8bfaa8757646fa7fde21a0b962674864d17acae6fb210e73e96869b3912`.

`audited-source-snapshot.tar.gz` contains exact commit bytes for the seven retained Lean models, their locks, reviewed verifier owners and test modules. `SOURCE_IDENTITY.json` records every included file hash and immutable GitHub URL. This selected snapshot is an inspection aid, not a standalone build or a substitute for the complete checkout.

## Executed results

| Existing execution | Result | Evidence |
| --- | --- | --- |
| Retained formal inventory | Seven Lean models; **114 kernel theorem checks**; changed model rejected; axiom dependencies checked | Original formal report, generated Lean input, checker/support identities and logs |
| Main verifier / SafeCore / proof / translation gate | **143 / 143 passed**, zero skips, 32.340 seconds | Original final raw log |
| Agent machine validation / adoption / lease and snapshot gate | **24 / 24 passed**, zero skips, 18.498 seconds | Original raw log |
| Core structure / composite / admission source inventory gate | **47 / 47 passed**, zero skips | Original command and observed result in original audit JSON; standalone raw log was not retained |
| Selected Core formal component | Passed; two negative controls; native_cases = 0 | Original qualification report and generated positive/negative Lean inputs |
| Register-safety component | 14 theorem checks, three negative controls, 272 VM cases | Original qualification report and sources |
| Initialization-prefix component | 16 theorem checks, three negative controls | Original qualification report and raw stdout/stderr |

These are separate gate totals, with overlap. They are **not 214 distinct tests**. Do not add the component theorem counts to the 114 retained-model checks as disjoint whole-language theorems. The first rough regex count was corrected to the actual qualification report's 114 checks; the original final kernel report is authoritative.

Runtime identities: Python 3.12.16, Lean 4.19.0, Z3 4.15.4.0, jsonschema 4.26.0. Lean archive SHA-256 is `6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe`; checker binary SHA-256 is `92c3d35b5bfaa5e0fea413a775d504cf46cd95e1345df61c2274f76779e7e023`. The installer receipt and 809-support-file manifest are preserved in the raw archive.

## Preserved failures

Two actual environment failures remain byte-for-byte in the raw archive. The first attempted 143-test gate had one failure because the fresh-consumer child intentionally resets PYTHONPATH, leaving the target-only Z3 install unavailable. The next isolated-venv attempt ran 120 tests with one import error because jsonschema was missing. The existing required dependencies were then installed in the isolated environment; the unchanged original 143-test gate passed. Product source and proof rules were not altered to obtain acceptance. These failure logs must accompany the final passing log.

## What the evidence establishes

The typed Core verifier contains real SSA/control-flow, ownership, borrowing/provenance and effect checks. The seven Lean models prove properties of explicitly modeled fragments: selected Core, register safety, capability renaming/lifecycle/borrowing, initialization prefix and NDU budget erasure. The report explicitly denies Python-checker soundness, complete ISA/ELF/ABI implementation refinement and whole-language soundness.

SafeCore independently reads the actual supplied final x86-64 ELF and uses a separate symbolic machine model to check its admitted Core relation. Missing solver, timeout, unknown result and unsupported inputs reject; producer flags alone do not establish this relation. Its bounded domain is one function, at most 16 blocks / 64 operations, no loops/calls/recursion/owner allocation, at most one borrowed range, at most six expanded ABI arguments, 64 KiB text and an assumed 16 KiB stack. Version 1 is unsigned/bool; version 2 adds u16 and checked casts. The agent-exposed profile is narrower, scalar-only, with no borrowed/foreign entry.

The loaded validator checks the sealed file identity, entry offset, process mapping and live RX bytes before/after the observed execution window. This is useful binding evidence under the sequential conforming-host contract. It does not prove that an arbitrary host cannot mutate future process state.

The trusted computing base still includes the admitted semantics and Core-to-machine model, Python verifier implementation, Z3 and its interface, ELF/ABI/loader assumptions, caller/FFI behavior, OS and hardware; the abstract proofs additionally rely on the Lean kernel and allowed axiom dependencies. Removal of LLVM from a code-generation path does not eliminate these trust dependencies. General concurrency, arbitrary FFI, complete platform semantics and full-language safety remain unproved.

## Cross-platform evidence

`cross-platform-audit.json` preserves the complete separate followup: four public JSON reports parsed, immutable GitHub files and live CI state inspected, ten relevant commits compared with main. All ten compared branch commits diverge from `421c2ca`; the corresponding direct AArch64 / Mach-O / compact implementations are absent from that main snapshot.

The separate branches contain substantial positive evidence: Android raw native Core generation/application execution; Linux ARM64 CI run 47636312293 is now completed/success; actual Mac direct Mach-O execution; Android foreground APK/LAN/restart receipts. Later December 7 documents record AArch64 target compiler/packer self-bootstrap and a 974,184-byte compact complete compiler under the original one-MiB image/workspace bounds. The latter physical reports are described with hashes in public source documents but were not independently replayed or fully parsed in this followup. They must retain this evidence-level distinction.

No same-source common release across these platforms is qualified. Android raw native compiler evidence must not be transferred to the separate hosted-emitter APK route. Mac loopback and unsigned iOS AOT do not establish physical iPhone execution. Historical RISC-V QEMU/LLVM observations do not establish a current direct RISC-V backend. Main Windows host capture is not a PE/COFF backend.

## 可直接用于报告的五句中文

HIA 已在明确限定的 Core 与 SafeCore 范围内实现结构、所有权和借用检查，并对部分抽象语义及具体 x86-64 机器码建立了可执行的验证流程。

在这些已声明的模型、输入范围和调用前提内，对具体程序进行功能正确性等性质验证，可以提供 Rust 默认类型检查通常不会自动给出的额外保证，但这不能推出 HIA 整个语言或整个运行系统的安全性已经超越 Rust。

本次实际通过的 114 项 Lean 检查针对七个保留的抽象模型，尚未构成 Python verifier 实现、完整 ISA／ELF／ABI、并发和外部调用的端到端正确性证明。

独立检查最终机器码及实际加载字节能够缩小对代码生成器的信任范围，但语义模型、检查器、证明工具、调用方、加载器、操作系统和硬件仍然处于相应的可信边界内。

因此，目前严谨的结论是“在列明的前提和受支持子集内提供已经验证的安全与正确性保证”，不能承诺“绝对安全”、笼统的“超越 Rust”，或消除编译器及整个执行环境的全部风险。

## Files and integrity

- `verifier-audit.original.json`: byte-for-byte original execution summary, raw log hashes and counts.
- `formal-inventory-report.original.json`: byte-for-byte original kernel qualification report.
- `raw-proof-evidence.original.tar.gz`: unchanged original 58-member archive, including successes, failures, generated proof inputs and installation identity.
- `cross-platform-audit.json`: unchanged public-evidence followup with exact commits and source URLs.
- `audited-source-snapshot.tar.gz`: selected exact commit source bytes for review.
- `SOURCE_IDENTITY.json`: source/tree/inventory and selected-file hashes; evidence limitations.
- `EXECUTED_COMMANDS.txt`: recorded commands for the three unittest gates plus reconstructed entrypoint/arguments for the retained formal inventory, not rerun during packaging.
- `SHA256SUMS`: SHA-256 for every other file in this publication directory; it intentionally does not hash itself.
