# Experimental typed Core workspace v2

This is an isolated development extension based on F4
`017242f1b0464149237165772a1d83fb01fbe3ca`. It does not change workspace v1,
its refusals, the published F4 source, the compiler's limits, or a release
qualification. Native compilation and semantic controls must be recorded
separately from source authoring and transport checks.

## First semantic slice

The new document schema is `hepta.hia.core-workspace.v2`. A workspace has exactly
`schema`, `entry`, and `modules`. Each module has exactly `core`, `imports`,
`exports`, `type_imports`, and `type_exports`. Its core has exactly `schema`,
`module`, `types`, and `functions`, and uses `hepta.hia.composite.v1`.

A type declaration has `name`, `params: []`, `kind: "record"`, and `fields`.
Each field has a name and a scalar type. Zero through sixteen fields are
supported. Scalar types are `u8`, `u16`, `u32`, `u64`, `usize`, `i8`, `i16`,
`i32`, `i64`, `isize`, `bool`, and `unit`. A unit field occupies one primitive
slot. An empty record occupies zero slots and still has its own nominal
identity. Generic, nested, recursive, resource-bearing, enum, partial-record
and task declarations are outside this initial version.

An import is `{ "alias": string, "module": string, "symbol": string }`.
Function imports and type imports use separate namespaces. A type import must
name a local declaration in its target module that is explicitly listed in
that module's `type_exports`. Re-export of an imported alias is not supported.
Every exported library function's nominal signature must refer to a type
exported by the type's original declaration module. An intermediate function
module need not, and cannot, re-export its imported alias. Unused exported
signatures are checked too. Opaque private-type interfaces are outside this
first slice; private non-exported helpers may use private records.
An alias must not collide with a local declaration, another type alias, or any
primitive type name, including resource names. Type exports and function
exports are checked even when no other module uses them. Every declared
function and every type occurrence is checked, including unused declarations,
unused imports, dead blocks and uncalled functions.

The type owner identifies a declaration by its module and local declaration
occurrence. Within one captured workspace, the wire identity is `4096 + i`,
where `i` is its declaration inventory ordinal. This is a capture-local
identity, not a globally stable package identifier. Two declarations remain
different when they have the same spelling, same field layout, or both have
no fields. All aliases of one exported declaration receive the same identity.

The module dependency graph contains both type-import and function-import
edges. The owner rejects cycles in their union, including cycles that are
invisible in either edge set alone. It returns the stable lowest-index-first
dependency order. This profile deliberately does not introduce recursive
module groups.

Only the entry module's function exports become public primitive Core exports.
Other modules' function exports grant import visibility only. Public names
are preserved. The existing native scalar ABI is retained: scalar parameters
except `unit`, zero or one scalar result (a `unit` result is allowed), and no
record parameter or result, including empty records. Internal functions may
carry nominal records and retain the existing sixteen scalar parameter slots
and six scalar result slots after lowering. The compiler remains responsible
for its other existing instruction, block, effect and emission constraints.

## Owners and host responsibilities

1. The host captures one bounded immutable JSON document and transports every
   original name/type spelling. It checks framing and allocation bounds; it
   does not compare type names, resolve aliases, infer visibility, or assign
   nominal identities.
2. `core_typed_workspace.hepta` decides declarations, aliases, visibility,
   all type-reference bindings, scalar public signatures, and the combined
   dependency graph. It returns only inventory indexes and identities.
3. The unchanged `core_module_graph.hepta` decides local/imported function
   calls and function visibility from the same captured declarations. The
   bridge requires both owners to agree on entry and public function indexes.
4. The host mechanically copies declarations, substitutes the returned type
   identities and function targets, and preserves public names. It passes the
   complete composite document to the existing complete **native** nominal
   admission process. That owner checks nominal call/return/operation identity
   before lowering erases layouts. No Python elaborator is a fallback.
5. The bridge replaces the nominal lowerer's automatically selected exports
   with the native workspace entry-only selection. The complete native
   primitive owner then admits these exact final Core bytes. It is mandatory.

