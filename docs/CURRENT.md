# HIA: current implementation and acceptance

## Joint source and current qualification — 2026-12-22

The current integration retains all seven explicit module-compiler Worker
profiles, the twelve-tool Agent interface, the separate AArch64 layout plan and
the explicit x86-64 v5 scalar register-slot plan. Exact-version dependency
graphs and locked mixed-source packages have distinct schema identities and
API entry points in [the package contract](HIA_MODULE_PACKAGES.md). Neither
package path interprets the other's lock by guessing from its fields.

After changing the language or Agent contract, run:

```sh
make regenerate-contracts PYTHON=python3 HIA_REVIEWED_RUNTIME_CHECKOUT=/path/to/reviewed-runtime
```

The reviewed Runtime checkout must be exactly
`02c390876d4681ddfb90bb9dd6269bbf4e6f6419`; its original catalog checker is
verified before use. The target invokes the original catalog, registry, schema,
journal, slot-result and MCP authors in dependency order, refreshes the complete
author source manifest and SUPPORT, and finishes with the unchanged `make source`
checks. Native and installed-package qualification remain separate gates.

The latest complete local native baseline is Hepta
[`29392daefa5f2d95afc403a82910771b778d4604`](https://github.com/TrillionniumFoundation/Hepta/commit/29392daefa5f2d95afc403a82910771b778d4604),
tree `f0db67661596779fcf859e49917735faa0f91db8`. Its retained outcomes are:

| Exact-baseline gate | Completed observation |
| --- | --- |
| Source-only cold replay | Eleven checks completed in 66.821 seconds within the original 180-second limit. |
| Complete compiler construction | The subject retained 126 functions, 1,520 blocks and 8,057 operations; 11 of the 34 recorded calls used the actual regenerated complete compiler. |
| Seventh-profile installation | Three separate interruption controls and a fresh three-call installation completed; only the completed installation published its outer manifest. |
| Seventh-profile ordinary Worker | All 18 checks passed with 75 owned invocations and 73 request/reply pairs. |
| Original selected native/proof gates | All 90 tests passed with zero skips and unchanged tracked source bytes. |
| macOS arm64 and Android arm64 scalar objects | Each physical target completed the same 11 programs and 868 cases, including actual linked/loaded function-byte and register observations. |

The native-chain index is `native-chain-index-v1/index.json`, SHA-256
`20771d535e1ea9bdea3d2c6583c45ff384d84761f1ba670064b9ce9e0d87f740`.
The selected-gate result is
`original-selected-gates-v1/result.json`, SHA-256
`21f5153eb8148d3d3e374441a937632ee4ac96b11cba2e53d0d605ca9f295422`.
These records retain the original owner budgets and source identity. The
reported elapsed times describe qualification runs, not performance comparisons.

A separate hosted borrowed-buffer qualification is recorded at Hepta
[`3b4cabac42bcbc3560eaa68094760c06ab2dc926`](https://github.com/TrillionniumFoundation/Hepta/commit/3b4cabac42bcbc3560eaa68094760c06ab2dc926).
The same five programs and 23 finite calls completed on both physical macOS
arm64 and Android arm64 targets. Each target ran one observer process containing
those calls. Observations bind the exact source, emitted/linked/loaded function
bytes, complete buffers and canaries, stack pointer and retained registers;
both complete source inventories were unchanged before and after execution.
The calls include checked extent, null, address-overflow and mutable-alias
refusals. Live allocations and concurrency discipline remain caller preconditions.

The [borrowed-byte profile](HIA_ARM64_BORROWED_BYTES_V1.md) is an explicit hosted
API with direct Mach-O/ELF object emission; it is not an installed MCP selector
or an ARM selfhosting claim. The unified physical receipt
`ARM64_BORROWED_DUAL_PHYSICAL_3B4CAB.json` has SHA-256
`f82895c809428fd3391906dbfd575961a4d9db52c4d57a88d8a251281c509891`.
The original macOS summary has SHA-256
`eedd31d69ff900c1996582813ba6987d6a67e9007200675ea6eb02c4060a925c`;
the original Android summary has SHA-256
`cead687f3765478032847d91bd82f9b5dcc96655d022badc58eb9da5af77765c`.
These outcomes belong to `3b4cabac`; the integrated source requires fresh
qualification under its own identity.

Runtime
[`46f189be4924a35e783d878195f05c68e3d08aba`](https://github.com/TrillionniumFoundation/hepta-runtime/commit/46f189be4924a35e783d878195f05c68e3d08aba)
selects that exact baseline. Its 51 original source commands completed 1,552
tests with zero skips. The actual locked release build and independent
134-member package acceptance passed. The packaged Rust service then completed
all 18 default twelve-tool MCP checks, including v2 assembly, native slot
status, replay and restart. The seventh-profile Rust MCP/SSH/restart gate
completed all 26 checks, including both complete original subjects, three native
JSON/Core owners, controller restart and fresh-Worker replay. Both MCP runs used
`existing-dev-ssh-v1`; the GitHub disposable environment and production activation
retain their separate gates. The pair index is
`mcp-pair-29392-46f-index-v1/index.json`, SHA-256
`bb5b0a083dc43fae48a05e6f997d9161a9dd0138ad76e3f8c3979e4d47e1278d`.

The Agent campaign capture fix at Hepta
[`44153d4485077d4c6e102d2592ddb6d7db5bc6f2`](https://github.com/TrillionniumFoundation/Hepta/commit/44153d4485077d4c6e102d2592ddb6d7db5bc6f2)
separates JSON Schema property maps from issued artifact references and checks
complete reference identity before deduplicating successful reads. Its original
eight-module control gate passed 222 tests with zero skips, followed by the
original `make source` gate. The subsequent configured provider process started
but returned revoked-login errors; no successful model inference or NDU benefit
was obtained, and token use and cost remain unknown.
The integrated Hepta source below has changed; its generated contracts, full
source, cold, selected proof and native-profile gates must complete against
its own final commit before it becomes a replacement qualification baseline.

## Language and contract integration — retained upstream observations

Current source adds an explicit `hia_describe.observation_key`: identical retries
retain the original observation, new keys request a new observation, and changed
arguments under the same key conflict. The hosted service and HIA journal keep
this namespace separate from effectful request keys. Runtime retains the prior
catalog for original-owner recovery; a discovery result still needs its returned
installation identities checked against the intended source pair.

[Local module packages](HIA_MODULE_PACKAGES.md) now bind declared v1/v2 assembly
or Core files, typed interfaces and their linked Core in a deterministic lock.
The existing native graph resolves imports, complete Core admission is retained,
and the package API/CLI produces actual direct objects and shared libraries.
The filesystem/syntax adapter is hosted and does not grant a new MCP import
format or select an executable graph on behalf of the operator.

[Explicit machine-plan v5](HIA_AGENT_MACHINE_PLANS.md) removes unused stack slots
only for independently checked register-assigned scalars. Auxiliary staging,
callee saves, stack probing and ABI alignment remain in the frame. Default and
v1-v4 object bytes are preserved; smaller frames do not establish a timing win.

Package refusals now follow checked workspace origins to original module files,
with UTF-8 byte offsets, Unicode columns, CRLF and related borrow locations from
the same parse. Core JSON retains structural paths. The package guide is shipped
and exposed through ordinary Agent discovery.

The first integration pair is Hepta `e0e9ee7109d73a438ac5d7e6865546dadefe2041`
and Runtime `7dc805529577451f5fee190e068b6e9a7e3151ee`. That Hepta source
completed fresh source-only cold replay in 66.33 seconds under the unchanged
180-second limit: eleven checks passed and three generation hashes agreed.
The native machine-plan, Core-lowering and journal owners passed 28 tests with
no skips. Joint native-plan/native-lowering selection matched 462 calls across
nine functions against the independent Core VM. The paired Runtime passed 170
source-contract tests and actual default Worker identity observation. The
subsequent module diagnostics and CI wiring passed 93 strict tests.

The observations above belong to the exact source pair named there. Later
revisions require their own source pair, cold report and execution evidence.
Acceptance joins installed package resources, current-source cold and
keyed-discovery/restart through actual Rust MCP. Full Rust, native platform and
MCP outcomes remain separate recorded gates. Further work includes loaded-address
source maps, broader nominal/target domains, complete native service ownership
and measured NDU net benefit. Historical evidence below retains its source pins.

## Integrated source and remaining migration — 2026-12-22

The current source combines the v9 language, twelve-tool Runtime adapter,
explicit module interfaces, exact local package locks, and seven finite
module-compiler development selections. Accepted assembly and canonical Core
have deterministic semantics; the Agent selects candidates and machine plans
through explicit, checked interfaces.

The complete-object selection derives its compiler from the ordinary Worker's
complete compiler object and installs a separately observed executable
composition. The original five module selections keep their own lineage and
qualification requirements. A compiler construction is separate from ordinary
Worker, MCP, installed-product and host-ownership completion.

The [local package route](HIA_MODULE_PACKAGES.md) binds every declared file,
exact dependency version, entry, target and emitted workspace to a lock.
Resolution is `RESOLVED_UNADMITTED`; the selected native module graph supplies
Core admission later. The selected Agent frontend advertises the same two
workspace formats as its backend and producer.

The published `cc9c4ec` Hepta / `529d2c1` Runtime pair and later
`d0be133` observations below retain their original source identities.
Every changed source pair requires fresh source, cold, selected proof, Worker
and actual MCP results. Whole-product HIA ownership remains an active
migration.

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
| Native compiler | Bounded classic/keyword sources; complete modular backend owners; M0/M3 and native Core/JSON compositions; an explicit compiler installation derived from the complete ordinary-Worker compiler object | Fresh same-source qualification of each selected installation, interruption/recovery, ordinary Worker and MCP route; broader compiler/target domains and retirement of host admission/custody duties |
| Explicit module workspace | Declared interfaces and deterministic workspace projection; exact local package resolution and lockfile checks; selected HIA graph/frontend/object/linker chain; complete-pipeline source objects through API, CLI and Agent selection | Same-source package-to-MCP qualification, broader nominal/resource and multi-target interfaces, general complete-compiler workspace ingress, and retirement of host admission/custody duties |
| Agent service | Current source catalog has twelve tools including coherent slot status; selected native journal, ledger, helper and byte-proof paths | Complete HIA request service, durable storage, transport and deployment ownership |
| Runtime | Rust adapter, exact Hepta pairing, launch-unknown preservation and explicit module selections; original workspace/module scenes plus an optional package/lock scene with separate original owners and shared budgets | Fresh full Rust/package/default twelve-tool and every selected profile result on the final source pair; product-wide installation/restart/upgrade acceptance and replacement of remaining Rust/Python owners |

### Service-owned execution scratch

Disposable reference, native and checked execution now create their temporary
files under the existing service store, including calls through reopened leases.
The private parent must be a canonical directory owned by the service account and
not writable by other users. This fixes Worker failures caused by an unavailable
ambient temporary directory while retaining the original deadline, process cleanup,
resource limits, proof queries and loaded-byte checks. No public path selector is
introduced. Exact-source cold, selected-proof and paired MCP outcomes remain
separate acceptance gates for this source change.

### Retained earlier qualification pair

The published pair is Hepta
[`cc9c4ec0951037cf42123b6fa5330b38af5534c4`](https://github.com/TrillionniumFoundation/Hepta/commit/cc9c4ec0951037cf42123b6fa5330b38af5534c4)
and Runtime
[`529d2c1d53226b6670feed6e841ea777924a68cb`](https://github.com/TrillionniumFoundation/hepta-runtime/commit/529d2c1d53226b6670feed6e841ea777924a68cb).
Their Hepta tree is `b13d111e44dbb60ce51dfbef68ec8a9246a2d3ce` and Runtime
tree is `51312ddbd9379b400030df8b20738f6d89162603`.

The exact Hepta source passed the unchanged source/cold/selected-proof gates
and the native machine/module-map gates. Its separate fresh M3 chain completed
38 M0 calls, 175 generation calls, a controlled 16-call installation interruption
with complete cleanup and no publication, and a fresh 16-call recovery and
atomic installation. The ordinary M3 Worker then processed the complete
126-function compiler subject. The retained M3 closure is
`cc9c4ec-closure-v1/closure-summary.json`, SHA-256
`0a6356bb4119366393421c4f16f29b7940ae37b678cfcde05436e420c7128802`.

The actual Rust stdio MCP → SSH-owned Worker runs on the same pair completed:

| Scenario | Outcome | Checks passed | Observed wall seconds |
| --- | --- | ---: | ---: |
| Default twelve-tool cycle | PASS | 18 | 166.389 |
| Current M0 module compiler | PASS | 14 | 138.367 |
| Current M0 compiler with native Core | PASS | 17 | 327.482 |
| Installed M3 compiler | PASS | 16 | 201.517 |

All four owners returned normally with complete cleanup. Their retained index is
`joint-529d-cc9-closure-v1/closure-summary.json`, SHA-256
`844f50a8e06fcd06824003abab47d9b72ae6ac6e1db27f512a01f67e9f955b12`.
The default success is the separate `final-mcp-529d-cc9-default-retry01`
observation; the earlier default HOLD remains retained. The module-profile
runs preserve object-only authority, the original resource-export refusal,
and zero invocations of the generated complete-compiler object.

These outcomes qualify their declared source pair, profiles and owned
development environment. They do not qualify a later source or a new selection.

The later Hepta
[`d0be133fa5ba249fcf48f7793f8cda4b7cbd6bb8`](https://github.com/TrillionniumFoundation/Hepta/commit/d0be133fa5ba249fcf48f7793f8cda4b7cbd6bb8)
recorded exact source/cold/selected-proof acceptance, 77 machine/module-map
controls, the original twelve-stage M0/native-Core local chain, and a fresh
fourteen-stage M3 native-Core chain. The latter retains actual M3 compilation
of the complete Core admission source, a controlled one-call interruption,
fresh one-call recovery, three native functional cases and the ordinary Worker
complete-compiler object case. Its local index is
`d0be133-core-closure-v1/closure-summary.json`, SHA-256
`2835aa65d06435519cc9ed4d9fe788c05dfa3d1c465624c5a336a66cada88f08`.
Those are separate local outcomes, not a fourth-profile Rust MCP pass.

The private JSON/Core and complete-object selections each require fresh
construction, failure/recovery, ordinary Worker and joint MCP outcomes on the
current source pair. Their source integration is separate from product-wide
HIA ownership, deployment, upgrade and rollback qualification.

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

<!-- BEGIN GENERATED HIA COMPILER CAPACITY -->
This source inventory is generated from the current checked-in assembly; it is separate from the pinned historical execution observations below.

| Source | Functions / limit | Blocks / limit | Operations / limit | Source SHA-256 |
| --- | --- | --- | --- | --- |
| [Classic compiler](../examples/hia_bootstrap/selfhost.hepta) | 126 / 128 | 1,520 / 1,536 | 8,057 / 8,192 | `30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35` |
| [Keyword semantic compiler](../examples/hia_bootstrap/selfhost_keyword_core.hepta) | 126 / 128 | 1,509 / 1,536 | 7,615 / 8,192 | `d11de980c66837a99f2fd8328b7ba4ad505c31d08f0cab6a035e9b79cfd9a942` |

Limits are per compiler image. Counts describe source capacity, not self-generation, compiler correctness or current installed qualification. Run `python tools/generate_hia_language_registry.py --check` to detect source/statistic drift.
<!-- END GENERATED HIA COMPILER CAPACITY -->

Both current compiler sources declare primitive Core v9. The generated source counts above are separate from the older module experiments, which retain their own original source counts and identities.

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
accepts `core-workspace-json.v1` and explicit `module-workspace-json.v1` under
an explicit three-owner operator selection. The declared module form checks exact
interfaces and uses the same selected native graph; it retains the original wrapper
and deterministic legacy workspace projection separately. The ordinary service/worker
produces an unexecuted ELF; the installed API and worker paths have explicit gates
in the exact-main CI job.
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

The ordinary worker implements seven explicit
[current-v9 module compiler development selections](../experiments/hia_compiler_modules_v9_worker/README.md):

| Worker profile | Compiler and admission owners |
| --- | --- |
| `module-built-classic-v9-object-development-v1` | Four HIA owners construct the complete current compiler from the current M0 installation. |
| `module-built-classic-v9-native-core-object-development-v1` | The same compiler installation is paired with the HIA whole primitive-Core admission owner. |
| `module-built-classic-v9-generational-object-development-v1` | The installed M3 compiler comes from the original current-source M0→M3 generation chain and a separate atomic installation. |
| `module-built-classic-v9-generational-native-core-object-development-v1` | The selected actual M3 compiler constructs a new whole primitive-Core admission image; a separate outer manifest binds this call and the original M3 lineage. Local construction and Worker results are retained at `d0be133`; a changed source and joint MCP pair need their own qualification. |
| `module-built-classic-v9-generational-native-json-core-object-development-v1` | Two new actual M3 compilations construct private JSON decoder/canonicalizer owners over the original M3 Core composition. Construction, private five-stage raw-artifact intake and selection are implemented; final-source native and MCP qualification are pending. |
| `complete-object-regenerated-v9-object-development-v1` | An original ordinary-Worker complete compiler object supplies the private compiler image; retained object-regeneration and three-call installation observations bind the published executable. Its exact outer manifest is selected only after the original controller completes. |
| `complete-object-regenerated-v9-native-json-core-object-development-v1` | The complete-object compiler constructs one new Core admission image and two private JSON images in three actual native calls. Its separately published outer manifest binds the original compiler installation, all three owners, their source maps and the completed controller. |

The [M3 installation](../experiments/hia_compiler_modules_v9_generations/README.md)
binds its original baseline, all 19 generation records and 175 native calls,
then separately observes the installation's 16 native calls and owned-process
completion. Its ordinary Worker selection accepts the published
`installation-files/module-generation-manifest.json` and exact digest.
Interrupted installation and fresh recovery have separate retained outcomes.
The original MCP observer has an explicit M3 branch that checks the complete
selected lineage and rejects mixed producer/helper/execution selections.

All seven profiles keep the complete 126-function compiler as an
object-production subject with its eight existing scalar exports; an explicit
borrowed `f0` export is refused. The original native-Core profile keeps its own
original helper. The separate [M3 native-Core composition](HIA_M3_NATIVE_CORE_COMPOSITION.md)
requires one actual M3 compilation of the complete admission source, retained
full output/workspace and guards, owned-process completion and atomic
publication. A controlled interruption and fresh recovery have independent
outcomes. Its manifest binds the actual M3 compiler image and the original
nine-field file custody; the original three selections are not upgraded
implicitly. The fresh composition then requires native admission controls,
ordinary Worker and Rust MCP/SSH evidence for its exact final source pair.
The earlier three-profile qualification does not supply these new results.

The fifth [private JSON/Core composition](HIA_M3_NATIVE_JSON_CORE_COMPOSITION.md)
binds the original M3 Core installation and two new actual M3-built JSON images.
It limits private routing to original Core-JSON artifact import and retained
program admission. A successful primitive call binds three decoder completions,
one canonicalizer completion and one Core completion in the original five-stage
order. JSON owners never become Worker-wide environment selectors; retained
observations, replay and failed calls cannot manufacture a new completion.

The seventh [complete-object private JSON/Core composition](HIA_COMPLETE_OBJECT_NATIVE_JSON_CORE.md)
uses the regenerated complete compiler for all three new owners. It retains the
original compiler-object provenance and the same private raw-artifact routing
boundaries. Installation includes independent Core, JSON and final-publication
interruption controls; ordinary Worker and actual Rust MCP/SSH observations bind
the selected complete installation separately.

The original native-Core profiles retain hosted decoding and normalization.
The fifth profile migrates those raw-artifact parsing/canonicalization calls;
RPC/metadata JSON, foreign integer/object materialization, bounded snapshots,
structure limits, `VerifiedProgram` custody, scratch allocation, process
ownership, publication and the Worker journal remain hosted. General
complete-compiler workspace input, native service ownership and product-wide
installation/restart/upgrade remain separate completion gates.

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
handlers. These are historical snapshot counts, not a denominator for today's
Rust public surface. Read the installed Runtime's tool discovery and its
`hia/scripts/hia_native_compact_dispatch_registry.py --source .` registration
report in that same Runtime checkout; source declarations, enabled tools and
the frozen native subset are distinct inventories. The frozen native public HIA
service remains an eleven-tool service; its existing ordinal 12 is resource
reading. Adding a twelfth frontend route requires a coordinated service,
SDK, schema, catalog and actual slot-observation owner upgrade. Source
registration alone cannot activate that replacement.

The common Mac/Android scalar fixtures, direct ARM objects and finite native
checks retain their specific target domains. Complete ARM compiler selfhosting,
mobile application lifecycle, Windows and GPU/NPU execution are separate work.

## Completion gates

1. Check the live language projections and complete support identity against each
   final source tree. Qualify the private M3 JSON/Core and complete-object compositions from a fresh M0
   in that exact source root, retaining the actual generation, installation,
   controlled-interruption and recovery records. Repeat cold and selected-proof
   gates for the combined source; earlier successful source identities remain
   separate observations.
2. Qualify all selected ordinary Worker and Rust MCP/SSH paths for the next exact
   Hepta/Runtime pair, preserving the published pair's completed outcomes. Then
   extend general complete-compiler workspace ingress. Preserve the finite Typed
   route and the single-module source-object route as distinct compile-only
   profiles. A cold rebuild or object receipt does not grant target execution
   authority or establish product-wide deployment.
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
- [Complete compiler object regeneration and Worker installation](../experiments/hia_compiler_object_closure/README.md)
- [Exact local module packages and lockfiles](HIA_MODULE_PACKAGES.md)
- [Private M3 JSON and Core composition](HIA_M3_NATIVE_JSON_CORE_COMPOSITION.md)
- [Complete-object private JSON and Core composition](HIA_COMPLETE_OBJECT_NATIVE_JSON_CORE.md)
- [Agent tool catalog](HIA_AGENT_NATIVE_TOOL_CATALOG.json)
- [Agent runtime contract](HIA_AGENT_NATIVE_RUNTIME_CONTRACT.md)
- [Explicit scalar-call machine-byte checks](HIA_SAFE_CORE_SCALAR_CALLS_V1.md)
- [Formal models](../formal/README.md)
