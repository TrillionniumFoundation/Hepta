# Toolchain ownership at the 7877bdf source tree

This inventory describes tested source
`7877bdf2e758e5f7568c845be7b977965db043d5`, tree
`1b14cee0b0f2adad12a5f58c7d935f5ea7b3a085`. The published repair
`f1c8a3b5039e19fa4daadcca2c67a5fb19e4ad56` has that same tree and
the same parent, `11ce24d78c5e75c00005b2ce5b2dc01227f2f5fc`.
The original observations keep their actual 7877bdf identity. A later evidence
commit is not itself a new compiler or installation qualification.

The [M3 evidence](evidence/hia-native-7877bdf/README.md) separates fresh cold
replay, M0-to-M3 construction, private installation, native Core/JSON admission,
ordinary Worker observations and reconstruction of the stdio Agent. These are
different boundaries. Three equal compiler generations alone do not establish
that every delivered tool, state owner or remote service is implemented in HIA.

## Product and construction owners that remain hosted

The entry points below are present in this exact source tree. The listed
qualification exercises the stated route; it does not authorize replacing
the product default or silently extending that route's domain.

| Component and current entry | HIA implementation already available | Remaining host responsibility and closure requirement |
| --- | --- | --- |
| Ordinary CLI: [`hepta/cli.py`](../hepta/cli.py), `hia_main` and `_reference_hia_main`; selected [`NativeCli` / `CliSession`](../hepta/hia_cli_native.py) | An explicitly pinned HIA continuation owns argument control, sequencing, read budgets, report transitions and exit selection. | Without `HEPTA_HIA_CLI_MANIFEST`, the ordinary CLI is Python. Even the selected continuation invokes named foreign semantic, filesystem and report owners. Closing this component requires a delivery entry that runs the required commands with those product effects owned by the replacement, plus the original CLI and recovery controls. See [CLI control recovery](HIA_NATIVE_CLI_CONTROL_RECOVERY_20261111.md). |
| Default machine backend: [`hia_core_api.build_core`](../hepta/hia_core_api.py), [`hia_program_native.emit_program_machine`](../hepta/hia_program_native.py), [`HIAAgentService._compile`](../hepta/hia_agent_service.py) | Direct machine code exists; explicitly selected HIA encoding, lowering, object and module producers replace bounded stages. | The default `native` route invokes Python emitters. The default Agent shared-library path explicitly selects `ld`; the ordinary CLI passes the configured native linker. Object emission itself need not invoke a linker. Keep the selected encoder caller/release gates, but do not infer that all default emission and shared-library construction have migrated. |
| Explicit ordinary selfhost build: [`hia_program_selfhost.build_program_selfhost`](../hepta/hia_program_selfhost.py) | The selected HIA frontend/compiler produces the complete ELF object without the Python machine emitter, host assembler or external linker. | Python still admits public Core, transports canonical JSON, captures the exact compiler, owns sealed execution and deadlines, inspects the object and publishes it. The original `SelfhostBuildSourceTests` and `SelfhostBuildNativeTests` cover this route. [Its receipt](HIA_PROGRAM_SELFHOST_BUILD.md) explicitly leaves whole-native delivery and production activation false. |
| M3 Core admission: [`ModuleV9GenerationCoreProducer`](../hepta/hia_module_compiler_v9_generation_core_producer.py) and its selected installation | The actual installed M3 compiler constructs the complete primitive-Core admission image. Original controlled interruption, recovery, guarded native calls and ordinary Worker cases are separate observations. | Python retains strict external decoding, snapshots, normalization, `VerifiedProgram` custody, allocation, process ownership, publication and the Worker journal. [The Core composition contract](HIA_M3_NATIVE_CORE_COMPOSITION.md) limits this replacement to its admitted primitive-Core domain. |
| M3 JSON/Core admission: [`ModuleV9GenerationJsonProducer`](../hepta/hia_module_compiler_v9_generation_json_producer.py), `scope`, `check_raw_core_intake` and `check_receipt` | M3 constructs the private decoder and canonicalizer. A successful raw Core-JSON intake binds three decoder completions, one canonicalizer completion and one Core completion. | RPC and metadata JSON, public dict snapshots, foreign integer/object materialization, structure limits, composite expansion, `VerifiedProgram`, scratch, process control, publication and journal ownership remain Python. [The JSON/Core contract](HIA_M3_NATIVE_JSON_CORE_COMPOSITION.md) is an explicit artifact-admission profile, not a selfhosted Worker. |
| Worker entry and tool service: [`hia_agent_worker.main`, `_run`, `_reference_run`](../hepta/hia_agent_worker.py), [`HIAAgentService.call`](../hepta/hia_agent_service.py) | Explicit request/report, wire, identity, budget and helper owners are selectable. The M3 profiles use actual HIA compilation and preserve their original object-only authority. | The ordinary Worker entry is a Python module; Python selects producers, coordinates service calls and retains foreign effects. Selected images do not replace the entire Worker process. Closing this component requires a separately installed native Worker subject and its original installation/descriptor/launcher receipts, then the original invocation, refusal, replay, cancellation and recovery checks on that subject. |
| Durable state: [`AgentStore.__init__`, `transaction`, `put`](../hepta/hia_agent_store.py) | HIA Store engines, journal protocols, lease policy and transactions have retained private experiments, including [the current Agent fixture](../experiments/hia_store_current/README.md) and [managed ownership](../experiments/hia_store_owners/README.md). | The product constructor still opens `state.sqlite3` through Python `sqlite3.connect`, enables WAL and manages transactions. The current native Store fixture substitutes a constructor; it is not a product selector, database migration or service deployment. Its v4 Worker bundle does not attest to the extra fixture. A selectable durable owner needs the actual state schema, transaction and lease semantics, migration, crash and concurrency acceptance before SQLite can be removed. |
| Source authors, package builders and installation: [`qualify_hia_mcp_author_closure.py`](../tools/qualify_hia_mcp_author_closure.py), [`qualify_hia_m3_chain.py`](../tools/qualify_hia_m3_chain.py), the [v9 builders](../experiments/hia_compiler_modules_v9_generations/) | HIA source builders, packers, manifest writers, installers and selectors reproduce specific retained products; M3 installation binds the actual 175-call predecessor chain and fresh construction. | Python currently admits and snapshots source, orchestrates many original build commands, verifies exact products and performs publication. A generated source inventory and byte-identical products do not establish that the complete build and release driver runs without Python. Preserve each builder's original admission and publication gates when changing its owner. |

