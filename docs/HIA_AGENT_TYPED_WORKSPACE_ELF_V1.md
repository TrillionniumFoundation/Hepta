# Agent Typed workspace ELF delivery v1

The explicit operator profile is
**hepta.hia.agent.typed-scalar-workspace-elf.v1**.
It connects the existing finite Typed graph, module-object and ELF-linker owners
to the ordinary twelve-tool Agent interface. It produces an **unexecuted ELF**.
It does not enable evaluation, adoption, rollback, slot use or a machine-code
proof. An installed profile and a source change are not qualification results;
record qualification for the exact source, catalog, worker and owner identities.

## Selection and authority

The administrator supplies all seven fields together, or omits all seven:

| Field | Meaning |
| --- | --- |
| typed_scalar_workspace_profile | The exact profile above |
| typed_scalar_workspace_graph_manifest | Fixed HIA workspace graph manifest |
| typed_scalar_workspace_graph_manifest_sha256 | SHA256 of those exact bytes |
| typed_scalar_workspace_object_manifest | Fixed Typed scalar object manifest |
| typed_scalar_workspace_object_manifest_sha256 | SHA256 of those exact bytes |
| typed_scalar_workspace_linker_manifest | Fixed HIA ELF linker manifest |
| typed_scalar_workspace_linker_manifest_sha256 | SHA256 of those exact bytes |

The worker uses the corresponding fixed hyphenated command-line flags.
Tool callers cannot supply or replace these fields. The original worker scope
admits only the three fixed graph/object/linker images, in that order, with one
common compiler SHA256. It refuses helper bundles, ambient helper manifests,
selfhost producers, ARM owner/proof selections and nested producer scopes.

The profile uses component
hia.scalar-module-slots.v1-linux-x86_64.
The graph, whole-Core admission, finite module and entry checks run on the real
workspace before any module object or link entry. Existing source-tree builders
keep their complete matching-source guards; an installed request uses the
separate fixed worker/catalog/backend and three-owner binding. A failed source
guard never falls back to the installed route.

## Learn the selected interface

1. Read hia_describe(section="manifest") and retain its actual catalog digest.
2. Read the returned catalog and profile artifacts, then the
   typed_workspace_elf_guide, examples and verification_examples resources
   through their exact issued references.
3. Confirm that the actual backend profile names this selection,
   codegen_backend=hia-native-typed-modules, executable output, the three
   identities and the common compiler digest. A component name typed into a
   caller argument is not an issued backend reference.

Selection and discovery do not call the Typed graph, object or linker entries.
Existing selected artifact-store helpers may perform their own storage operations.
Examples are data templates; discovery does not claim that they were admitted
or executed.

## Retain a compile-only context

Use hia_artifact to retain the original UTF-8 workspace bytes. Its document
schema is hepta.hia.core-workspace.v1 or hepta.hia.module-workspace.v1;
its entry selects a module. The declared module form additionally supplies
namespace, target, ordered types, effects and returned-loan positions for each
import/export. Use the matching explicit input format below.
Retain these separate JSON artifacts:

~~~json
{"schema":"hepta.hia.agent.compile-only-workload.v1","entry":"entry"}
~~~

Here the workload's entry selects an actual public **zero-argument scalar
function** in the graph's entry module. It is not the module name. This workload
has no cases, repetitions or expected execution results.

The objective uses artifact_bytes, exactly ["core_admission"] as its required
claims and no requested net-benefit conclusion. Retain an explicit cost policy;
unknown external costs remain null. Call hia_context with the discovered compiler
and target references, these artifacts, the existing budget fields and
baseline_program=null. The context does not reserve resources or grant execution
authority.

## Import and verify

Call hia_candidate with:

~~~json
{
  "kind": "import",
  "format": "core-workspace-json.v1",
  "source": "<the complete original workspace artifact reference>"
}
~~~

The source placeholder must be replaced with the complete issued artifact
object. The result's candidate is canonical Core, stored separately from the
original workspace. Service-issued metadata binds that Core to its context,
workspace, entry, graph receipt and current installed three-owner identities.
These are content and identity checks under the existing service/database
trust model. They do not claim protection against arbitrary privileged changes
to that authority.

For explicit consumer requirements, retain a hepta.hia.module-workspace.v1
wrapper and select format=module-workspace-json.v1. Each module supplies its
namespace, Core schema, targets, imports and exports; each signature supplies
ordered params/results, effects and return_loans. The discovery examples include
a complete two-module wrapper. Missing semantic fields are rejected.

