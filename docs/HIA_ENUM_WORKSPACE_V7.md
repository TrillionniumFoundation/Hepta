# Workspace v7: non-generic enums across HIA modules

## Scope

This is a separate development input, `hepta.hia.core-workspace.v7`.
It connects the existing `hepta.hia.composite.v4` enum semantics to the
native multi-module path. The v2/v3 typed, v4 resource, v5 returned-loan and
v6 chain owners retain their exact sources and version refusals.

Existing HIA already has a module graph, nominal records and enums, resource
and loan checking, typed workspaces, a native Core compiler and bounded ELF
linkers. The new feature is the missing enum binding in this workspace entry;
it is not a claim that those earlier features were absent.

## Language boundary

Each module retains its explicit core, imports, exports, type imports and type
exports. A declaration is either an acyclic non-generic record or an enum.
An enum has 1..32 named variants with fields. Across all variants it has at
most 16 field occurrences, retaining the existing per-declaration transport
bound. The shared 128 declarations, 2048 total fields, 512 flattened slots,
32-level layout depth, 16 parameter and 6 return occurrence/slot limits,
8 MiB JSON and existing private workspace/image bounds remain in force.

The layout is the existing nominal layout: one `u32` tag followed by the
payload slots of **every** variant in declaration order. It is not a largest-
variant union. A zero-payload enum therefore occupies one internal slot.
The type policy includes this tag in nested layout and signature limits.
Public entry exports retain the original scalar ABI; an enum cannot be
exported as an unchecked integer merely because its layout has one slot.

Field types use the current v6 scalar, buffer/view, chain and nominal
vocabulary. The complete nominal owner remains responsible for enum payload
ownership and loan rules. A stored loan in an enum is still rejected by the
existing composite contract. A moved owner, incomplete match, duplicate
variant or within-variant field name cannot bypass that owner. Field names
may repeat across different variants. Imported aliases retain the original
declaration identity; equal layouts from different modules remain distinct.

Generic instantiation, task declarations and an expanded public resource ABI
remain outside this new workspace entry.

## Actual owners

Three new HIA sources own enum-aware facts, types and materialization:

- `examples/hia_bootstrap/core_enum_workspace_json.hepta`
- `examples/hia_bootstrap/core_enum_workspace.hepta`
- `examples/hia_bootstrap/core_enum_workspace_materializer.hepta`

They use distinct `HIATYP07` / `HIATYR07` markers and separately named
manifest schemas. The function graph, v6 entry projector and primitive
admission are explicitly reused unchanged. The mandatory complete nominal
executable checks the exact materialized composite before erasure.

`hepta.hia_enum_workspace_json_native.link_enum_workspace_json` takes
immutable JSON bytes plus six exact native owner objects. It retains all
original source/image checks and terminal readback. The host bounds and
transports bytes; it does not decode a user JSON value graph, resolve types,
lower nominal operations or produce machine instructions.

The first slice uses the existing host byte orchestration between those
owners and the complete nominal executable. It does not silently select v7
from a v6 document, expose a new MCP tool or claim a copied single native
coordinator.

## Build and acceptance

`tools/build_hia_enum_workspace.py` requires an original admitted cold
report and physical compiler generations. It compiles six explicit source
images through that compiler with the original per-compile 20-second and
1 MiB bounds. The report separates the compiler's admitted input domain from
the new component source captures. Compiler cold admission does not grant
new-language, whole-checkout, package or deployment qualification.

Acceptance must observe the complete new byte path: raw JSON, enum facts,
type policy, function policy, materialization, mandatory nominal admission,
entry projection, primitive admission, native object production/linkage and
an independent machine-code consumer. Existing source-only controls or
reference expected values are not a substitute for that execution.

The first source snapshot has no new native acceptance claim. Any later
receipt must name its exact source, component images, nominal selection,
input bytes, output Core/object/shared bytes, consumer and process outcome.
