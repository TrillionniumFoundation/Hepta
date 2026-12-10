# Agent access to typed workspace v3

This is an explicit development capability within the existing eleven HIA
Agent tools. Its source format is `typed-workspace-json.v3`, and its raw JSON
schema is exactly `hepta.hia.core-workspace.v3`. The language implementation
comes from the separately published development source
`0dd6168f0ac897f25cc1d6edb7e63a1e25e4966f`. This Agent integration has its own
source identity and qualification. The language component results do not
qualify a Worker installation, a whole release, or this Agent route.

## Discover the active installation

Call `hia_describe` with `section: "manifest"`. Read its issued `tool_catalog`
artifact and retain the exact catalog digest. Then request `section: "language"`
and `language_schema: "hepta.hia.core-workspace.v3"`. The response includes this
guide, the complete example artifact, and a typed workspace capability artifact.
Use `hia_read` to read every page you need; retain complete issued references.

This converged entry publishes typed resources only for an explicitly selected
complete typed Worker. The default native discovery table, bootstrap receipts,
and resource-role ABI remain unchanged. An unavailable typed selection refuses
with `E_HIA_NATIVE_UNAVAILABLE` before issuing a typed language profile. The
existing Service discovery metadata ports provide this separate typed index;
the default primitive discovery image is not extended with a v3 grammar.

The capability observation does not substitute for request admission. An
administrator must install the compatible native owners through the separate
operator profile `hepta.hia.typed-workspace-worker-bundle.v3`. Its original native-import Worker
base owns the importer. The profile pins all six typed role manifests and a
complete nominal program, including its 25 current sources, eleven semantic
images and five group manifests. The outer group and the Worker's captured
complete import executable must identify that same program. These nominal
groups are captured data; they are not injected as ambient selectors. A tool
request cannot choose executable paths, provide a helper
manifest, enable a shell, or replace the Worker authority.

The original import profile can retain its existing Core companion, Page,
scheduler and report bundles. The new profile captures only the fixed existing
base graph: Core companions lead to Page or v3 scheduling; Page leads to v1,
v2 or v3; v3 leads to v1 or v2; v2 leads to the v1 helper leaf. Every edge keeps
its complete manifest digest, and every original constructor still checks its
own source, image and runtime inventory. Unknown schemas, cycles and reversed
edges are rejected. Native emission reaches the original Store binding, then
the exact original Core companion/scheduler objects; the typed wrapper does
not replace those objects or authorize a hosted compiler fallback. The
installation must actually contain the backend required by its emit profile.

Older assembly and Core JSON formats retain their original meanings. A v2 or
v4 workspace submitted as `typed-workspace-json.v3` is rejected. No format is
silently inferred from a document, and no hosted type resolver is a fallback.

## Author the bounded language

A workspace has exactly `schema`, `entry`, and `modules`. Each module contains
exactly `core`, `imports`, `exports`, `type_imports`, and `type_exports`. Its
`core` contains `schema: "hepta.hia.composite.v1"`, a module name, type
declarations and functions. A record declaration has `name`, `params: []`,
`kind: "record"`, and named fields. A field type may be a supported scalar or
another record in an acyclic by-value graph. Imports explicitly name `alias`,
`module`, and `symbol`. Return terminators use `{"op":"ret","values":[...]}`.
Instruction results use `out`, and record operations retain their nominal types.

Records are identified by their declaring module and declaration. Aliases
preserve that identity. Equal layouts, equal names in different modules and
empty records do not make two declarations interchangeable. Both type and
function import edges participate in the module dependency graph. Every
declaration and type occurrence is checked, including unused functions, dead
blocks, unused exports and unreferenced records.

Only local declarations can be type-exported; aliases cannot be re-exported.
A public record cannot expose a private nominal field origin. An exported
function's nominal signature must name types exported by their origin modules.
Private helpers can use private records. These rules do not introduce opaque
public types.

The fixed bounds include 1,024 modules; 128 declarations and functions;
16 fields per record; 4,096 type imports and dependency entries; 65,536 type
occurrences; 2,048 field references; 96-byte identifiers; and 8 MiB input/fact
payloads. A record has at most 512 flattened scalar slots and depth 32. An
empty record has width and depth zero; a scalar, including `unit`, contributes
one slot. Repeated fields contribute separately. A record field contributes
one edge plus its target depth.

Internal signatures independently retain both the 16-parameter/six-result
occurrence limits and the 16/six expanded-slot limits. Empty records do not
bypass occurrence limits. Public exports come only from the entry module.
They accept scalar parameters excluding `unit` and return at most one scalar
or `unit` result. Records never cross this public machine ABI. Library exports
permit imports; they do not become public machine symbols. Enums, generics,
resource-bearing records, borrowed public entries and recursive by-value
records are outside this format.

## Import through the existing tools

Retain the workspace with `hia_artifact`, using the current catalog and actual
artifact profile. Inline UTF-8 text retains the existing 65,536-character cap;
larger source uses the existing administrator-authorized path capture within
the 8 MiB byte cap. A retained artifact is data, not admitted code.

Create the workload/objective/cost context through `hia_context`. Import with
`hia_candidate` using a fresh request key and:

```json
{
  "kind": "import",
  "format": "typed-workspace-json.v3",
  "source": "REPLACE_WITH_THE_COMPLETE_ISSUED_ARTIFACT_REFERENCE"
}
```

This is the `change` field, not a complete request. Replace the string with
the actual reference object and supply the actual catalog digest and context
required by the current catalog. The examples artifact contains a complete
three-module workspace; its reference instructions never grant fictitious IDs.
Observe an unknown request under its original key; do not create a replacement
operation to bypass an unconfirmed outcome.

The selected native pipeline captures the raw JSON, resolves complete type and
function facts, materializes the nominal program, performs complete nominal
admission before erasure, projects entry-only exports, and performs primitive
Core admission. Six in-process native roles and the same complete nominal
Worker authority are mandatory. The host transports bounded bytes and retains
artifacts; it does not parse the user's JSON into a semantic value graph or
resolve types, aliases, calls or exports.

Read the resulting diagnostics. They bind the original workspace bytes, exact
resulting Core bytes, native source/image identities, nominal authority and
executing bridge source identities. The result retains canonical Core as the
candidate. It does not claim a single-executable pipeline, a fresh cold build,
an activated installation, whole-language safety or a verified optimization.

## Verify and emit the exact resulting Core

Use `hia_verify` and `hia_emit` with their existing schemas and actually
supported profiles. Admission of a typed workspace does not prove behavior
equivalence, native refinement, absence of every possible fault or safe
external effects. Each proof must identify its exact subject and qualifying
checker. Machine emission retains the current direct backend and its own
receipt; it does not execute or adopt the artifact.

An ordinary Core patch produces a new subject. The original typed import
receipt does not transfer nominal source meaning or a proof to that edit.
Re-import modified typed source when that source-to-Core relation matters.
The existing evaluation, lease, generation, adoption and rollback rules remain
in force. This feature does not claim that agent optimization has a net benefit
or that it outperforms C++ or Rust.
