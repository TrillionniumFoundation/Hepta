# Explicit module interfaces over the native workspace graph

The explicit Core APIs add versioned typed interface records while retaining the existing hepta.hia.core-workspace.v1 wire and its native graph/linker. They do not add an evaluator or replace the graph's namespace, visibility or dependency rules.

## Public APIs

The lazy entries in hepta.hia_core_api are:

- describe_module_interface(program, exports=..., targets=...): admit a closed primitive Core module, then describe selected exported functions.
- validate_module_interface(program, interface): compare an explicit contract with the actual admitted module.
- adapt_workspace_interfaces(workspace, native=..., target=...): deterministically adapt the unchanged legacy workspace into a typed wrapper using the actual native graph's resolved providers.
- link_module_workspace(workspace, native=..., target=...): validate wrapper contracts against the same native graph observation, materialize the linked Core through the original implementation and require whole-Core admission.
- link_module_workspace_with_map(raw, native=..., target=..., source_name=...): accept immutable original wrapper bytes and return the same admitted Core and link receipt, plus original JSON source positions.
- build_module_workspace(workspace, output, native=..., target=..., ...): build the exact admitted linked Core with the existing direct backend.

The selected native graph is an explicit NativeCoreModuleGraph instance with its existing byte-identity checks. This layer does not infer a trusted native selection from an interface record.

## Versioned records and compatibility

hepta.hia.module-interface.v1 names a namespace, primitive Core schema, explicit supported targets, exported functions and required imports. Signatures describe ordered parameter types, ordered result types, effects and one returned-loan entry per result. A returned loan is a zero-based parameter position; a non-loan result uses null. Formal parameter spelling is not part of compatibility.

A loan result is permitted only where the actual primitive v8/v9 Core contract supports it. Its origin must identify a compatible borrowed parameter. A mutable borrowed result requires a mutable borrowed parameter. Invalid positions, Boolean values used as positions and incompatible permissions are rejected.

hepta.hia.module-workspace.v1 is an explicit wrapper containing modules and their contracts. The deterministic adapter returns both this wrapper and an evidence report. Legacy producers keep their original wire. MCP callers select the additional module-workspace-json.v1 input format explicitly.

Compatibility is exact for ordered types, effect sets and returned-loan positions. The caller cannot widen an effect or change a loan origin by changing only metadata. Symbol exports remain the original native graph's responsibility.

## Binding to actual resolution and admission

One observed graph invocation supplies the actual import target indexes and dependency order. Contract comparison uses those indexes instead of running a second name resolver. The report retains exact graph input and output bindings.

The unchanged linker materializes function names and call targets. Whole linked-Core admission checks actual calls, argument/result types, effects, control flow and loan ownership. Correct-looking interfaces do not cause invalid Core to be accepted.

The adapter infers interfaces from actual providers and returns an explicit new document. Subsequent linking validates that document again. Changing a provider's returned-loan origin from parameter 0 to parameter 1 is rejected when the consumer retains the old contract. Updating both declarations only succeeds if the actual linked program is also valid.

## Core refusal origins

When whole-Core admission rejects an identified linked function, the original
Core error code, message and generated-function location are retained. Its
location also carries `workspace_origin`: the captured input module and local
function indexes/names, and a JSON path to the identified function, block,
instruction or terminator. The join uses the actual materialization inventory
and checker context, including explicit indexes where available. It does not
parse generated `fN` spellings or diagnostic text to infer a source location.

`workspace_origin.inputs` retains each distinct captured workspace representation
in outermost-input-first order, with its schema, complete byte count and SHA-256.
Typed and legacy adapters preserve both original UTF-8/CRLF input bytes and their
intermediate JSON identities. `program_diagnostic` also exposes the outermost
input's `source_sha256` and `source_bytes`. Unknown checker context is preserved
without inventing a location. These are structured JSON paths; no assembly line,
machine instruction span, load address or admission authority is granted.
Successful linked Core, native artifacts and success receipts are unchanged.

## Targets and side effects

