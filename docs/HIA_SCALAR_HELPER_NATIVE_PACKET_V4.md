# HIA module-packet frontend for finite compiler helpers

The original compiler witnesses in this guide bind commit
`33bc191ca295e12ed76ba5a9aa47ca5d87f0d752`. Their complete original source is
retained in `tests/fixtures/hia_borrowed_draft_history_v1.json`, including offline
Git commit, tree and blob proofs. Current fixture construction reads those
exact bytes and keeps every original body/span hash and refusal control.
The current v9 compiler is a separate subject; these historical witnesses do
not qualify the current native compiler or whole product.

## Scope and status

The explicit profile `hia.scalar-helper-native-packet.v4-linux-x86_64` moves per-module HIAMODC2 framing into an HIA image. The image decodes the original module JSON envelope, validates the representation, assigns scalar type codes and declared-effect masks, writes record lengths and records, and renders the actual Core assembly. The existing helper object producer and ELF linker consume those returned bytes.

The public source-tree entry is `build_native_packet_scalar_helper_workspace` in `hepta.hia_scalar_helper_native_packet`. Four manifests and their complete raw SHA256 digests are required. Selecting this entry does not change the v1, v2 or v3 defaults, ordinary MCP selection, the installed Typed workspace profile, or permission to execute the linked ELF.

This document describes an implementation and its validation obligations. It does not record a successful generator, compiler, cold run, native test, installed invocation or full selfhost closure. Each result must be obtained and retained for the exact generated candidate. Existing results for another source tree do not qualify this profile.

## Execution ownership

| Stage | Owner in this profile |
| --- | --- |
| Workspace JSON intake and complete Core admission | Existing hosted intake and Core verifier |
| Workspace name/dependency result | Selected HIA module graph |
| Graph result materialization, module slicing and import/export extraction | Existing Python code, retaining original names, type strings and effects |
| Module JSON transport | Python serialization of those original fields |
| JSON syntax, duplicate-key handling and decoded nodes | Existing HIA JSON decoder reused in the new image |
| HIAMODC2 names, type codes, effect masks, lengths and records | New HIA module-packet routines |
| Partial-module Core assembly | Existing HIA Core renderer reused with an explicit module root |
| Helper-body validation, typed symbols, instructions, relocations and object bytes | Existing HIA helper object producer |
| Exact-symbol linking and ELF bytes | Existing HIA ELF linker |
| File retention and publication | Existing Python custody code |

The new entry does not call the hosted `_module_packet` packer or the Python assembly renderer. An error from the selected HIA frontend remains an error; it does not trigger either hosted operation.

Whole-workspace admission still precedes module slicing. A partial module can contain a real call to an imported function without including that function's body. The frontend represents that partial document; it does not create an imported body or grant a `VerifiedProgram`. The unchanged HIA object producer checks the actual body and import declarations, and the HIA linker matches the complete typed symbol. Merely receiving a well-formed packet is not semantic admission.

## Four fixed selections

| Role | HIA source | Purpose |
| --- | --- | --- |
| `graph` | `core_module_graph.hepta` | Existing graph and name mapping |
| `helper-module-frontend` | `scalar_helper_module_frontend.hepta` | New JSON-to-packet representation |
| `helper-object` | `scalar_helper_module_object.hepta` | Existing helper-v2 object production |
| `linker` | `elf_static_linker.hepta` | Existing ELF linking |

The frontend schema is `hepta.hia.scalar-helper-module-frontend-native.v1`. Its input schema is `hepta.hia.module-json.v1`. The object profile remains `hia.scalar-helper-slots.v2-linux-x86_64`.

Selections bind the fixed source, schema, complete manifest, compiler and image identities. All four compiler SHA256 digests must agree before any graph or byte entry. File custody is checked around frontend calls and around object/linker calls and publication. A declared ambient native manifest is rejected even if its value is empty.

Public manifest arguments remain explicit text. The command-line adapter converts its own `argparse.Path` values at that boundary. It does not relax the production path validator or accept arbitrary objects by converting them to strings.