The selected graph resolves this wrapper's deterministic legacy projection once
per admission. Declared contracts are compared with that actual graph and admitted
Core before the existing finite scalar framing checks. New declared-module
candidates use typed-workspace-candidate.v2 and typed-workspace-binding.v2. The
binding retains the original wrapper as workspace and the complete interface
receipt as graph_receipt; the diagnostic retains the projected_workspace and
source-map artifacts separately. Existing typed-module-workspace-binding.v1
records remain readable only with their original v1 candidate and complete old
field set. The same primitive-v8 scalar limits and compile-only operator
selection apply to both input formats; matching format text does not permit
mixing the v1 and v2 retained schemas.

The Typed route refuses assembly, raw standalone Core imports and patches.
Other producers continue to reject both workspace formats. To edit a workspace,
retain the revised original bytes and create a new candidate under an appropriate
fresh request key; never relabel a patched Core artifact as the old workspace.

For declared module interfaces, use `format="module-workspace-json.v1"` and
the original `hepta.hia.module-workspace.v1` input artifact. This selects the
deterministic adapter inside the already selected producer; it cannot select
an owner or grant execution authority. The native graph runs once per
admission, and contracts are compared with that invocation's actual resolved
functions. Unsupported targets are rejected before the graph; contract
mismatches are rejected before either byte-producing owner.

This form issues v2 candidate/binding/native/build records with an explicit
input format. They cannot be substituted for the legacy v1 records. Raw
whitespace changes also change the original wrapper identity even when the
deterministic projection and canonical Core are equal. Candidate/emit replay
retains the original wrapper and format.

Use hia_verify with the exact candidate/context, base_program=null,
subject={"kind":"core"} and claims=["core_admission"].
It repeats the graph/Core admission and checks exact canonical equality.
The receipt retains that actual observation and its original workspace binding.
It invokes no module-object or linker entry.

Core admission establishes the existing admitted-program predicate. Optimization
validation and final-byte refinement remain separate, explicitly selected proof
profiles. The Typed compile-only route retains its own unchanged proof boundary.
Encoding, equivalence, lowering-refinement and machine-plan requests
are refused.

## Emit and consume original bytes

Call hia_emit with the issued backend, the same candidate/context,
output_kind="executable", canonical lowering with the issued lowering reference,
and an exact retained Core-admission receipt.

The installed builder runs a fresh graph and compares its canonical Core with
the retained candidate **before** producing objects. It produces real module
objects, links those exact objects through the selected HIA linker and returns
an unexecuted ELF. It does not accept arbitrary prebuilt ELF objects or emit
fabricated import bodies.

The Agent build receipt uses hepta.hia.agent.build.typed-workspace-elf.v1 for
the legacy workspace branch and hepta.hia.agent.build.typed-workspace-elf.v2
for newly issued declared-module bindings. Retained module-v1 bindings keep
their original v1 build schema. Each build retains:

- the original workspace and canonical Core;
- each actual module source, packet and object;
- the original raw build.json and its decoded public-builder receipt;
- all three owner identities, their common compiler and installed
  worker/backend/catalog binding;
- the exact final ELF, entry, context, candidate and Core receipt references.

The legacy raw inventory is bounded to 64 modules, 196 files and 64 MiB aggregate
bytes. A declared-module build retains two additional files:
`module-workspace.json` is the original wrapper and `module-interface.json` is
the original completed interface observation. Its `workspace.json` is the
exact deterministic legacy projection consumed by the graph and module
framing. The v2 build record binds both source digests and that observation to
the same Core, owners and final ELF. This inventory has at most 198 files and
the same 64 MiB aggregate bound. It is a multi-object receipt; no first object or archive is relabeled as
the complete build. Generated files are never executed by this route.

A failed publication is not a successful build. Available raw bytes and a
diagnostic are retained; a failed private build directory is kept for custody.
A diagnostic states partial capture if complete capture was not possible.

Reuse a request key only with identical arguments. Completed emit replay checks
the retained original bytes, full installed binding and current selection;
it does not reissue graph, object or linker entries. Core-verification replay
can revalidate the original workspace within its original context deadline,
while returning the retained original observation. An unknown original request
remains an observation task under its original identity, never a reason to
launch another build.

## Installation and qualification limits

The package resource inventories must include this guide, all three native
sources and the new Python adapters. Official catalog generation and Runtime
catalog synchronization must consume the actual generated bytes, not a hand
edited expected digest. The Rust provider must bind the seven operator fields,
actual installed worker/backend/catalog identities and the result selection.

Source controls, actual installed API/worker/MCP paths, exact Runtime compilation
and matching-source native qualification remain distinct gates. A passing parent
or a matching component schema does not qualify a new pairing. This route does
not activate defaults, launch the ELF or provide slot authority.