The bridge returns unpublished primitive Core bytes and a scoped receipt. It
does not publish files, assemble machine code, grant a `VerifiedProgram` from
a cached marker, or claim a native-only workspace pipeline. Host JSON parsing,
fact transport, materialization and process/file custody remain trust
dependencies. A native component test is not a fresh cold build of this new
source and is not a proof of the whole language.

At use, each in-process image's admitted source digest must equal a fresh
descriptor-bound capture of that owner's expected HIA source. All three
captures are reread after success or refusal, including physical identity;
the receipt names these three sources and image identities. The complete
nominal process retains its own existing source selection and terminal checks.
This is not a claim that every host module or the entire environment is pinned
by this API. `nominal_timeout_seconds` applies only to that existing nominal
process. A caller still needs an external process owner/deadline around the
whole native component, including the two in-process policy calls.

## Wire `HIATYP02`

All integers are unsigned little-endian 64-bit words. The 128-byte header is:

| Word | Meaning |
|---|---|
| 0 | Literal bytes `HIATYP02` |
| 1–9 | modules, declarations, type imports, type exports, type occurrences, functions, function exports, function-import edges, record fields |
| 10 | String byte count |
| 11–12 | Entry name offset and length |
| 13–15 | Zero reserved words |

The nine tables follow in this exact order, then the original UTF-8 string
bytes. Each string occurrence has its own range; interning is unnecessary.
The owner validates ASCII identifier spelling, the 96-byte name limit, and
the reserved `__hia_` prefix before performing any comparisons.

| Table | Words in a row |
|---|---|
| Module | name offset, length |
| Type declaration | module index, name offset, length, kind offset, length, first field, field count |
| Type import | origin module, alias offset, length, target module offset, length, symbol offset, length |
| Type export | module index, name offset, length |
| Type occurrence | module index, type offset, length |
| Function | module index, name offset, length, first parameter occurrence, parameter count, first result occurrence, result count |
| Function export | module index, name offset, length |
| Function-import edge | origin module, target module offset, length |
| Field | declaration index, field name offset, length, type-occurrence index |

Field occurrences form the first `field_count` rows of the occurrence table.
The owner requires exact contiguous declaration field coverage, matching
declaration/context indexes, and each field's occurrence index equal to its
global field ordinal. Function signature ranges are later in the occurrence
table. The transport also includes all block parameters and operation `out`
types. The complete nominal owner independently checks the resulting full
function grammar and semantics.

Allocation bounds are 8 MiB input, 1024 modules, 128 declarations, 4096 type
imports, 128 type exports, 65536 type occurrences, 128 functions, 128 function
exports, 4096 function-import edges and 2048 fields. These are a bounded new
profile, not an increase to the existing 128-function, 1536-block or
8192-instruction native compiler limits. Type-only empty modules are allowed;
the whole workspace must contain at least one function. An empty public export
selection can be represented as unpublished Core but grants no public emitted
entry; the unchanged emitter's export requirements still apply.

## Result `HIATYR02`

Success returns an 80-byte header followed by five arrays. Header words are
magic, module count, declaration count, type import count, type export count,
occurrence count, function count, function export count, entry module index,
and one zero reserved word. Arrays are module order, declaration identities,
type-import identities, occurrence identities, and public function indexes.

Scalar identities 1–12 correspond to the scalar list above. Declaration
identities are `4096 + ordinal`. A function-export row outside the entry
module has public index `2**64-1`. The bridge validates result lengths,
headers and index ranges; these are wire checks, not a second resolver.

Scratch is private to one call. The owner clears it before use and writes no
public output until every check succeeds. Every refusal, including a late
cycle, must leave the supplied output buffer unchanged. The return value is
the exact result size on success, or one of the following status codes.

