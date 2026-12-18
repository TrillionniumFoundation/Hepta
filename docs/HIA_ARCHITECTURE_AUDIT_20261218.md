# HIA architecture audit — 2026-12-18

## Scope

Audited main sources: Hepta `8d2c2a8cbc6f92454ccab160e86574404c23b9a6` and Runtime `9c0ebc58cbd79907a56b9d5c2d1d84141f707a11`. All 3,562 tracked Hepta blobs were checked against their Git identities. The Hepta inventory contained 796 branch heads; inventory is not a claim that each historical branch received line-by-line semantic verification.

Development frontiers were separately reviewed at Hepta `531ca6484d2ea6665ee0ba464b51701f1574e20c` (105 commits, 196 paths ahead) and Runtime `c8f874c3ed1f1dbbd9978ce5e3273f8a2ef49443` (47 commits, 178 paths ahead). Installed service identities are independent.

## Conclusions

HIA is an independent typed abstract assembly language with structured Core, explicit type/effect/resource semantics and real direct machine-code producers. Bounded selfhosting of its compiler and backend owners is demonstrated. Whole-product native ownership, full-language soundness, universal performance dominance and all-device execution are not established.

The correct architecture keeps contextual agent/NDU proposals outside the trusted checker: admit Core, realize an explicit target plan, validate the final artifact, bind the actual execution bytes, then measure outcomes. Calling the producer an assembler does not remove its lowering and ABI responsibilities.

## Selfhosting

The classic compiler has 126 functions, 1,515 blocks and 8,141 operations. The 8,192-operation bound is per image. A linked example has 140 reachable functions and 10,296 operations. Complete backend owners span sixteen modules, 172 functions, 2,424 blocks and 12,058 operations.