The hosted interface and package APIs accept `x86_64-unknown-linux-gnu` and `aarch64-unknown-linux-gnu`. Every interface lists its allowed targets and the wrapper and caller select one target explicitly. All declared targets remain bound in the receipt. Contract comparison checks the selected target without discarding any signature, effect, returned-loan or import/export field.

| Explicit target | Direct backend | Published kinds |
| --- | --- | --- |
| `x86_64-unknown-linux-gnu` | Existing x86 native backend | `object`, `shared` |
| `aarch64-unknown-linux-gnu` | Existing `aarch64-direct` backend | `object` |

A Linux AArch64 build sends the same complete, admitted canonical Core to the direct A64 emitter. Internal functions and cross-module calls remain in that Core; the adapter does not inline calls or create another resolver. The current native graph still runs as the explicitly selected Linux x86-64 hosted dependency. A64 object publication does not execute a target program, select a linker, or qualify an AArch64-hosted graph. The original build deadline covers graph admission, emission, independent re-emission and publication; an expiry detected after publication withdraws that invocation's output.

AArch64 shared output and non-default linker selections are rejected before graph entry. The existing default `linker="ld"` is unused for A64 object emission. Mac ARM64 and Android ARM64 module builds remain rejected: their separate v8 scalar profiles accept one function without calls, and this API does not expand those profiles. Backend-specific type, ABI, opcode, resource and size restrictions still apply after whole-Core admission. The x86-only machine object source map and installed Typed MCP target remain separate scopes.

The receipt binds the exact linked Core, interfaces, native graph observation and artifact. It does not claim independent machine refinement or native execution authority.

## Ordinary Typed MCP input

The existing operator-selected three-owner Typed producer accepts module-workspace-json.v1 in addition to core-workspace-json.v1. This MCP path uses its existing primitive-v8 scalar subset, Linux x86-64 target, explicit zero-argument exported entry and unexecuted ELF output. The wider Core API supports additional primitive schemas and borrowed contracts independently; those capabilities do not expand this producer's native module-object profile.

The caller retains the complete explicit wrapper as an input artifact. Every imported and exported signature supplies parameter types, result types, effects and return_loans. Target and wrapper shape are checked before graph entry. The same actual selected graph invocation supplies the module resolution used for contract comparison and whole-Core admission. The original finite scalar framing and entry checks then run before either byte owner can be called.

The service retains the original wrapper, its deterministic core-workspace.v1 projection and the interface receipt separately. New module imports use typed-workspace-candidate.v2 and typed-workspace-binding.v2: the binding's workspace is the original wrapper and its graph_receipt is the complete interface receipt. The candidate diagnostic retains the separate projected_workspace artifact and the original source map. These artifacts bind the context, admitted canonical Core and exact installed three-owner identity. Existing typed-module-workspace-binding.v1 records remain a separate retained branch with their original v1 candidate, projected workspace and interface fields; matching input-format text cannot mix these schemas. Candidate replay checks its issued binding without a graph invocation. Core verification makes a fresh graph/contract admission. ELF emission compares the builder's fresh canonical Core, graph, module objects and final ELF with the original binding. New module builds retain the complete wrapper and interface in their v2 build inventory; reading a completed build consumes its original version and raw bytes without recompilation.

The request cannot select a native owner, infer missing effects, change targets implicitly, or acquire execution authority. The MCP tool inventory remains the registry-generated catalog in `HIA_LANGUAGE_REGISTRY.md`. Language discovery reports the additional format and its finite producer scope; package filesystem resolution, lockfiles, nominal type linking and general target ABI support remain separate work.

## Functional checks and CI environments

ClosedModuleInterfaceTests in tests/test_hia_module_interface.py covers closed-module admission, deterministic parameter-position contracts and mismatch rejection. It requires ordinary Python.

NativeModuleInterfaceTests builds the unchanged HIA native module graph through the actual compiler seed and uses it for real linking. It needs Linux x86-64 and a GNU-compatible linker, but no prebuilt cold artifact. This is a functional native-graph check, not a cold self-hosting claim.