## Rust transport is a separate owner

For the paired `hepta-runtime` source, `src/mcp/hia_provider.rs` distinguishes
the Python-hosted `HiaWorkerProfile` from a selected native Worker. The ordinary
profile has `python_executable`, constructs the fixed
`-B -E -s -m hepta.hia_agent_worker` arguments and gives that executable to the
Rust durable process owner. `execute_legacy` preserves the observe-before-start
logic and original operation key. `execute_selected` is the distinct native
installation/ledger path; an explicit module-compiler profile does not select
it automatically.

The Rust adapter still owns MCP negotiation, caller authorization, durable job
identity, SSH routing, cancellation and terminal-report checks. The Hepta
[Worker entry contract](../hepta/hia_agent_worker.py) states this boundary.
Real controller-to-Worker SSH acceptance proves the tested transport and
lifecycle. It does not turn the Rust controller or the Python Worker into HIA.
The independent cross-host lifecycle observer retains
`whole_worker_native=false` for these ordinary profiles, and the M3 JSON/Core
profile remains object-only.

Closing the native service route therefore needs two independently installed
native Worker subjects bound to the current catalog and actual install receipts,
followed by discovery, execution, fail/timeout/cancel, replay, controller
restart, in-flight unknown preservation and selection/rollback checks. The
ordinary Python-hosted route and the selected native route keep distinct
evidence. No live service change follows from these private qualifications.

## C, system tools and independent checkers

The following boundaries distinguish product dependencies from independent
acceptance tools.

| Boundary | Actual dependency | Effect on the claim |
| --- | --- | --- |
| Initial cold seed | [`qualify_hia_selfhost.build_seed`](../tools/qualify_hia_selfhost.py) uses the hosted seed path. [`replay_hia_selfhost_cold.cold_replay`](../tools/replay_hia_selfhost_cold.py) explicitly records CPython and its standard library, GNU `ld`, `libc`, the kernel and hardware as shared host dependencies. | The source-only cold run removes inherited compiler images and caches. It is not a bootstrap from text without a trusted foreign seed/runtime. The accepted B1/B2/B3 successors are actual HIA products. |
| Ordinary service runtime and shared builds | CPython's native runtime and its SQLite binding remain on the ordinary Worker route. The default Agent shared build selects GNU `ld`; ELF loading and low-level process operations use the platform facilities. | A local HIA compiler fixed point does not remove these dependencies from the delivered service. Linker use must be stated per route, not attributed to the direct object-only emitter. |
| M3-to-Agent native reconstruction | The [standalone driver](../experiments/hia_m3_agent/standalone.sh) coordinates HIA compilers, framing, packers, the stdio Agent and private release tools using Bash and ordinary file utilities. The [original observer](../experiments/hia_m3_agent/qualify.py) traces the complete native child tree. | No Python interpreter, C/Rust compiler or external linker may run inside that native reconstruction tree. Bash and file transport remain. The outer Python observer and independent release checker remain separate from the generated Agent. This is a private stdio Agent/release result, not an installed remote Worker or full product lifecycle. |
| Acceptance oracles | Python checks original source custody and receipts, compares the independent references, reconciles process cleanup and runs the public audits. Selected proof/release gates also use their established independent solver and schema dependencies. | These checkers are retained verification tools. Their presence alone does not mean an HIA-produced executable calls Python, but neither can their successful output substitute for migrating an actual hosted product owner. |

## Closure accounting

The exact-source M3 records close the construction and local composition
acceptance gates they name. They do not close the ordinary CLI, default
backend, Worker/Store, Rust transport or complete installed-service migration.
The replacement owner of each row above needs both implementation and original
consumer acceptance; deleting a host import, changing a success label or
replaying a recorded receipt supplies neither.

The remaining device and workload gates are also independent: complete
multiarchitecture compiler/application installation, device restart/upgrade
and rollback, and large real-workload comparisons against Rust and C++ need
their own declared workloads, environments and actual executions. Historical
ARM64/Android component trials are retained evidence for their stated domains.
