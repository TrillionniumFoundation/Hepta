# Composite elaboration origins and object locations

The opt-in Core APIs observe the actual structural elaboration of standalone
composite v1/v2/v3/v4 input. They preserve the existing input schemas, nominal
resource rules, returned-loan contracts, primitive Core and ordinary object
bytes. The ordinary `verify_program` API continues to perform its existing
admission without collecting this sidecar.

## Explicit APIs

The lazy entries in `hepta.hia_core_api` are:

- `verify_composite_with_origin(program)`: return the ordinary immutable
  `VerifiedProgram` and a `hepta.hia.composite-elaboration-origin.v1` document.
- `validate_composite_origin(program, origin)`: perform actual elaboration and
  complete primitive admission again, then compare the supplied document with
  that fresh observation. A digest or plausible-looking row grants no admission.
- `emit_composite_machine_with_map(program, target=..., machine_plan=...)`:
  return the ordinary `HIAProgramMachine` and a separate
  `hepta.hia.composite-object-source-map.v1` document.
- `locate_composite_object_instruction(program, object_bytes, source_path, ...)`:
  repeat actual elaboration and emission, compare the exact supplied immutable
  object bytes, then return every generated primitive operation for one original
  source operation. At least one operation must have an observed nonempty range.

The structural profile is available from `composite_origin_profile()` and the
live language registry. Its inventory covers **functions, blocks, operations and
terminators**. It does not claim token-level origins for every JSON member,
parameter, operand or value definition. Original positions are structural JSON
paths. No original JSON line, Unicode column or byte span is inferred.

The input retains the ordinary bounded strict JSON decoding and structural
checks. Origin events are finite and the serialized structural sidecar is
limited to the declared `max_origin_bytes` value. Exceeding the observation
budget refuses the opt-in API; it does not change ordinary Core admission.

## Events from the actual elaborator

Each invocation owns its capture. The real elaborator records the primitive
objects it creates while processing the actual source containers. Final
projection requires the complete primitive inventory and the unchanged bytes
of every recorded node. A new, missing, repeated or subsequently changed
primitive object cannot obtain an origin by resembling an existing object.
Generated function or value spellings are never decoded into source positions.

| Actual transformation | Origin representation |
| --- | --- |
| Source function and original block | The captured function or block JSON path |
| One source operation emits one or several primitive operations | Every actual emitted operation retains that source operation path |
| Record construction, unpacking, projection or other structural alias emits no operation | The source operation remains in `source_operations` with `no_primitive_operations` and an empty primitive-path list |
| Enum match creates tests, cleanup operations and additional blocks | The generated nodes are marked synthetic and retain the original terminator path |
| A task helper is shared by multiple requests | Helper nodes are synthetic, have no single primary source path, and retain all distinct triggering operation paths in encounter order |

The helper rule applies to the whole actual helper body. It does not choose one
caller as the location of shared helper code. The normal primitive call emitted
for each individual task operation still retains that operation's own source
path. Source-operation queries return that call's observed range and do not
attribute the entire shared helper body to every caller.

The sidecar binds exact original input bytes, canonical composite input,
admitted primitive Core and the elaboration implementation. Caller dictionaries
are detached by the existing input decoder. Byte/string input preserves its
actual UTF-8 spelling, escapes and CRLF in the input byte count and digest.
Equivalent JSON can have the same canonical input/Core while retaining a
different original-input identity.

## Selected owners

This version observes the actual hosted reference function and outer elaborator.
Existing explicit native type and task-helper selections retain their normal
roles; the capture records the actual results returned at those boundaries.
It does not replace any selected owner.

The current native full-function and outer protocols do not issue structural
origin events. When either is selected, the mapping API explicitly refuses with
`E_HIA_COMPOSITE_ORIGIN`. It does not run the hosted elaborator under a different
selection and attach those invented origins to native output. Native owner
construction and ordinary unmapped admission retain their original behavior.

## Refusal locations

An observed elaboration refusal retains its original exception code, message,
ordering and generated Core context. The optional `composite_origin` inside
the error location identifies the actual source container being checked.
The first-pass shape checks still run before later lowering and primitive
instruction checks.

When primitive admission refuses a generated program, the join uses the actual
checker context and captured primitive node inventory. Explicit indexes must
agree with their function/block identities. A checker-provided name without an
index is usable only when it uniquely identifies an actual retained inventory
member; diagnostic prose and generated-name patterns are never searched.
Unknown context, contradictory indexes or a node without an unchanged origin
event remain unlocated. A shared helper refusal remains synthetic and retains
all related triggering operations instead of inventing a single source point.

`program_diagnostic` preserves this structured context and the original
`source_sha256`/`source_bytes`. It does not infer line, column or token spans for
composite JSON. Malformed input that fails before a source container is known
keeps the ordinary refusal without a guessed path.

