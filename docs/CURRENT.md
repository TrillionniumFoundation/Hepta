# HIA: current implementation and acceptance

As of **2026-12-10, America/New_York**. See the [detailed architecture audit](HIA_ARCHITECTURE_AUDIT_20261210.md) and [evidence index](evidence/hia-architecture-audit-20261210/README.md).

**HIA has an independent typed Core, direct machine-code generation and a real, bounded self-hosting compiler. Whole-language self-hosting, whole-product native delivery, universal safety, a general Rust/C++ performance advantage, and one qualified release for every device are not established.**

## Source identities

| Scope | Exact source | Meaning |
| --- | --- | --- |
| Hepta main at audit start | `421c2ca28c664cedc14fe3b840bedaa29f9d47c8` | Linux x86-64 direct backend; v92p contract |
| Public Core API fix adopted here | `7b6a04be83d244dab9987259cc1d0cf942844175` | Existing four-file selfhost fix, independently tested and cold-replayed |
| Runtime main at audit start | `4cecfc3a5d3e1ab227b663751a3057ee30cdd10a` | Hosted eleven-tool integration |
| Runtime catalog fix | [PR #441](https://github.com/TrillionniumFoundation/hepta-runtime/pull/441), `7f89155adb92a87af0d1c24627cdc51f0a4f47f7` | Refuse incomplete paginated capture; frozen protocol unchanged |
| Later whole-native candidate | `804a7b3e9596085d98e78e2fea4a2865d0267175` | Separate branch; six observed workflows failed |

Main inventory: 2,888 tracked files, 181 `.hepta` files, 188 production Python modules. Generated line counts do not measure semantic completion. All Python modules parsed; three `_module` imports are intentional bytecode templates. The former v75 index and historical evidence remain at the [immutable pre-audit version](https://github.com/TrillionniumFoundation/Hepta/blob/421c2ca28c664cedc14fe3b840bedaa29f9d47c8/docs/CURRENT.md).

## Implemented boundaries

| Area | Actual capability | Remaining boundary |
| --- | --- | --- |
| Language | Typed SSA/CFG, ownership, borrowing, effects | Not one hardware instruction per HIA operation; implementation soundness incomplete |
| Direct backend | x86-64 encoding and ELF writing, without LLVM/external assembler | GNU ld for shared output; ABI/runtime/loader assumptions |
| Selfhost | Native scanner/parser/checker/emitter and source mutation fixed points | Bounded profile, trusted seed; incomplete whole service/targets |
| Public API | Explicit selfhost backend and manifest/hash pins | Native default; selfhost object-only Linux x86-64, no fallback |
| Agent | Eleven discover/read/build/proof/evaluation/lifecycle tools | Installed route hosted; whole-native worker held |
| Formal | Seven Lean models; scoped final-byte refinement and loaded binding | Full checker/ISA/ABI/concurrency/FFI proof open |
| Optimization | Explicit machine plans and advisory NDU macro control | No demonstrated general Rust/C++ advantage |
| Platforms | Direct x86 main; real separate AArch64/Android/Darwin experiments | Divergent sources; no common qualified release |

## Exact-source observations

| Campaign | Source | Result |
| --- | --- | --- |
| Native backend | `421c2ca` | 92/92, zero skips |
| Selfhost source/contract/deadline | `421c2ca` | 55/55, zero skips |
| Public API and installation | `7b6a04b` | 41/41, zero skips |
| Baseline cold | `421c2ca` | 11/11 outer, 5,049/5,049 nested, 150.896 seconds |
| Matching-source API cold | `7b6a04b` | 11/11 outer, 5,049/5,049 nested, 131.736 seconds |
| Lean models | `421c2ca` | 114 kernel theorem checks |
| Verifier gate | `421c2ca` | 143/143, zero skips |
| Agent machine validation/snapshots | `421c2ca` | 24/24, zero skips |
| Structure/composite/inventory | `421c2ca` | 47/47; command/observation retained, no separate raw log |

Campaigns overlap; do not sum them as distinct tests. Both cold runs retained **180 seconds + 3 seconds cleanup**, completed 38 phases, confirmed cleanup, and established `B1=B2=B3` and `M1 != M2=M3 != B3`. Later documentation commits are not the executed source. The v92p contract contains 924 sources plus itself as the 925th custody member. Compiler use is 125/128 functions, 1,470/1,536 blocks and 8,136/8,192 operations.

The [installed hosted MCP smoke](evidence/hia-architecture-audit-20261210/installed-mcp-smoke.json) discovered an identity example, emitted direct ELF, proved scoped actual-byte refinement and observed native `identity(23)=23`. No adoption or optimization claim. Worker/backend/catalog hashes identify that installation; its Git commit was not inferred. A first 60-second context expired and remains failed; a separate 600-second context completed. An auxiliary proof-detail read remained unknown under its original identity.

## Remaining product acceptance

1. Migrate the later candidate's source closure: 58 retired resources remain referenced; two authority inputs are absent from the retained contract. Preserve historical closure and generate new contracts through the admitted producer.
2. Repair composite error generators, regenerate current schemas, and complete CLI/caller-manifest successor relations without replacing old expected pins.
3. Qualify [draft PR #1241](https://github.com/TrillionniumFoundation/Hepta/pull/1241): generator registration and the 240-byte producer / stale 224-byte consumer repair. Its original source tests passed; on 804a7b3e, two Context test bodies are blocked by retired-resource initialization while generator consistency passes. Positive source tests do not qualify a new native worker or uniquely explain the generic exit status.
4. Freeze inputs, then run construction, matching-source cold, complete retained regression and installed runtime/worker lifecycle. Latest cold-build exits 65/74 and the Context HOLD remain blockers; green ARM reference CI does not replace them.
5. Integrate exact AArch64/Darwin components under common source, keeping target ABI/object/runtime/signing/install/recovery gates. Android compact target self-bootstrap updates the old image-size blocker, not complete common-product qualification.
6. Extend proved subsets and measure task-level optimization against strong same-budget ordinary, Rust and C++ controls, including all search/proof costs.

## Repository ownership and cleanup

Python service, SQLite/WAL state, journals, execution-budget owners, proof admission, resident runtime, generation leases and release lifecycle remain dependencies until replacements pass the same callers and effects. Retirement follows consumer migration and source-specific qualification. File counts, deletion or hash updates do not prove closure. Historical failures, unknown outcomes, original deadlines and acceptance boundaries remain intact. This index grants no production activation.