The new source uses a real matching bridge, `hepta.hia_scalar_helper_module_frontend_native`, and that bridge's `SOURCE` resolves the installed resource of the same basename. Existing helper-object and ELF-linker resources retain their actual multi-role `SOURCES` bindings. Discovery and native resources are registered in the production package contract and source-distribution manifest. Packaging this resource does not select the v4 profile in an installed worker.

## Input and packet contract

The module envelope has exactly these fields:

```json
{
  "schema": "hepta.hia.module-json.v1",
  "core": {},
  "imports": [],
  "exports": []
}
```

Here `core` is the actual partial primitive Core document. Every import contains the original `alias`, `module`, `symbol`, `params`, `returns` and `effects` fields. Every export contains `local` and `symbol`. Python does not precompute packet offsets, type codes or effect masks for the new image.

The HIA image emits the existing little-endian HIAMODC2 layout:

| Part | Exact representation |
| --- | --- |
| Header | Eight u64 words: magic, version 2, module-name bytes, import count, export count, assembly bytes, zero, zero |
| Module name | Original decoded ASCII bytes |
| Each import | Twenty-two u64 words: three name lengths, parameter count, result type, sixteen parameter-type slots, declared-effect mask; then alias, module and symbol bytes |
| Each export | Two u64 name lengths, then local and public-symbol bytes |
| Body | Actual HIA-rendered partial-module assembly |

The scalar codes remain `u64=1`, `usize=2`, `u32=3`, `u8=4`, `bool=5`, and `u16=10`. The declared-effect bits remain `read=2`, `write=4`, and `trap=8`. Duplicate effects are rejected. Names have the original ASCII identifier spelling and one-to-128-byte bound. The Python bridge only verifies returned extents and extracts the produced assembly bytes; it does not assign codes or reconstruct the packet.

The entry module selects the existing `elf` representation profile. Other modules select `flat`. This entry does not select `exec`. The existing module-label/output-profile checks remain in the renderer: `selfhost_exec` requires the unavailable `exec` selection and is refused, while `selfhost_elf` still requires an explicit `elf` representation selection. A module label alone cannot select an output ABI.

The generator mechanically reuses the existing decoder and renderer. It changes the renderer's explicit Core root, checks all five expected root references, and adds the module-envelope key classifier and packet routines. The original renderer remains unchanged. No compiled instruction sequence or imported function body is copied into a fake Core stub.

## Unchanged limits and open work

The workspace input remains bounded by 8 MiB. This byte-owner bridge retains the existing JSON representation maxima of 1048576 nodes and depth 128 imported from `hia_json_preflight_native`; the existing Core JSON frontend uses the same maxima. Workspace processing and complete Core admission retain their own separate limits, which these representation maxima do not replace or relax. The complete module packet, including its assembly, remains bounded by 1 MiB. The object profile still permits at most 128 definitions plus imports, sixteen scalar parameters and one scalar result. Existing linked-object, scratch, instruction and relocation limits are unchanged.

The generator retains the compiler's 128-function, 1536-total-block, 256-block-per-function, sixteen-block-parameter, 2048-SSA-value-per-function and 8192-operation guards. These are acceptance limits, not observed counts for the new generated document.

The helper object profile still permits only its existing single-block scalar operations and declared-effect contract. It does not admit body memory operations, resource parameters, borrow/return-loan interfaces, general CFG, recursive imports or a general module ABI.

The real compiler f98-to-f96 call is the existing finite helper case. The seven other direct caller functions, f6, f7, f47, f93, f95, f100 and f121, remain outside this slice. The control for the original f47 retains its actual nine-block body, two mutable-buffer parameters, read/write/trap declaration and real dependency closure. The public helper build must reject it before packet/object production. A separate representation-only control may render that same real closure, but the helper object producer must still reject its resource/CFG body. Neither observation constitutes a full compiler selfhost.

## Original files and result

A successful build retains the original workspace and checked linked Core, graph receipt, and the following files for each module:

