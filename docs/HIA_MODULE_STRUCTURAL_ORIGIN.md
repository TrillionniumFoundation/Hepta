# Native module structural origins

Select `include_provenance=True` on either
`hepta.hia_core_module_graph_native.link_workspace` or
`hepta.hia_core_api.link_module_workspace` to receive a
`structural_origin` record beside the original linked-Core receipt.
The typed API still requires its explicit `target` and native graph.

```python
checked, receipt = link_module_workspace(
    workspace, native=installed_graph, target="x86_64-unknown-linux-gnu",
    include_provenance=True,
)
origin = receipt["structural_origin"]
```

The default is `False`. Existing receipts and the five-element public
`encode_workspace` return tuple retain their shape and values. The native
fact packet is unchanged. The option requires a real bool; integers, strings
and null are rejected before native invocation. The module interface profile
publishes the API, schema and explicit selection.

## Actual materialization

The encoder captures module/local-function indexes while building its
original flat function inventory. The materializer records each function,
block, operation and terminator as its copied nodes enter the linked Core.
A source path such as
`/modules/1/core/functions/2/blocks/0/ops/4` maps to
`/functions/5/blocks/0/ops/4`. These are array indexes, independent of function
names, import aliases and the native graph's dependency order.

Every `calls` row retains the same operation paths, `native_call_index`,
`native_target_function_index`, `provider_source_path` and
`provider_linked_path`. It uses the exact native result entry used by that
call's callee substitution. No second resolver or name-based join runs.

## Bound identities and complete inventory

The schema is `hepta.hia.core-workspace-origin.v1`:

- `source_schema` and `workspace_input_sha256` bind the actual public API input.
- `materialization_workspace_schema` and
  `materialization_workspace_sha256` bind the legacy materializer input.
- `native_graph_input_sha256`, `native_graph_result_sha256` and
  `native_image_sha256` bind this graph invocation.
- `linked_core_sha256` binds the admitted linked document.
- `nodes` includes all functions, blocks, operations and terminators;
  `inventory` counts them, call sites and total nodes.

Legacy source and materialization identities are the same. The typed wrapper
binds its original typed JSON separately from its projected legacy JSON.
Its projection preserves each module's Core arrays, so paths remain valid
while the two input digests remain distinct. It retains one actual native
graph observation.

The record is returned only after whole-Core admission and, for the typed
wrapper, interface comparison succeed. Native visibility/cycle failures,
Core resource/type failures and returned-loan contract mismatches retain
their original errors and do not publish provenance.

## Scope and controls

This is structural origin. `source_byte_spans` and `machine_locations` are
false. It does not locate assembly/JSON tokens, trace composite normalization,
emit code, or describe ELF/load addresses. The separately selected module object map joins on
the exact linked Core digest and paths. See HIA_MODULE_OBJECT_MAP.md for its
actual ELF64 ET_REL operation ranges and generated assembly spans. Loan operations keep their structural
paths without an inferred byte range.

Nominal linking and package resolution retain their existing restrictions.
This receipt grants no MCP, native workspace release, refinement or
production qualification.

`tests/test_hia_module_origin.py` builds the unchanged graph with the actual
HIA compiler seed. Controls cover default receipts and complete inventory,
same names/public-name capture, array versus topology order, typed/legacy
identity separation, returned loans and failures without publication.
This is functional native-graph coverage, not cold self-hosting.
