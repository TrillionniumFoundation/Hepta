# Workspace v6 through the existing Agent tools

Use the explicit import format `typed-workspace-json.v6` with language schema
`hepta.hia.core-workspace.v6`. This is a separately selected native program.
The older `typed-workspace-json.v3` format keeps its original six-helper and
complete nominal-program contract. Selecting v6 does not reinterpret a v3
document, enable an arbitrary future version or grant execution permission.

## Discover the installed selection

Call `hia_describe` with `section: "language"` and
`language_schema: "hepta.hia.core-workspace.v6"`. The short language index
names the `typed_program_v6` resource. Read its issued artifact reference with
`hia_read`. The index contains separate issued references for this guide,
complete examples and the current Worker capability. Pages are bounded by
the existing 512–65,536-byte read contract; use the returned cursor, retained
digest and byte length to reconstruct the exact artifact.

The default primitive discovery table and its 72 KiB workspace are
unchanged. Typed metadata is published only by an explicitly selected typed
Worker. The default selection refuses typed discovery with
`E_HIA_NATIVE_UNAVAILABLE` before issuing a typed language profile. The v3 and
v6 indexes use the existing Service discovery metadata ports. The capability must report
`explicit_complete_program`, and the actual import must independently admit
the current Worker, all source/image identities and the selected product.
`unavailable_in_this_selection` has no reference-implementation fallback.

## Program shape and semantic limits

The document has the v6 workspace schema and explicit modules, imports,
exports, type imports and type exports. Each module uses `hepta.hia.composite.v4`.
Non-generic records have nominal declaration identity. Imported aliases keep
the declaring module's identity; equal field layout does not make two records
the same type. Record dependency cycles, unresolved or private type exposure,
invalid unused declarations and mismatched call or return identities are
checked by the selected native owners.

The finite v6 language adds the existing `chain` resource to the resource and
returned-loan record family. Ownership transfer, consuming operations, borrows
and loan returns use the existing composite and primitive contracts. A moved
owner cannot be used again, an owner cannot be consumed while borrowed, and a
local owner cannot be exposed through an invalid returned loan. `return_loans`
declarations, field origins and control-flow joins are native semantic input;
the Agent does not resolve or repair them in Python.

Only entry-module function exports survive the native projection. Public
entry parameters and returns remain in the original scalar ABI. The existing
16 parameter and 6 return occurrence limits and flattened-slot checks remain
in force; an empty record does not remove an occurrence limit. Individual
helper images retain their original 1 MiB cap. This format does not assert
support for generics, recursive record layouts, arbitrary effects, an expanded
public resource ABI or a whole-language machine-refinement proof.

## Import and inspect exact bytes

Read the complete example artifact. Its `input_utf8` is an exact canonical
workspace document, with byte length and SHA-256 listed alongside it. Register
that text through `hia_artifact` using the installed artifact profile. Keep the
full returned reference: `id`, `sha256` and `uri`. Freeze a context with actual
workload, objective and cost-policy artifact references as required by the
ordinary tool contract.

Use `hia_candidate` with a fresh request key and
`change: {"kind":"import","format":"typed-workspace-json.v6","source":...}`.
The tool accepts neither a manifest path nor a compiler, native executable,
selection override or caller-supplied authority. An administrator has already
pinned one explicit Worker profile. It binds the original complete v3 Worker
plus the v6 product manifest, compiler, cold report, source authority and
source contract. The product captures the same complete nominal executable
used by that Worker's original importer.

The native executable runs facts, types, functions, materialization, complete
nominal admission, entry export projection and primitive admission. Successful
stdout becomes the retained Core candidate. Diagnostics bind the exact input,
Core, product, current build, complete nominal authority and process closure.
There are no independent per-stage receipts unless the execution actually
produced them. A later Core patch does not inherit a workspace proof.

Inspect the candidate and its diagnostics with the ordinary issued references.
`hia_verify` and `hia_emit` retain their original context, candidate and
receipt-binding requirements. Object emission is not execution of that object.
Reusing an old verification receipt in a different context is forbidden.

## Refusal and operation identity

Semantic failure never publishes an empty successful Core. The native error
envelope preserves the stage, exact unsigned status bits and original nominal
diagnostic bytes. An issued details artifact retains that evidence. Process,
source, protocol or terminal-ownership failure does not grant native admission.

After an accepted or unknown operation, observe its original job and reuse its
original request key only with identical arguments. Do not infer termination
from a disconnected transport or a client timeout. The ordinary provider
retains cancellation and final-report authority. No documentation, discovery
record, component test or this source patch activates a production Worker or
qualifies an external MCP transport.