The exact-main [Core CI](https://github.com/TrillionniumFoundation/Hepta/actions/runs/50199654517) records successful original and modified-source cold generation, current-source workspace rebuilding, 124 native calls for three owner generations and 92 G3 behavior entries. A fixed point establishes a build relation, not compiler soundness. See [CURRENT](CURRENT.md).

The 531 frontier adds initialized keyword producer v2, complete primitive and finite scalar-record source APIs, recursive/boolean owner generation, installed-ledger work and HCL1 loan modules. Source API availability and ordinary installed MCP selection remain distinct. The main finite Typed workspace Agent route already exists; complete compiler ingress needs its own installed acceptance.

## Contextual agent interface

The default catalog has twelve tools: hia_describe, hia_artifact, hia_read, hia_context, hia_inspect, hia_candidate, hia_verify, hia_emit, hia_evaluate, hia_adopt, hia_rollback and hia_slot_status. An explicitly selected frozen c703 profile retains eleven.

Begin with the actual installed grammar/schema, operation/effect rules, capacities, target ABI, compiler identities and proof scope. Precise context and accepted examples can teach a new language without changing model weights. Source, catalog, worker, compiler, target and loaded-artifact identities serve different purposes.

[Machine plans](../hepta/hia_machine_plan.py) expose block/function order, restricted register choices, immediate forms, alignment and conditional moves with checked lifetimes. Checking legality is not profitability search. Preserve portable Core separately from target-specific implementation plans.

## NDU and optimization

A useful lifetime decision criterion is that expected execution benefit exceeds proposal, proof, build, measurement and adoption costs plus explicit uncertainty. An illustrative fixed-reuse rule is `N * (incumbent_time - candidate_time) > search + proof + build + measurement + adoption`. This is proposed accounting, not a new theorem for stochastic NDU.

NDU can choose which region to optimize, what information to acquire, when to reuse or stop, and where to execute. If the candidate pool and scalar costs are identical, an expensive call returning the same minimum adds no decision information.

Retained source-bound results matter: [64 same-pool pairs](HIA_NDU_SCALAR_CONTROL_RESULTS_20261108.md) selected identical candidates, with NDU slower in every pair; complete-call totals were 4.460608 ms ordinary and 938.923222 ms NDU. [Two macro campaigns](HIA_AGENT_MACRO_CAMPAIGN_RESULTS_20261107.md) changed the sign of the difference against the strongest control. [Persistent ranking](HIA_NDU_PERSISTENT_RANKING.md) improved its prepared path but still lost to the ordinary controller in all 24 registered pairs. These are historical observations, not measurements of this audit's changes.

Direct emission alone does not establish global optimality. The ordinary x86 encoder uses stack slots unless a checked plan assigns registers. Contextual agents may gain from specialization, data layout and eliminating avoidable work, but must preserve semantics and pay their complete cost. Compare held-out workloads with tuned Rust/C++ controls and declared latency/size/energy objectives. [LLVM vectorization](https://llvm.org/docs/Vectorizers.html) illustrates a concrete baseline capability. Identical attainable instruction sequences and conflicting objectives make strict universal superiority an unsuitable acceptance condition.

## Assurance and target portability

The repository has seven top-level Lean models and five selected-source Lean files. The exact-main [Formal run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/50199654521) and [selected run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/50199654697) succeeded. Counts such as 114 top-level outputs and selected 28/96 outputs include shared proof dependencies; they are not independent safety properties to add together.

An initial log parser missed two selected-originals frames because of line-leading UTF-8 BOMs. Correcting that framing recovered all 379 frames; the 4,652,073-byte payload and all 96 original files matched their declared hashes. The earlier retrieval diagnosis is superseded. This recovery does not expand the proof scope.

The executable checker covers more syntax than those selected mathematical models. Full correspondence between actual checker transitions and mathematical capability/memory rules remains open. Whole-language, complete backend and checker-implementation soundness are not established. Selfhosting and soundness are different obligations.

x86 supplied-artifact checks cover explicit finite domains, selected word memory and scalar-call DAGs; a Linux path also binds actual loaded bytes. Main ARM checks cover scalar objects. Frontier 531 adds static ET_EXEC and restricted Android PIE final-file function binding plus fresh SMT. Its [Formal run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/50220610638) passed, including the new PIE case. Complete startup/caller/loader behavior, physical mapped bytes/permissions and phone execution remain outside that result.

Strong assurance must name its property, language domain, ABI, memory model, OS/hardware assumptions and foreign-code boundary. An independent artifact checker can reduce trust in a producer; it cannot remove every environmental assumption. See the explicit boundaries in [CompCert](https://compcert.org/man/manual001.html), [seL4](https://www.sel4.systems/Verification/assumptions.html) and [RustBelt](https://plv.mpi-sws.org/rustbelt/popl18/).

The same scalar Core already generates x86-64 ELF, generic AArch64 ELF, macOS ARM64 Mach-O and Android ARM64 ELF objects through discovered interfaces. This is genuine portable semantics, but not execution on four devices. Complete portability also needs ABI/data layout, atomics/memory ordering, allocation/OS effects, loading, installation and lifecycle semantics. Complete ARM selfhosting, Windows and GPU/NPU execution remain independent implementation and qualification domains.

## Syntax priorities and remaining work

A broad syntax redesign is not the first blocker. Preserve the working assembly grammar and versioned Core, then improve canonical installed language descriptors, stable module/import/export contracts, explicit target/ABI declarations, concise resource/returned-loan syntax and source-mapped diagnostics. Keep optimization plans separate from portable semantics. Add syntax for loop/call invariants only with implemented proof obligations. Review the frontier's keyword/resource-return work before inventing competing spelling layers.

| Priority | Deliverable | Acceptance |
| --- | --- | --- |
| P0 | Consistent catalog/examples/status | Shipped examples bind the default catalog; tool counts, target/artifact distinctions and exact-source evidence agree. |
| P0 | Main/frontier integration | Preserve unique changes; qualify the selected combined source; retain incomplete and failed observations. |
| P1 | Complete compiler through installed MCP | Rebuilt current-source owners, explicit selection, artifact binding and normal end-to-end agent use. |
| P1 | Native request/state/transport | Durable journal/slots, unknown-outcome recovery, restart, upgrade and rollback with every remaining owner replaced and qualified. |
| P1 | Checker/model correspondence | Real accepted Core/native transitions imply the mathematical resource invariants; call/loop extensions retain explicit assumptions. |
| P1 | ARM executable delivery | Final-file validation, loaded-byte/permission binding, ABI and same-source Mac/Android execution with proper lifecycle. |
| P2 | Profitable optimization | Held-out workloads versus strong ordinary and Rust/C++ controls, charging all search/proof/build/measurement costs. |
| P2 | Wider devices | Windows and GPU/NPU/OS adapters with their own semantics and native acceptance. |

The Runtime frontier already contains substantial native SDK/input/output/slot work, including a 415-native-call development combination. Its retained hosted-worker qualification nevertheless reports a sealed-worker launch failure, no completed cases and whole-stack closure false. These are different layers of evidence.

This audit produced [Hepta status corrections](https://github.com/TrillionniumFoundation/Hepta/commit/c9761e1644270095822cd2fccfb1b78dfc505b4f) and [Runtime catalog/config corrections](https://github.com/TrillionniumFoundation/hepta-runtime/commit/85d2d7347d953fddc0fa287110a31780a69fc857). The new catalog check identified six stale examples before the fix; the full offline catalog suite then passed 17/17. Seven normal backend/assembly checks, six model-data checks and the 1,216-source-file support contract passed locally. The selected-originals framing diagnosis in the first Hepta documentation commit is corrected above and in the accompanying formal documentation. New exact-commit CI and installed-device qualification retain separate status; these local checks do not claim those gates passed.
