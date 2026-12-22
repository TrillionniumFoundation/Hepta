# HIA: current implementation and acceptance

## Integrated source and remaining migration — 2026-12-22

The current integration joins the complete module-compiler development with the
v9 language and twelve-tool Runtime adapter. The repository contains a working
direct machine-code language and bounded HIA selfhosting. Whole-product HIA
ownership remains an active migration.

The current acceptance surface now exposes `hia-checked-release-v1` through
ordinary discovery and objective artifacts. It requires Core admission, exact
baseline equivalence and independent final-byte refinement under an installed
checked execution owner; adoption retains the original proof, process and
loaded-byte observations. See [bounded checked release](HIA_CHECKED_RELEASE.md).
The v2 qualification client separately exercises all twelve tools with explicit
`hia-asm.v2` source, including rollback and the keyed slot snapshot.

Source-contract recovery was published in
[`10a5caa`](https://github.com/TrillionniumFoundation/Hepta/commit/10a5caa6190cdc7022d2d337bbb3ef03f2027004).
Its independent local source-only cold run passed source admission but reached
the unchanged 180-second deadline under CPython 3.13.5 before completing all
phases. The generated B/M images from that incomplete run are not qualified
seeds. Current source, native, cold and joint MCP outcomes remain separate gates.

The default JSON preflight now avoids repeated object-field scan states. A local
CPython 3.12.16 A/B/B/A diagnostic of the complete exports reference measured
about 15% lower mean process CPU time. Both versions retained 403 full Core
verifications, all 281 scalar calls, 27 refusals and 28 compiler-word cases, with
identical complete 520,109-byte JSON output. No verifier authority or owner
budget changed; this diagnostic does not establish a cold or MCP pass.

| Layer | Implemented and observed | Remaining acceptance |
| --- | --- | --- |
| Core and direct backends | Typed assembly/Core, explicit effects and resource rules, direct x86-64 ELF emission, and separately declared ARM64 object profiles | Complete target-specific calling, resource, OS and device semantics |
| Native compiler | Bounded classic/keyword compiler sources; retained original and modified-source self-generation histories; complete modular backend owners; explicit current-v9 module compiler and native-Core composition selectors in the ordinary worker | Final-source cold, worker and Rust MCP/SSH qualification of the explicit development installations; broader compiler/target domains and retirement of host admission/custody duties |
| Explicit module workspace | Caller-supplied Typed modules; HIA graph/frontend/object/linker chain; complete Core admission and native-output publication bindings; complete-pipeline source objects through API, CLI and Agent selection | General complete-compiler workspace ingress, automatic partitioning and retirement of host admission/custody duties; the complete-pipeline source selector currently frames one closed primitive-v8 module |
| Agent service | Current source catalog has twelve tools including coherent slot status; selected native journal, ledger, helper and byte-proof paths | Complete HIA request service, durable storage, transport and deployment ownership |
| Runtime | Current Rust adapter, native helper contracts, exact Hepta pairing, launch-unknown preservation and dynamic descriptor preparation | Replacement of remaining Rust/Python owners and current installation/restart/upgrade qualification |

### Integrated histories

Hepta main `dc7c2d68440cc030426054e19665b6f20a85290a` preserves both the
`8e31166` main history and `ac535570` module/install/worker/workspace history.
Its tree is identical to `ac535570`'s `4d61e95c141b8bfe27dc668a64954e0be8e26a41`.
The latter's [Core source/native run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/50136235766)
and [formal/final-byte run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/50136235751)
completed successfully. Their original source identities and environments remain
part of those results.

Runtime main `2df89bbe46897e5de35e67a1c95d46047f260afc` merges
[#476](https://github.com/TrillionniumFoundation/hepta-runtime/pull/476), retaining
current main research and the v9/twelve-tool adapter. The exact `07dcd4f3` head
passed [complete Runtime CI](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/50129375681),
[Audited](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/50129375830),
[Common](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/50129375677),
[helper-contract](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/50129375644)
and [hygiene](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/50129375622)
workflows before integration. This is source integration; installed services have
their own retained versions.

The later exact Hepta main `8d2c2a8cbc6f92454ccab160e86574404c23b9a6`
passed [Core source/native CI](https://github.com/TrillionniumFoundation/Hepta/actions/runs/50199654517)
and [formal/final-byte CI](https://github.com/TrillionniumFoundation/Hepta/actions/runs/50199654521).
The Core native job `154817467945` records the actual cold replay, source-matched
workspace-owner reconstruction, all three modular-owner generations and G3
behavior. These observations qualify their declared source/profile and CI
environment; they do not qualify a later source tree or activate an installed
service.

### Compiler capacity and actual module behavior

The current classic and keyword semantic sources both declare primitive Core
v9. Actual assembly and whole-Core admission give the following counts:

| Source | Functions | Blocks | Operations | Source bytes |
| --- | ---: | ---: | ---: | ---: |
| `examples/hia_bootstrap/selfhost.hepta` | 126 | 1,520 | 8,057 | 468,872 |
| `examples/hia_bootstrap/selfhost_keyword_core.hepta` | 126 | 1,509 | 7,615 | 452,203 |
| Per-image limit | 128 | 1,536 | 8,192 | 1,048,576 |

The classic source therefore has room for two functions, sixteen blocks and
135 operations. The keyword semantic source has room for two functions,
twenty-seven blocks and 577 operations; its initializer and packer remain
separate images. These are parsed source counts, not native-execution or
compiler-correctness results. The older module experiments below retain their
own original source counts and identities.

The [complete v5 compiler](../experiments/hia_compiler_modules_v5/README.md)
retains all 126 original function bodies across four modules and reproduces the
graph, frontend, object producer and linker. The
[scale experiment](../experiments/hia_compiler_modules_v5/SCALE_140.md) separately
executes a program with 140 reachable functions and 10,296 operations.
These completed observations supersede the older ten-function v4 closure as the
largest demonstrated module scope.

The separate [complete-owner modular reproduction](../experiments/hia_compiler_owners_modular/README.md)
partitions all four backend owners into sixteen modules: 172 functions, 2,424
blocks and 12,058 operations. The exact-main CI job above rebuilt G1, G2 and G3
through their own module graphs in 124 native calls. Each owner's linked payload
and ELF bytes were equal across all three generations; G1 and G2 actually
compiled their successors. The following behavior phase executed all four G3
owners in 92 entries, with 86 normal returns and six expected checked-arithmetic
traps. It also retained the four-module and 140-function output comparisons.
The complete-owner object producer is the separately versioned
`object_complete_ops.hepta`; it adds the required u32 widening and checked u64
division/remainder while preserving the original v5 producer and ordinary
profile. Host partitioning, whole-Core admission, process ownership and ELF/ABI
inspection remain explicit dependencies. The modular reports retain their own
development scope and do not inherit a whole-product qualification from the
separate cold pass.

The [explicit workspace](../experiments/hia_compiler_modules_v5_workspace/README.md)
accepts user-supplied module boundaries. Its new
[publication observations](../experiments/hia_compiler_modules_v5_workspace/OBSERVATIONS.md)
record five owned attempts at `a09fdd3944f9049208c34a5dbe02e8f1eeae8a42`:
a four-function workspace and a 140-function/10,296-operation workspace compile;
missing SSA, private imports and exclusive-resource aliasing reject. The batch
contains 23 actual HIA owner calls and zero target execution. Each attempt keeps
the original 20-second owner, 10-second CPU and 3-second cleanup bounds.

Every retained graph result, frontend packet, object and linked payload is now
compared with its original guarded native output. The parent reconstructs the
actual graph/Core binding and checks each next-stage input. Fourteen protocol
controls and eight publication controls accompany the real runs. The prior
consistent-hash target-byte substitution is retained as a failing old-check
counterexample. Compile-only acceptance and executed-target acceptance remain
distinct states.

The existing [Typed workspace Agent profile](HIA_AGENT_TYPED_WORKSPACE_ELF_V1.md)
already accepts `core-workspace-json.v1` under an explicit three-owner operator
selection and produces an unexecuted ELF through the ordinary service/worker.
Its installed API and worker paths are exercised in the exact-main CI job.
This finite scalar-module profile is distinct from the complete v5 compiler
workspace: it requires a zero-argument scalar public entry and enables neither
evaluation/adoption/slot use nor a final-machine proof.

### Current explicit compiler entry points

The ordinary `build_core` API and hosted `hia build` command expose six backend
selections through the [live language registry](HIA_LANGUAGE_REGISTRY.md).
The existing `selfhost` selection accepts classic v1 or explicitly selected
keyword-module v2 manifests for bounded primitive-v8/v9 ELF objects. The
[complete-pipeline source object](HIA_COMPLETE_PIPELINE_SOURCE_OBJECT_V1.md)
selection uses the four native graph/frontend/object/linker stages. It accepts
one closed primitive-v8 Core module with scalar exports and publishes an
unexecuted object and its original workspace receipt. The separately configured
[complete-pipeline Agent source route](HIA_COMPLETE_PIPELINE_AGENT_SOURCE_V1.md)
uses the same public object API through the existing twelve tools and a closed
six-field administrator selection. This source-export route does not expose
user module partitioning or grant evaluation, adoption, rollback or slot use.

The ordinary worker implements three explicit
[current-v9 module compiler development selections](../experiments/hia_compiler_modules_v9_worker/README.md):

| Worker profile | Compiler and admission owners |
| --- | --- |
| `module-built-classic-v9-object-development-v1` | Four HIA owners construct the complete current compiler from the current M0 installation. |
| `module-built-classic-v9-native-core-object-development-v1` | The same compiler installation is paired with the HIA whole primitive-Core admission owner. |
| `module-built-classic-v9-generational-object-development-v1` | The installed M3 compiler comes from the original current-source M0→M3 generation chain and a separate atomic installation. |

The [M3 installation](../experiments/hia_compiler_modules_v9_generations/README.md)
binds its original baseline, all 19 generation records and 175 native calls,
then separately observes the installation's 16 native calls and owned-process
completion. Its ordinary Worker selection accepts the published
`installation-files/module-generation-manifest.json` and exact digest.
Interrupted installation and fresh recovery have separate retained outcomes.
The original MCP observer has an explicit M3 branch that checks the complete
selected lineage and rejects mixed producer/helper/execution selections.

All three profiles keep the complete 126-function compiler as an
object-production subject with its eight existing scalar exports; an explicit
borrowed `f0` export is refused. The existing native-Core profile pairs its own
original helper; an M3 native-Core composition requires a separate construction
and selection. Each installed profile requires completed Worker and Rust
MCP/SSH evidence for its exact final source pair. A source selector, old package
or baseline cold report does not supply that evidence.

The native-Core composition retains hosted decoding, bounded snapshots,
normalization, `VerifiedProgram` custody, scratch allocation, process ownership,
publication and the worker journal. General complete-compiler workspace input,
native service ownership and product-wide installation/restart/upgrade remain
separate completion gates.

### Cold startup and source identity

Cold acceptance remains **180 seconds plus 3 seconds cleanup**, with a fresh
source export, no inherited compiler images, complete B/M generation chains,
independent references and every declared qualification phase. The current
loader preflight checks actual memfd sealing and procfd readback before costly
reference or seed work; it maps and executes no candidate code.

At audited main `329f2fa161091262ae6f24bff91256a66047e4f5`, the
[source job](https://github.com/TrillionniumFoundation/Hepta/actions/runs/50969160990/job/157350020374)
failed on language-registry drift, and the
[native job](https://github.com/TrillionniumFoundation/Hepta/actions/runs/50969160990/job/157350020951)
failed at the initial cold source-authority check. The checked-in support
inventory retained the previous `hia_safe_core.py` digest and omitted the new
`hia_safe_core_partitions.py` member. The cold failure preceded B0 and any native
self-generation. The source repair regenerates the language/MCP projections
first and the complete support identity second, using the original generators
and their unchanged `--check` gates. Restored metadata consistency is admission
to the next qualification, not a recorded cold or installed-service pass.

The `6bff9280` source tree passed 16 targeted host/contract controls and the
Core-only inventory. Its local CPython 3.12.16 cold attempt failed at 180.245
seconds while other compilation work was active. Ten of 38 phases completed;
cleanup completed in 58.7 ms with ECHILD and no remaining direct children.
That failed observation is retained as
`HIA_Cold_Preflight_Failure_20261217.zip` (SHA-256
`d91e7186ae26e7029711a07a6a76fa53dc97592d9cb614e03b60d98029cee980`).
The archive declares its report/log/image subset. Later source trees and host
conditions require their own outcomes; no timeout is accepted as a late pass.

The later exact-main CI job `154817467945`, running CPython 3.14.10 on Linux
x86-64, records `COLD_SELFHOST_REPLAY_PASS` with all 11 outer checks passed.
B1, B2 and B3 share SHA-256
`515c38463d19e40c88f136b70386902d5dfc9b6cc7ca8ddd2f18bee7a702aa3a`;
the changed-source sequence records M1 different from M2 and M2 equal to M3.
The next CI stage rebuilt current-source workspace owners from that cold result
and exercised all five declared workspace cases before modular-owner generation.
This successful observation is independent of the retained CPython 3.12 failure;
neither observation changes the original 180-second plus three-second bounds.
Installed-device restart/upgrade qualification and complete native product
ownership remain open.

### Ownership that still prevents old-stack removal

Ordinary `native` emission is a Python-hosted direct encoder. Explicit
`selfhost` and selected native helpers execute HIA implementations in their
published domains. Python generators, source admission/custody, process control,
SQLite-backed state and Runtime transport still own material product behavior.

Runtime's frozen compact native route registered 39 of its original 136 declared
handlers. These historical Runtime counts describe a broader surface than the
current twelve-tool HIA catalog. The frozen native public HIA service remains
an eleven-tool service; its existing ordinal 12 is resource reading. Replacing
that frozen service with the current twelve-tool interface requires a coordinated
service, SDK, schema, catalog and actual slot-observation owner upgrade. Source
registration alone cannot activate that replacement.

The common Mac/Android scalar fixtures, direct ARM objects and finite native
checks retain their specific target domains. Complete ARM compiler selfhosting,
mobile application lifecycle, Windows and GPU/NPU execution are separate work.

## Completion gates

1. Check the live language projections and complete support identity against the
   final source tree, then qualify the explicit current-v9 module compiler and
   native-Core composition. Preserve their source, profile and generation
   bindings; repeat cold, modular-generation and behavior gates when those
   implementation sources change.
2. Complete the existing ordinary worker and Rust MCP/SSH qualification for the
   exact Hepta/Runtime pair, then extend general complete-compiler workspace
   ingress. Preserve the finite Typed route and the single-module source-object
   route as distinct compile-only profiles. A cold rebuild or object receipt is
   not installed service activation or target execution authority.
3. Complete HIA ownership of Runtime request/state/transport paths, then run
   native slot leases, adoption, rollback and restart recovery end to end.
4. Validate clean installation, upgrade and rollback on every declared device
   profile before removing the replaced owner.
5. Preserve every unique branch change in the selected main history, test the
   integrated behavior, and delete only branches whose exact heads are accounted
   for. Keep concurrent updates protected by explicit expected-head checks.

The contract, source identities and qualifications below are the technical
reference points. Historical CURRENT snapshots remain available in Git history;
this file presents one current state rather than appending competing snapshots.

## Technical references

- [Language and assembly](HIA_AGENT_ASSEMBLY.md)
- [Live language and target registry](HIA_LANGUAGE_REGISTRY.md)
- [Selfhost support and source inventory](HIA_SELFHOST_CORE_SUPPORT.json)
- [Selfhost program construction](HIA_PROGRAM_SELFHOST_BUILD.md)
- [Complete-pipeline source objects](HIA_COMPLETE_PIPELINE_SOURCE_OBJECT_V1.md)
- [Complete-pipeline Agent source selection](HIA_COMPLETE_PIPELINE_AGENT_SOURCE_V1.md)
- [Current-v9 module compiler and native-Core composition](../experiments/hia_compiler_modules_v9_worker/README.md)
- [Agent tool catalog](HIA_AGENT_NATIVE_TOOL_CATALOG.json)
- [Agent runtime contract](HIA_AGENT_NATIVE_RUNTIME_CONTRACT.md)
- [Explicit scalar-call machine-byte checks](HIA_SAFE_CORE_SCALAR_CALLS_V1.md)
- [Formal models](../formal/README.md)
