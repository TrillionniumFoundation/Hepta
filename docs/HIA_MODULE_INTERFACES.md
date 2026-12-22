# Explicit module interfaces over the native workspace graph

The explicit Core APIs add versioned typed interface records while retaining the existing hepta.hia.core-workspace.v1 wire and its native graph/linker. They do not add an evaluator or replace the graph's namespace, visibility or dependency rules.

## Public APIs

The lazy entries in hepta.hia_core_api are:

- describe_module_interface(program, exports=..., targets=...): admit a closed primitive Core module, then describe selected exported functions.
- validate_module_interface(program, interface): compare an explicit contract with the actual admitted module.
- adapt_workspace_interfaces(workspace, native=..., target=...): deterministically adapt the unchanged legacy workspace into a typed wrapper using the actual native graph's resolved providers.
- link_module_workspace(workspace, native=..., target=...): validate wrapper contracts against the same native graph observation, materialize the linked Core through the original implementation and require whole-Core admission.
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

## Targets and side effects

This version supports only x86_64-unknown-linux-gnu. An interface must list supported targets and the caller must choose a target explicitly. Unsupported targets are rejected before native graph invocation or output publication.

Build supports object and shared output through the existing direct backend. The receipt binds the exact linked Core, interfaces, native graph observation and artifact. It does not claim independent machine refinement or native execution authority.

## Ordinary Typed MCP input

The existing operator-selected three-owner Typed producer accepts module-workspace-json.v1 in addition to core-workspace-json.v1. This MCP path uses its existing primitive-v8 scalar subset, Linux x86-64 target, explicit zero-argument exported entry and unexecuted ELF output. The wider Core API supports additional primitive schemas and borrowed contracts independently; those capabilities do not expand this producer's native module-object profile.

The caller retains the complete explicit wrapper as an input artifact. Every imported and exported signature supplies parameter types, result types, effects and return_loans. Target and wrapper shape are checked before graph entry. The same actual selected graph invocation supplies the module resolution used for contract comparison and whole-Core admission. The original finite scalar framing and entry checks then run before either byte owner can be called.

The service retains the original wrapper, its deterministic core-workspace.v1 projection and the interface receipt separately. A typed-module-workspace-binding.v1 record binds these originals to the context, admitted canonical Core and exact installed three-owner identity. Candidate replay checks this retained binding without a graph invocation. Core verification makes a fresh graph/contract admission. ELF emission retains the existing builder and compares its fresh canonical Core, graph, module objects and final ELF with the original binding. Reading a completed build consumes the retained originals without recompilation.

The request cannot select a native owner, infer missing effects, change targets implicitly, or acquire execution authority. The twelve MCP tools remain unchanged. Language discovery reports the additional format and its finite producer scope; package filesystem resolution, lockfiles, nominal type linking and general target ABI support remain separate work.

## Functional checks and CI environments

ClosedModuleInterfaceTests in tests/test_hia_module_interface.py covers closed-module admission, deterministic parameter-position contracts and mismatch rejection. It requires ordinary Python.

NativeModuleInterfaceTests builds the unchanged HIA native module graph through the actual compiler seed and uses it for real linking. It needs Linux x86-64 and a GNU-compatible linker, but no prebuilt cold artifact. This is a functional native-graph check, not a cold self-hosting claim.

Native tests cover old/new wire equivalence, one observed graph run, namespace and import/export checks, target rejection before effects, actual call type/effect rejection, direct object/shared output and valid cross-module returned-loan behavior in v8 and v9. One optimized-Core alias test also needs pinned Z3 4.15.4. Native execution uses small arithmetic or correctly bounded borrowed-buffer examples. The current-cold Typed Agent tests separately exercise explicit module contracts through public requests and an installed one-request worker, including original source/projection retention, actual byte owners, refusal before emission and exact replay.

These records are typed compatibility evidence, not executable authorization tokens, machine proofs or claims of absolute safety.