| Code | Refusal |
|---|---|
| `ffffffff` | Malformed facts or identifiers |
| `fffffffe` | Insufficient output/scratch |
| `fffffffd` | Duplicate module |
| `fffffffc` | Duplicate local type |
| `fffffffb` | Declaration shadows primitive type |
| `fffffffa` | Duplicate record field |
| `fffffff9` | Non-scalar record field |
| `fffffff8` | Type alias collision |
| `fffffff7` | Missing imported module |
| `fffffff6` | Missing imported local declaration |
| `fffffff5` | Private imported type |
| `fffffff4` | Invalid local type export |
| `fffffff3` | Duplicate type export |
| `fffffff2` | Unresolved type occurrence |
| `fffffff1` | Combined dependency cycle |
| `fffffff0` | Missing entry module |
| `ffffffef` | Invalid local function export |
| `ffffffee` | Duplicate function export |
| `ffffffed` | Public signature outside original scalar ABI |
| `ffffffec` | Flattened internal signature slot bound |
| `ffffffeb` | Duplicate local function |
| `ffffffea` | Unsupported declaration kind |
| `ffffffe9` | Exported signature exposes an unexported nominal declaration |

The function graph and complete nominal/primitive owners retain their own
existing refusal protocols. In particular a same-layout cross-module nominal
mismatch is expected to pass name binding and fail the nominal semantic
owner; it must never be tested only after scalar erasure.

## Required development evidence

The first native component must compile the actual generated HIA bytes with a
pinned existing native compiler and record all source/compiler/image hashes.
It must cover ordinary and empty record identity, multiple aliases of one
origin, same-spelling/same-layout distinct origins, privacy and re-export,
unused declarations/references/imports, mixed type/function cycles, entry-only
exports, scalar ABI refusals, malformed/truncated wire, insufficient buffers
and unchanged output on refusal. It must call complete native nominal and
primitive owners for end-to-end cases and demonstrate that omission of each
owner refuses. Existing v1 positive/negative controls remain separate and
unchanged. Test budgets are new explicit component limits; no old gate is
relaxed and no published source gate inherits this development result.

The fixed first component plan contains 68 explicit examples (22 expected
acceptances and 46 expected refusals) plus 9 native/transport custody controls.
The independent test fixture includes the complete input facts and expected
typed result bytes; the oracle which authored those expectations is never
imported by the production bridge. All 66 examples that pass framing must
execute the HIA type owner, and every expected whole-workspace acceptance must
continue through the native function, nominal and primitive owners. The two
framing refusals do not claim native semantic execution. A strict runner
requires all 77 methods, with no skip, expected failure or unexpected success.
This describes the planned acceptance domain, not an already passed run.

`tools/build_hia_typed_workspace.py` is explicitly a development entry point.
It accepts one existing native compiler with an explicit SHA256 pin and uses
the original disposable `compile_stage` invocation and its 20-second limit.
It does not build a seed or use a host machine-code emitter. Reusing a prior
compiler or an unchanged nominal owner does not qualify this new workspace
source for a fresh cold build, default installation, self-host closure or a
release. Those larger claims require their own complete source-bound gates.

## Development fixture correction after the first native run

The first actual native component compiled all three images with the recorded
existing native compiler, then ran all 77 methods: 53 ok and 24 errors. Every
error was the existing nominal reader rejecting the new fixture's ret.args;
the supported return schema is ret.values. Those original failed records are
retained. The two distinct-record call-argument negatives already returned
E_HIA_CALL: nominal call argument types differ. The unused return mismatch
only reached a format refusal in that run and was not a nominal-return proof.

This revision changes return fields in the test documents, retains all 68
semantic expectations and all typed/function wire and expected-type bytes, and
requires the two call refusals and one return refusal to match their exact
existing native diagnostics. It also saves all 66 actual initial type-call
facts/results before a later owner can fail. The original 77-method denominator,
all 9 controls, the HIA policy, mechanical bridge and compile/call limits remain.

The three-source terminal sweep starts only after all three initial source
admissions succeed. A refusal during initial source admission runs no native
owner and is not described as a completed three-source terminal sweep. This
revision remains unqualified until a separately identified complete native
component run finishes; it does not change any published source or cold status.