## Join to actual machine bytes

The object API renders the admitted primitive projection to canonical assembly
and uses the existing parser-normalization and per-emitter machine observation
path. It rechecks the exact primitive Core, every operation identity, the
emission order, final branch patches, actual ELF section table and exact object
bytes. Original composite paths and generated assembly spans remain distinct.

The returned machine's `input_sha256` identifies the admitted primitive
projection used by that emitter. The sidecar records it as
`machine_input_sha256`, separately from the original composite byte identity
and `canonical_input_sha256`. Core and object bytes agree with ordinary direct
composite emission; these distinct source identities are not relabelled.

The current target is `x86_64-unknown-linux-gnu`, with ELF64 ET_REL `.text`
section offsets and object-file offsets. Ranges are zero-based and
end-exclusive. An operation such as `loan.end` that emits no bytes has
`status: no_code` and no address. A structural alias that emits no primitive
operation also receives no address.

The existing emitter exclusions remain explicit: prologues, terminators,
padding, wrappers and trap stubs are not assigned inferred instruction ranges.
Objects can retain unresolved PLT32 relocations. Shared-library offsets,
virtual/loaded addresses, linker/loader observations and backend refinement
proofs are separate contracts.

The query accepts equivalent current JSON when it reproduces the exact supplied
object and reports that current input's byte identity. A previously published
sidecar, however, only validates against its exact original input identity and
fresh elaboration. Foreign, stale, incomplete and relabelled observations refuse.

## Scope and functional controls

`tests/test_hia_composite_source_origins.py` covers complete structural
inventory, one-to-many expansion, zero-operation aliases, shared task helpers,
partial records, v4 returned loans, original refusal order, Unicode/CRLF input,
unknown checker context, metadata revalidation, changed source/primitive nodes,
same-object byte comparisons and independent concurrent captures.

The native full-function/outer refusal mocks in that test are protocol-boundary
unit controls. They are not native owner installation, cold-selfhost or MCP
qualification evidence. The object comparisons use actual direct ELF emission
for the existing stored-loan, enum-owner, task and partial-record corpora.

These APIs do not extend nominal cross-module linking, target ABI support,
package resolution or MCP producer formats. The existing module interfaces
continue to require explicit primitive Core. Mapping documents grant neither
Core admission nor execution authority.

## Explicit composite providers inside a primitive module workspace

The separate opt-in API
`hepta.hia_core_api.emit_composite_module_workspace_machine_with_map` accepts
the unchanged typed workspace plus `composite_sources={module_index: original_json}`.
An index names the actual module array occurrence, not a namespace lookup.
Each selected provider must be closed and its actual admitted composite
expansion must equal that workspace module's complete `schema`, `module` and
`functions` projection. Original foreign ABI exports are retained in the map
and remain separate from module-visible exports. Open composite imports and
nominal cross-module types are not introduced.

The API runs the existing native graph once and captures one actual object
emission. It joins the complete expansion inventory to the same native
materialization's module paths, then to generated and canonical assembly spans
and actual object ranges. Generated function names are never decoded. The
original primitive module map is retained unchanged as `module_object_map`;
unselected primitive modules keep their original structural paths there.
The new sidecar schema is `hepta.hia.composite-module-object-source-map.v1`.

`locate_composite_module_object_instruction(workspace, object_bytes,
module_index, source_path, composite_sources=..., native=..., target=...)`
rebuilds and checks the complete supplied object before returning all direct
primitive ranges for that original operation. Shared helper operations are
returned separately as `related_nodes`; they remain synthetic, have no primary
source path, and keep every triggering source occurrence. Erased and zero-byte
operations still have no invented location.

Workspace bytes, each original composite input, admitted primitive projection,
native graph input/result, linked Core, normalization provenance, machine plan
and object bytes retain separate checked identities. The existing normalization
parser maps are rechecked against the same generated text without another
workspace resolution or object emission. Composite input totals and the sidecar
remain bounded by the existing workspace byte limit. A wrong module index,
different primitive projection, unsupported owner without origin events,
incomplete observation, changed object or inconsistent normalization refuses.

`tests/test_hia_composite_module_source_map.py` covers the actual imported
provider path, one-to-many enum expansion, shared helpers, original resource
corpora, module/machine order, original and canonical spans, CRLF and Unicode
identity, changed inputs and object bytes, and refusal before native entry.
These are object-source observations, not loaded addresses, execution authority,
backend refinement proofs, a new MCP format or a new package/ABI contract.

## Original JSON positions

The explicit [original JSON source-span APIs](HIA_JSON_SOURCE_SPANS.md) join
retained structural occurrences to the caller's exact UTF-8 JSON value spans.
Their companion preserves the existing object map, module/composite domains,
normalization observations and complete admission; the structural APIs above
keep their original results. Workspace and selected composite input texts
remain separate source documents.
