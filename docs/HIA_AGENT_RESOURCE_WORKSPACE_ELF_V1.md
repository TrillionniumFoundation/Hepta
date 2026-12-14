# Resource workspace Agent ELF profile v1

This is an explicit, default-off Agent compile-only selection. It connects the installed worker to the existing resource-module graph, JSON frontend, object and ELF-linker owners. It does not select the separate Typed scalar workspace producer or any executable-memory adapter.

Profile: `hepta.hia.agent.resource-workspace-elf.v1`  
Backend: `hia-native-resource-modules`  
Result marker: `resource_workspace_profile`  
Target: `x86_64-unknown-linux-gnu`, object format `elf`

## Operator selection

The worker accepts all nine fields together:

| Field | Meaning |
| --- | --- |
| `resource_workspace_profile` | The exact profile above |
| `resource_workspace_graph_manifest` | Absolute graph manifest path |
| `resource_workspace_graph_manifest_sha256` | Exact graph manifest SHA-256 |
| `resource_workspace_object_manifest` | Absolute resource-object manifest path |
| `resource_workspace_object_manifest_sha256` | Exact object manifest SHA-256 |
| `resource_workspace_linker_manifest` | Absolute resource-linker manifest path |
| `resource_workspace_linker_manifest_sha256` | Exact linker manifest SHA-256 |
| `resource_workspace_frontend_manifest` | Absolute resource-module-frontend manifest path |
| `resource_workspace_frontend_manifest_sha256` | Exact frontend manifest SHA-256 |

The command-line spellings replace underscores with hyphens and begin with `--`. Omitting all nine fields keeps the previous default. A partial selection is refused before the owner scope opens. The selection is exclusive with the older native-helper, selfhost compiler, hosted ARM and Typed workspace selections.

All four owners must name the same actual compiler. The worker checks the complete manifest and image identities, the resource profile and the current installed package. The producer and helper scope share the same binding object. Nested scopes use their original context tokens and restore the previous selection. The installed package identity is read from the installed files; a repository commit name does not substitute for it.

The selection is private operator configuration. None of the eleven tool input schemas accepts these fields. A caller cannot select owner paths, inject prebuilt objects or change an execution profile through a workspace.

## Caller flow

Discovery retains the same eleven tools. It provides data-only examples, a compile-only workload schema and the selected capability profiles. Constructing discovery examples does not call a native owner.

1. Retain the original `hepta.hia.core-workspace.v1` JSON, the compile-only workload, the objective and the cost policy with `hia_artifact`.
2. Create a context with `baseline_program: null`, workload schema `hepta.hia.agent.compile-only-workload.v1` and the exact logical entry name. The objective is `artifact_bytes`, with the sole required claim `core_admission` and no net-benefit claim.
3. Import the original workspace with `hia_candidate`, using `core-workspace-json.v1`. The selected HIA graph owner resolves the modules and calls; the installed complete Core checker admits the resulting private Core. No object, module-frontend or linker entry runs during candidate admission.
4. Request `hia_verify` with subject `{"kind":"core"}`, `base_program: null` and `["core_admission"]`. The service records a fresh graph/Core observation for the same original workspace, entry and installed owners.
5. Request canonical `hia_emit` with `output_kind: "executable"` and the retained Core-admission receipt. The service consumes that receipt, checks a fresh graph result against the exact retained canonical bytes, then invokes the frontend, object and linker owners. It publishes an unexecuted ELF and complete build artifacts.
6. Use `hia_read` to read the issued artifacts. A completed emit replay validates the original retained bytes and current installation without issuing another graph, frontend, object or linker operation.

A verification receipt is consumed before the builder's own graph check. Consequently the successful request's graph-call total is larger than the graph count inside the raw build record. The raw build counters describe only that build: graph 1, frontend M, object M and linker 1 for M modules.

The context budget, operation journal, original request identity and cancellation behavior remain in force. A timed-out request does not become an accepted profile refusal. Completed replay uses the same request and arguments and does not create a replacement production identity.

## Private resource Core and ABI boundary

The graph materializer constructs the candidate without scalar Core exports. Its receipt records logical entry exports separately and retains the complete function graph. This preserves the original scalar export eligibility rule.

The module profile is `hia.resource-module-kernel.v1-linux-x86_64`; the build profile is `hia.resource-module-native.v1-linux-x86_64`; the kernel policy is `borrowed-u64-original-cfg-origin-checks.v1`. The selected entry has the original ordered u64/readbuf/mutbuf parameters and a u64 result. Existing limits, resource-origin checks, effect masks and control-flow admission are unchanged.

The required ABI authority is `owned-disjoint-resource-slots.v1`. This value describes the requirement for a separate trusted execution adapter. Its presence in a workspace, receipt or descriptor establishes no live storage ownership. The Agent profile does not allocate target buffers, accept pointers, map the emitted target, invoke the OS entry or call the private borrowed entry.

The native frontend produces a representation. Complete Core admission, object admission, linkage and retained-byte validation remain distinct observations. A representation round trip is not a machine-refinement proof.

## Retained raw files

For M modules the build retains exactly 4*M+6 complete files, up to the existing 64-module and aggregate 64 MiB limits.

| Common files | Purpose |
| --- | --- |
| `workspace.json` | Original caller workspace bytes |
| `linked-core.json` | Exact canonical private Core |
| `linked.elf` | Unexecuted linked image |
| `build.json` | Original installed build record |
| `linked.resource.bin` | Full linked resource payload |
| `entry-abi.bin` | Original 256-byte entry descriptor |

Each module retains its complete `.hepta`, `.packet.bin`, `.packet.json` and `.o` files. The JSON is the exact frontend input for the same module, imports and exports. The packet must round-trip to the retained assembly. The build record carries the corresponding input, packet, assembly and object digests.

The service verifies the exact closed file set, every byte count and digest, the actual module objects, the linked ELF, the descriptor, entry symbol, ordered signature and ABI binding. It uses the existing pure linked-payload parser for this validation; validation does not call the target. The raw build record is retained as its own original artifact and is bound by the Agent receipt.

A changed installed identity, selected owner, original workspace, canonical Core, file set or retained body is refused. A partial publication remains a failure; retaining diagnostic bytes does not change it into success.

## Claims and exclusions

A successful candidate or verification establishes only the stated Core-admission scope. A successful build establishes the observed compile/link and original-byte bindings. It does not establish behavioral equivalence, machine refinement, resource ownership, whole-language support, measured net gain or target execution.

This selection refuses executable evaluation, adoption, rollback, slot inspection and machine-plan/lowering requests. The older operator-selected scalar and leaf execution routes retain their own separate controls. The older Typed workspace selection remains compile-only with its original three-owner contract.

## Release and validation boundary

The official catalog generator must produce the expanded result schemas. It leaves all eleven caller input schemas and annotations unchanged and preserves the previous result schema as the unselected branch. The catalog-dependent agent journal and the source authority reports must then be regenerated from the same source. Runtime catalog copies and profile configuration require their own exact update and validation.

Source test definitions or a source review are not installed-worker, ordinary MCP, native or platform qualification. Publish actual generated identities and observed test results separately. An implementation checkpoint with stale generated catalog or source-authority files is not an activatable worker release.
