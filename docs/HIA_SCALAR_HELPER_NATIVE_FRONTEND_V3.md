# Native module text rendering for finite compiler helpers

## Scope

The explicit profile `hia.scalar-helper-native-render.v3-linux-x86_64` replaces the hosted per-module assembly renderer with the existing HIA Core JSON frontend. It consumes the finite helper-v2 workspace, keeps each real module separate, produces its original HIAMODC2 object, and uses the existing HIA ELF linker. The public entry is `build_native_rendered_scalar_helper_workspace` in `hepta.hia_scalar_helper_native_frontend`.

This is a source implementation and a declared test contract. Successful generation, matching-source cold qualification and the new controls must be recorded for the exact resulting source before claiming validation. A support record or a selected image is not execution evidence.

The original scalar-v1 and helper-v2 APIs keep their existing three-image selection and behavior. This profile requires an explicit fourth manifest and SHA256. It does not change ordinary MCP selection, compiler defaults, execution permission, the module ABI or any capacity.

## Four fixed owners

| Role | Selected HIA source | Responsibility |
| --- | --- | --- |
| Graph | `core_module_graph.hepta` | Name and dependency result for the actual workspace |
| Frontend | `core_json_frontend.hepta` | Representation of each actual partial Core JSON document as HIA assembly |
| Helper object | `scalar_helper_module_object.hepta` | Existing typed helper checks, instructions, symbols, relocations and ELF object |
| Linker | `elf_static_linker.hepta` | Existing exact-symbol relocation and ELF linking |

Each manifest is selected with its complete raw SHA256. The fixed schema, source digest, image digest and actual mapped type are checked. All four compiler digests must match before any semantic or byte entry is called. Selection can map trusted code; it does not itself execute that entry. File custody is checked around native rendering and before publication.

The frontend receives the actual module document, including original unresolved call names. It does not invent imported function bodies and does not grant a VerifiedProgram. The graph's existing whole-workspace admission and the helper object producer's import/body checks remain in place. The linker matches the complete v2 typed symbol, including declared effects.

The entry module's explicit exports select the existing `elf` representation profile. Other modules select `flat`. This producer never selects `exec`. Reserved frontend profiles and unsupported documents retain their original refusal; a selected frontend error never invokes the Python assembly renderer.

## Retained boundary

Python still decodes workspace JSON, performs existing Core admission, materializes the native graph result, selects the per-module definitions, extracts typed imports/exports, serializes Core JSON, packs HIAMODC2, and publishes files. The HIA frontend moves assembly spelling only. The existing graph result ABI and function-name mapping are unchanged.

The original 8 MiB workspace input, 1 MiB module source/packet/output/workspace, 64 linked objects, 128 definitions plus imports per object, 16 parameters, single scalar result, single block and declared-effect restrictions remain unchanged. The existing frontend node/depth bounds and linker bounds are reused. No unsupported CFG, resource operation, borrow, recursive call, signed scalar or general module ABI is admitted.

The exact current compiler has 11 direct calls to f96/f98 across f6, f7, f47, f93, f95, f98, f100 and f121. Only f98's direct call to f96 is within the already implemented scalar helper slice. The other seven callers include CFG and resource/buffer types outside that slice. Moving text rendering does not make the complete compiler a linked multi-object selfhost.

## Original bytes and receipt

Each module retains its exact input JSON as `module-N.source.json`, HIA text as `module-N.hepta`, HIAMODC2 packet as `module-N.packet.bin`, and relocatable object as `module-N.o`. The new receipt schema is `hepta.hia.typed-scalar-helper-native-render-build.v3`.

The receipt identifies all four selections and the shared compiler. For each frontend input it records the byte count, SHA256, representation profile and output assembly SHA256. It retains the existing workspace, checked Core, packet, object and linked-ELF identities. The returned linked ELF is unexecuted.

The tests retain the original compiler f96/f98 source spans and read/write/trap declarations. They require byte-for-byte HIA/packet/object/ELF equality with the existing v2 renderer for the actual fixture, count actual selected ctypes entries, check the real f98-to-f96 undefined symbol and E8 relocation, and reuse the original owned two-second full-u64 observer. The hosted comparison is a test oracle, not a production fallback.

## Explicit use

After a successful cold run of the exact current source, the existing `tools.build_hia_json_preflight` builder supplies the graph, helper-object, ELF-linker and Core-frontend manifests from that same compiler. The thin command is:

```text
python -B -m tools.compile_hia_scalar_helper_native_frontend \
  --source workspace.json --output /absolute/new/output --entry entry \
  --graph-manifest GRAPH --graph-manifest-sha256 GRAPH_SHA256 \
  --object-manifest OBJECT --object-manifest-sha256 OBJECT_SHA256 \
  --linker-manifest LINKER --linker-manifest-sha256 LINKER_SHA256 \
  --frontend-manifest FRONTEND --frontend-manifest-sha256 FRONTEND_SHA256
```

The destination must be new under an existing ordinary parent. The command only produces and preserves files. It grants no execution, adoption or installation authority.

## Validation obligations

The ordinary source workflow selects `ScalarHelperFrontendSourceTests` alongside the unchanged prior typed/helper controls. The new native step selects the complete `ScalarHelperFrontendNativeTests` class, refuses zero tests and every skip, and uses its own fresh fixture path and the same source-matching cold report. Existing helper-v2, typed-v1, keyword, cold and other mandatory gates remain present.

Definitions add two Source controls, three Native controls and one workflow-source control. Loader counts, generator results, actual entry counts, source custody, full-width observations and owner terminal records remain pending until run on the exact newly generated source. No result from the predecessor is transferred.