| File | Contents |
| --- | --- |
| `module-N.packet.json` | Exact envelope bytes supplied to the HIA frontend |
| `module-N.packet.bin` | Complete returned HIAMODC2 bytes |
| `module-N.hepta` | Assembly body extracted from that packet |
| `module-N.o` | Complete helper object |

The build also retains the original linked ELF and a `hepta.hia.typed-scalar-helper-native-packet-build.v4` record. The record identifies all selections and the shared compiler, each raw frontend input's size/SHA256, packet and assembly digests, object digests, and final ELF digest. Its ownership fields distinguish hosted intake/slicing/custody from HIA assembly and packet production.

The returned ELF is unexecuted by the build API and command. A separate native control uses the existing owned two-second full-u64 observer for its own checked fixture. That observation is recorded separately from the build's `target_executed: false` field.

## Official generation and explicit use

The new generated source is authored only through:

```text
python -B -m tools.generate_hia_scalar_helper_module_frontend
python -B -m tools.generate_hia_scalar_helper_module_frontend --check
```

The ordinary component-generation loop includes this component. The complete candidate must also run its existing official catalog, schema, journal, language-inventory and selfhost-contract generation as applicable. Support and coverage are generated from the resulting actual source; they are not hand-edited. Source-authority and Core-admission inventories must agree with that complete source before qualification.

After a successful fresh cold run of that exact source, build the frontend with the same retained compiler used by the other three roles:

```text
python -B -m tools.build_hia_scalar_helper_module_frontend \
  --compiler ACTUAL_B3_IMAGE --cold-report MATCHING_COLD_REPORT \
  --output /absolute/new/frontend-build
```

Then supply all four complete manifest digests:

```text
python -B -m tools.compile_hia_scalar_helper_native_packet \
  --source workspace.json --output /absolute/new/output --entry entry \
  --graph-manifest GRAPH --graph-manifest-sha256 GRAPH_SHA256 \
  --object-manifest OBJECT --object-manifest-sha256 OBJECT_SHA256 \
  --linker-manifest LINKER --linker-manifest-sha256 LINKER_SHA256 \
  --frontend-manifest FRONTEND --frontend-manifest-sha256 FRONTEND_SHA256
```

The destination must be new under an existing ordinary parent. These commands do not install, adopt or execute the result. They do not accept a compiler or cold report from a predecessor source as current qualification.

## Validation obligations

The source workflow registers `ScalarHelperPacketSourceTests`. The native step selects the complete `ScalarHelperPacketNativeTests` class, rejects zero tests and all skip/expected-failure outcomes, retains its own fixture directory, and consumes the same exact-source cold report. The old typed, helper-v2, frontend-v3, keyword, installed-resource and other mandatory gates remain present.

Five Source definitions cover official generation and original limits, independent Core-VM packet bytes for the real partial f98 module, explicit selection/ambient refusal, the actual unsupported f47 closure, and packet extents plus resource bindings. One workflow-source definition checks that these selectors and old profiles remain wired.

Four Native definitions require:

1. Actual graph/frontend/object/linker calls for the real f98-to-f96 workspace, complete packet equality with an independently written legacy-format reference, byte equality with the old v2 text/object/ELF outputs, real undefined-symbol/PLT32/E8 evidence, and a full-u64 result checked against the independent Core runtime.
2. Actual native packet production across all supported scalar type codes and eight effect masks, the original name/import/export/parameter bounds, escaped ASCII, and malformed, duplicate-key, node/depth and one-MiB output refusals.
3. Schema/compiler disagreement before entries, reserved-profile refusal without hosted fallback, and changed-image custody refusal.
4. The original f47 resource/CFG closure's public rejection, plus its actual representation bytes followed by helper-object rejection with retained untouched output.

These are definitions until an actual loader and the exact generated source run them. Image selection, a support declaration, reference arithmetic or a previously successful profile does not replace actual entry results and retained owner terminal records. The original twenty-second compiler and two-second owned observer boundaries remain unchanged; this patch does not enlarge any qualification stage budget.
