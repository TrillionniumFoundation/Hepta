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

hepta.hia.module-workspace.v1 is an explicit wrapper containing modules and their contracts. The deterministic adapter returns both this wrapper and an evidence report. Legacy producers keep their original wire. This is not a silent schema reinterpretation or a change to the existing Typed producer format.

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

This version supports only x86_64-unknown-linux-gnu. An interface must list supported targets and the caller must choose a target explicitly. Unsupported targets are rejected before native graph invocation or output publication.

Build supports object and shared output through the existing direct backend. The receipt binds the exact linked Core, interfaces, native graph observation and artifact. It does not claim independent machine refinement or native execution authority.

The administrator-selected Typed workspace producer accepts the explicit
`module-workspace-json.v1` MCP import. The caller retains the original
`hepta.hia.module-workspace.v1` bytes and uses the matching format. Admission
checks the declared interfaces against the same native graph invocation that
materializes the canonical Core. A build retains the outer module document,
the exact deterministic `core-workspace.v1` projection, the original interface
receipt, all module source/packet/object bytes, and the unexecuted ELF.
The existing `core-workspace-json.v1` input and its v1 receipts keep their
original meaning. See [the installed Typed route](HIA_AGENT_TYPED_WORKSPACE_ELF_V1.md).

This installed route has the existing finite scalar limits: Linux x86-64,
primitive v8 scalar bodies, up to 64 modules, and an explicit zero-argument
scalar public entry. It does not extend that native object profile to the
borrowed/resource operations accepted by the wider Core interface API.
[Local package manifests and exact locks](HIA_MODULE_PACKAGES.md) capture a
bounded project directory and deterministically emit this same module wrapper.
They use an explicit local API; MCP imports still receive captured wrapper bytes.
Nominal cross-module types, additional target ABIs, remote package distribution
and mobile execution remain separate work.

## Functional checks and CI environments

ClosedModuleInterfaceTests in tests/test_hia_module_interface.py covers closed-module admission, deterministic parameter-position contracts and mismatch rejection. It requires ordinary Python.

NativeModuleInterfaceTests builds the unchanged HIA native module graph through the actual compiler seed and uses it for real linking. It needs Linux x86-64 and a GNU-compatible linker, but no prebuilt cold artifact. This is a functional native-graph check, not a cold self-hosting claim.

Native tests cover old/new wire equivalence, one observed graph run, namespace and import/export checks, target rejection before effects, actual call type/effect rejection, direct object/shared output and valid cross-module returned-loan behavior in v8 and v9. One optimized-Core alias test also needs pinned Z3 4.15.4. Native execution uses small arithmetic or correctly bounded borrowed-buffer examples.

These records are typed compatibility evidence, not executable authorization tokens, machine proofs or claims of absolute safety.