Native tests cover old/new wire equivalence, one observed graph run, namespace and import/export checks, target rejection before effects, actual call type/effect rejection, direct object/shared output and valid cross-module returned-loan behavior in v8 and v9. One optimized-Core alias test also needs pinned Z3 4.15.4. Native execution uses small arithmetic or correctly bounded borrowed-buffer examples. The current-cold Typed Agent tests separately exercise explicit module contracts through public requests and an installed one-request worker, including original source/projection retention, actual byte owners, refusal before emission and exact replay.

`tests/test_hia_module_aarch64.py` exercises explicit target dispatch, retained cross-module calls, exact A64 object bytes, package locks and CLI selection, multi-target receipt readback, target restrictions, returned-loan and effect refusals, and deadline-bound publication. These hosted checks do not by themselves execute an AArch64 program.

These records are typed compatibility evidence, not executable authorization tokens, machine proofs or claims of absolute safety.

## Original module source positions

The mapped SDK shares the ordinary link implementation. It captures original immutable UTF-8 bytes, obtains positions through the explicitly selected position route and calls the existing module graph exactly once. The graph's original function inventory supplies the source module, source function and actual linked name. No second resolver reconstructs imports. The map binds the original wrapper, linked canonical Core, target and original native graph input, result and image.

The `hepta.hia.module-source-map.v1` nodes retain global linked function indexes, block IDs, value definitions and uses, terminators and resolved call targets. Each node has the original wrapper JSON pointer, UTF-8 byte range, one-based Unicode line and column, namespace and source function where applicable. A renamed internal function still points to its original function-name token. A resolved call points to the original alias token while recording the actual linked target. The synthesized `core_workspace` module records all original namespace tokens rather than claiming one source spelling.

Whole-Core refusals retain their original error code, message and structural context. When the same materialization has a source origin, the mapped SDK adds the exact original position and related loan definitions. It does not rerun the graph or verifier to manufacture a successful map after refusal. Syntax, graph or target failures keep their own rejection semantics; a failed location binding never replaces a Core error with acceptance.

The shared source-map publisher supports complete module-map pages with a 256 KiB bound including JSON framing. Mapping leaves canonical Core and the ordinary link receipt unchanged.

With `complete=True`, every declared interface target retains its own original token, span and `module_declared_target` relation to that interface. The selected target must occur in every interface. Only its declaration receives a `module_target` relation to the active wrapper target; another declared target remains metadata for that declaration and is not marked as compiled. The same complete graph retains signatures, effects and returned-loan origins from the single native graph call.

The operator-selected three-owner Typed MCP producer publishes the same module-map index and complete pages through the candidate diagnostic artifact. Its existing hosted bounded JSON preflight supplies positions; graph, module object and linker remain the three selected native owners. Original SSA and loan refusals use the same materialization origins in their details artifact. A position failure preserves the original Core refusal, and an explicit incompatible JSON/position selection is reported as unavailable without loading another owner or falling back from that selection. Candidate replay retains the original map artifact and invokes no graph or byte owner. This does not expand the Typed producer's primitive-v8 scalar language or its compile-only authority.

The explicit position profile bounds the complete wrapper to 8 MiB, 262144 JSON nodes and depth 64. These are original-input limits, including wrapper nesting. A selected closed six-owner Core intake is refused before any extra position owner or graph entry. Its ordinary Core source-position lifecycle is a separate profile.

`ModuleSourceMapSourceTests` covers explicit selection refusal, detached discovery, changed origin/body rejection, unavailable-position refusal serialization and complete bounded pagination. `ModuleSourceMapNativeTests` compiles and uses actual HIA graph and JSON-position images, checks one graph invocation per mapped link, original escaped-key/CRLF tokens, function-name collisions, primitive versions, returned loans and original SSA/loan refusals. These are functional native component observations. The current-cold Typed Agent suite separately checks source-map page retrieval and original refusal locations through actual service requests and isolated installed one-request workers while forbidding an additional position image.
