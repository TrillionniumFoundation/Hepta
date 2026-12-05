# HIA: current implementation and acceptance

This index separates the default branch from unmerged native-delivery and
platform candidates. It replaces the obsolete v75/v77 continuation narrative.
Earlier observations retain their exact scope in the
[687d389 version of this file](https://github.com/TrillionniumFoundation/Hepta/blob/687d389ead4be9bfe2636bb7018b86955c3061e9/docs/CURRENT.md).
No earlier failure or time limit is reclassified.

## Audited identities — 2026-12-05

| Line | Exact source at this audit | Scope |
| --- | --- | --- |
| Hepta default branch | `687d389ead4be9bfe2636bb7018b86955c3061e9`, tree `bcc56f4143ef7bb2682b232d814c1e9ba6ce6a21` | 2,581 tracked files; 178 .hepta sources; 186 package Python modules; Core v8; v92p selfhost support contract |
| Runtime default branch | `0d6496483b0119bc8a55ee08779ac4e4d4ec0366` | Rust MCP router, eleven HIA tools, hosted worker integration |
| Native job/proof convergence | [#1183](https://github.com/TrillionniumFoundation/Hepta/pull/1183), `c68e77378419b0f51ac23ae788a6efd0ed9453c4` | Separate native source, construction, delivery and proof declarations |
| Native compiler continuation | [#1194](https://github.com/TrillionniumFoundation/Hepta/pull/1194), `150231d03a58f2ecbc39ead56319219a6652c3df` | Core v9, numeric lookup, native NDU construction and 1,910-source cold authority |

These are immutable observation points, not aliases for future branch heads.
The default tree contains 1,151 Python files across production, authoring,
tests and research. Extensions alone do not establish runtime ownership.
The default [selfhost contract](HIA_SELFHOST_CORE_SUPPORT.json) binds 915
source files; successful identity checking does not prove execution.

## Independent language and direct machine code

HIA is a typed abstract assembly language with its own Core semantics,
SSA/CFG rules, integer widths, effects, ownership and borrowed resources.
Assembly uses `hia-asm.v1`; structured Core is its canonical JSON form.
Both use .hepta. One HIA operation can lower to multiple native instructions
and runtime checks. No removed high-level Hepta frontend is required.

The default direct path is
[hia_program_native.py](../hepta/hia_program_native.py), with x86-64 encoding
and ELF construction in hia_machine_x64.py and hia_machine_elf.py.
Relocatable-object emission requires neither LLVM nor an external assembler
or C compiler. Its default implementation is Python; direct generation and
HIA-native implementation are separate properties. The shared-library route
still invokes an admitted linker. Memory helpers and platform services retain
their declared ABI dependencies.

The ordinary entry is `hia = hepta.cli:hia_main`, with fifteen actions.
For this entry, textual assembly is checked/imported before Core `build`.
The separate [native stdio](HIA_AGENT_STDIO_NATIVE.md) supports six commands:
capabilities, verify, compile, render-assembly, assemble and check-assembly.
The later native continuation has its own seven-command interface including
catalog; discover capabilities from the selected installation.

## Self-hosting and whole-product ownership

The default line contains an actual HIA scanner/parser/checker/x86-64 emitter.
Cold qualification checks an original B1/B2/B3 fixed point, an altered-source
successor fixed point, independent behavior references and resource refusals.
Matching bytes alone are insufficient: all required phases and original
deadlines must complete.

| Component | Default line | Native continuation and remaining acceptance |
| --- | --- | --- |
| Compiler | Bounded Linux x86-64 HIA compiler and explicit selfhost object build | Core v9, six internal results, endian-aware word memory and private recursion exist separately; whole supported-language equivalence still needs qualification |
| Bootstrap | Python seed/build driver and GNU ld remain declared dependencies | Later contract declares HIA frontend/projector/backend/packer and native observer/owner; this is material progress, not main adoption |
| CLI/build | Hosted ordinary CLI, selected HIA dispatch and separate native stdio | Native wheel/build/release routes exist; public routing must use the same admitted source and delivery |
| Worker | Eleven-tool service with selected native policy/encoding helpers | Native job/proof owners exist; durable effects, original-request recovery and running-image readback must pass as one installation |
| Runtime | Rust MCP server and durable process owner | Native integration candidates have separate pins/gates; default runtime remains Rust |
| Installation | Native installer and selector components | Complete cold, installed rebuild, runtime cutover, in-flight retention and old-owner retirement remain separate gates |

The native continuation uses tools.hia_wheel_backend and a
seed → cold → source-bootstrap → release route. It must not be described as
merely the default Python bridge. Its audited compiler source has 127 functions,
1,514 blocks and 8,144 operations, leaving 1 function, 22 blocks and 48
operations within the current declared limits. Extending it needs deliberate
capacity/representation work, not an unsupported whole-language claim.

Whole-language self-hosting, compiler formal correctness and whole-native
delivery are not established by a source contract or a component fixed point.
Retiring an old owner requires preserving its real callers, effects, durable
identities and recovery behavior.

## Agent tools, contextual optimization and NDU

The runtime implements hia_describe, hia_artifact, hia_read, hia_context,
hia_candidate, hia_inspect, hia_verify, hia_emit, hia_evaluate, hia_adopt and
hia_rollback. Discovery supplies source-bound language, opcode, target,
validation and example resources. An unfamiliar agent can use these in context;
training on HIA in advance is not a prerequisite for trying the language.

The intended flow is discovery → frozen context/candidate → verification →
direct emission → evaluation → conditional adoption, with retained rollback.
The backend is the controlled machine-code boundary behind these tools; it is
not the only discovery interface. Machine plans expose checked instruction,
register and layout choices. Broader algorithm/data-layout proposals require
their corresponding semantic and machine checks before use.

There is no demonstrated automatic whole-program optimizing assembler that
generally outperforms optimized Rust/C++. Direct generation removes a
translation dependency; it does not supply vectorization, global register
allocation or cache-aware algorithms by itself. LLVM research and direct
backends must be reported separately in performance comparisons.

NDU can rank agent continuations such as propose, verify, evaluate, retain,
adopt and stop under a complete cost model. It grants no safety authority.
The [historical same-pool scalar study](HIA_NDU_SCALAR_CONTROL_RESULTS_20261108.md)
recorded 64 identical choices and higher NDU cost in all 64 pairs. That result
is not a benchmark of this new source. The next useful experiment needs
state-dependent multistep choices and uncertainty, equal candidate information
and total budgets for strong controls, held-out tasks, and actual final-use
benefit after model/search/proof/build/rollback costs.

## Formal assurance

The seven Lean files contain 114 named theorem declarations. At the audited
main/#1183/#1194 identities those seven Git blobs are identical. New native
lines add kernel-checking inventory and native proof owners, not a new general
compiler-correctness theorem.

Default Safe Core machine validation covers a finite x86/ELF profile.
The native continuation extends scalar/call/decoder/CNF support and binds
sealed executable mappings. Its function/block/operation bounds, proof
implementation, ABI, host services and hardware assumptions remain explicit.
The required assurance chain is formal language semantics → admitted program property →
verified lowering or independent translation validation → actual emitted,
linked and loaded bytes → the stated execution environment.

Failure, unknown, timeout and unsupported profiles cannot become proof success.
The property set must cover the application's memory, control flow, imports,
concurrency, resources and syscalls. Unconditional absolute safety, universal
superiority over Rust safety and whole-compiler semantic preservation are not
established. See [proof results](HIA_AGENT_PROOF_RESULTS.md) and
[Safe Core machine validation](HIA_SAFE_CORE_MACHINE_VALIDATION.md).

## Platform status

| Target | Audited implementation/evidence | Remaining product work |
| --- | --- | --- |
| Linux x86-64 | Default direct ELF backend; bounded native selfhost/stdio | Complete same-source release, MCP/runtime and installed recovery qualification |
| Linux AArch64 | Main has an LLVM research route; [#1160](https://github.com/TrillionniumFoundation/Hepta/pull/1160) adds a direct reference backend, with 34 scenarios and 354 positive native ABI calls on a hosted ARM64 Linux VM | HIA-native ARM compiler, common installed Worker/MCP path and complete supported domain |
| macOS arm64 | [#1163](https://github.com/TrillionniumFoundation/Hepta/pull/1163) adds Apple scalar ABI/direct Mach-O; retained macOS native observations cover 36 scenarios, 447 calls and 25 expected traps | Common source/runtime integration, installed release and mapped-byte proof; this does not qualify iOS |
| Android arm64 | [#1171](https://github.com/TrillionniumFoundation/Hepta/pull/1171) retains the direct AArch64 object with NDK host glue; [#1174](https://github.com/TrillionniumFoundation/Hepta/pull/1174) has same-APK finite execution and partial LAN/restart observations | Complete current recovery gate, unified MCP, selfhost/compiler domain, permissions and product acceptance |
| iOS arm64 | Unsigned application/signature-envelope candidates | Actual signing, installation, device lifecycle and admitted runtime capabilities |
| RISC-V / Windows | Separate research/format work retains its own scope | No default whole-product direct-backend/runtime qualification established |

One portable HIA source still needs per-target lowering, object format, calling
convention, OS capability and runtime adapters. It does not imply one binary
runs on every device. Linux ARM64 does not automatically qualify
Android/Bionic or Apple platforms. LAN connectivity does not remove local ABI
and execution requirements. Partial Android observations are real progress;
an unfinished later recovery gate neither erases them nor qualifies all cases.

## Remaining product acceptance

| Priority | Concrete blocker | Required closure |
| --- | --- | --- |
| P0 | Public discovery/worker publication and durable observation | Current MCP entry returns exact source/catalog/target identities; original failures remain observable and reconnect resumes the same request |
| P0 | Default native CI failure | Exact-head and prospective-merge CI pass complete original inventories and bounds, without skipped/weakened tests |
| P0 | Divergent source/delivery/runtime lines | One source F, derived delivery D and runtime R, with complete source/package/installed-image readback across the same eleven-tool lifecycle |
| P0 | Native cold/full-owner qualification | All original 60 phases, independent references, altered-source controls and complete Slot/Worker groups finish within original budgets |
| P0 | Publication and version-result binding | Incomplete pack receipts reject before publication; completed rollback generation and epoch match the requested transition |
| P1 | Full selfhost/product ownership | Clean-seed build, verification, package, install, installed rebuild and use of the supported core/runtime, with every foreign effect accounted for |
| P1 | Formal connection to delivered behavior | Proved semantics/independent machine validation cover actual supported programs and loaded images under explicit assumptions |
| P1 | Multi-platform delivery | Same-source acceptance on actual configured desktop/mobile targets, including restart/disconnect recovery |
| P2 | Performance and NDU benefit | Frozen representative workloads against optimized Rust/C++ and strong agent controls; full correctness, costs, uncertainty and unfavorable outcomes retained |

Main run
[47433306411](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47433306411)
passed its source job but failed the selected JSON-wire ordinary callers:
test_native_timeout_is_incomplete_terminated_and_not_adoptable took
5.116524949 seconds against the original less-than-5-second assertion.
It was the sole failed case in that 91-test group. Audited #1192/#1193 PR
runs failed the same assertion; a successful separate push run does not
erase those failures.

Formal kernel checking and native cold are distinct. #1183 has a successful
push formal run and a failed pull-request-event native-owner construction run;
both checked out the same audited c68e773 source. Audited #1194 runs pass the
mathematical inventory but fail at native-owner construction before subsequent
machine cases. Preserve each original run's actual checkout and scope.

## Repairs produced during this audit

[Hepta #1197](https://github.com/TrillionniumFoundation/Hepta/pull/1197)
adds an exact pack-result publication barrier, synchronizes the default native
stdio six-command contract, and charges request preparation, process startup
and report validation to the original runner allowance. Four controlled-clock
regressions reproduced the budget gaps before their repairs. The final local
entry/sealed-runner/lifecycle/deadline gate passed all 25 tests in 38.104s,
without skips. This local gate uses the default wire route.

A matching-source cold replay at aae24f4c779a2c119b768fcdef3b6c727d8eaf10
completed its original 38 phases,
11 outer and 5,049 inner checks in 176.745881175 seconds, under the unchanged
180-second work and 3-second cleanup limits. B1, B2 and B3 were identical
673,413-byte images. The complete selected-native JSON-wire group then ran
95 tests: 94 passed and the original timeout case failed at 5.746385021993774
seconds against its unchanged less-than-5-second assertion. The cold result
does not erase this failure. An executor replacement later removed those local
raw reports; their already-returned observations are retained as historical
results, not reconstructed qualification receipts for a new source.

Fresh development profiling located the dominant cost in native JSON-wire
serialization and its continuation transport. Proof revalidation and durable
artifact writes were much smaller. Profiling overhead is not an acceptance
measurement; the original complete gate remains required after optimization.

[Hepta #1198](https://github.com/TrillionniumFoundation/Hepta/pull/1198), stacked
on #1194, restores the two complete cold-plan authors and derives mutation
frame lengths from the captured compiler source. It preserves all 11,614
original plan nodes and their work, adding four pure framing nodes per affected
plan. Eight regression tests pass. The other 58 phase pins and the original
60-phase inventory and 180+3-second budget remain unchanged. Its exact-source
native freeze and complete cold result remain separately required.

[Runtime #402](https://github.com/TrillionniumFoundation/hepta-runtime/pull/402)
binds completed adopt/rollback results to the requested previous version,
exact next epoch and retained rollback generation. The checked generation
comparison preserves u64 precision and legitimate forward jumps after rollback.
The exact-source HIA contract CI passed formatting and 40 tests under each of
all-features and no-default-features. Complete runtime CI is a separate gate.

[Runtime #403](https://github.com/TrillionniumFoundation/hepta-runtime/pull/403)
fixes failed-executable publication: retain the diagnostic, account for short
writes, synchronize both output streams, then publish the complete terminal
receipt and witness. Five new and four existing controls executed the actual
embedded Python supervisor. Rust build and test CI remains independently
required. Read-only observation of the original public manifest request found
a historical failed exec and an incomplete receipt; this does not establish
whether its configured path is still absent today, and the old job was not
rerun or rewritten.

An independent public `hia_describe(section=backend)` request subsequently
completed, and its returned resource URIs resolved the current manifest,
backend and target. Public discovery is therefore not wholly unavailable.
The running public target still declares x86_64-unknown-linux-gnu, Core v1-v8
and self_hosted=false; it is a different installation from the Core v9 native
candidate. The old manifest request remains a historical failed job. Fresh
isolated eleven-tool lifecycle qualification and release/source convergence
remain required.

These pull requests are reviewable repairs, not evidence that the corresponding
installed release, prospective merge or whole-product acceptance already passed.

## Repository ownership and cleanup

Keep one active implementation per selected component and exact history links
for retired observations. Generated sources must reproduce through their
normal authors. Regenerate identities after edits; never hand-adjust them to
accept stale evidence. Unmerged branches are candidates until their actual
changes and acceptance are integrated.

Whole-product status remains:
`whole_native_delivery_qualified=false`,
`old_stack_can_be_removed=false`, and `production_activated=false`.
