# Typed workspace v4: resource-bearing records across native modules

This is an isolated development specification. The preceding 209-method source
and its nested-record machine-code evidence are frozen and remain separate.
Nothing in this specification claims a new native execution, cold build,
installed package, single executable pipeline, or complete Core implementation.

## 1. The concrete missing operation

The existing complete nominal owner already represents a record's owned byte
buffers and retained read/mutable views. It checks record construction,
consuming unpack, field borrowing, ordinary calls, and the primitive ownership
and loan graph after nominal lowering. The current typed workspace v3 resolves
only the twelve original scalar names and other nominal declarations. It
therefore refuses a reader or writer record whose field is `buffer`, `readbuf`,
or `mutbuf`, even though those constructs exist in the underlying Core profile.

This change connects that existing semantic owner to native multi-module JSON
composition. A reader record can carry an incoming view and a cursor, and an
owning record can move through an imported helper. The workspace still delegates
all consumption, borrowing, effects, CFG, and lifetime decisions to the existing
complete nominal and primitive HIA owners. Python will not resolve resource
types, infer ownership, rewrite programs, or supply a semantic fallback.

## 2. Explicit version and permitted language

The new raw input schema is `hepta.hia.core-workspace.v4`. Its type, JSON-facts,
and materializer owners receive new `core_resource_workspace*` source paths and
explicit resource manifest schemas. The original three v3 owner sources, old
opaque entry and all 209 old methods stay unchanged. In particular the old
`test_unknown_future_schema_and_fact_version_are_refused` continues to reject v4
through the old entry. Old regression results are bound to old owners; they are
not relabelled as 209 tests of the new resource owners. Separate new controls
exercise the new owners' backward-version policy where applicable.

Every module still
uses `hepta.hia.composite.v1`. This workspace version does not select
`hepta.hia.composite.v4` or authorize returned-loan annotations. The latter is a
different, broader Core feature and is outside this change.

Each type is a non-generic record. Its fields may name any of the twelve prior
scalar types, `buffer`, `readbuf`, `mutbuf`, or another acyclic non-generic record.
Imported names refer to the original `(declaring module, declaration)` identity.
Aliases do not create identities. Identical field layouts do not merge them.
Empty records remain legal and have zero flattened width. `unit` remains one
internal slot. Every resource leaf contributes one existing capability slot;
the workspace does not reinterpret that slot as an unconstrained integer.

`chain`, generic types, enum/task/partial-record syntax, recursive by-value
records, and returned loans remain outside this workspace slice. The old raw
v1 rejection remains intact. Raw v2 and v3 retain their exact previous accepted
type vocabularies and refuse all three newly recognized resource names in every
type occurrence, including unused fields and private function signatures.

## 3. Native type facts and replies

The v4 type-facts marker is `HIATYP04`; its result marker is `HIATYR04`. Their
tables, sizes, ordering and reserved fields are unchanged from versions 02/03.
Only an input carrying marker 04 can resolve these additional primitive IDs:

| Workspace fact identity | Name |
| --- | --- |
| 1–12 | Original scalar mapping, byte-for-byte unchanged |
| 13 | `buffer` |
| 14 | `readbuf` |
| 15 | `mutbuf` |
| 4096 + declaration ordinal | Original nominal declaration identity |

These numbers are workspace transport identities. The materializer writes the
corresponding exact type names; it does not pass workspace numbers to a nominal
or machine-code type table. `chain` stays reserved as an identifier and remains
unresolved as a type in this profile.

The native JSON framer captures all type occurrences and both facts streams
from the same immutable raw JSON. It distinguishes v2/v3/v4 in private metadata.
The native materializer requires the result marker for the captured input
version, all original length/count/reserved-field/permutation checks, and the
version's exact primitive identity range. Every 02/03/04 cross-version reply
combination must be rejected. A result with a valid marker alone is not an
independent admission authority; normal callers must run the source-bound type
and function owners on the actual captured facts.

No new host JSON decoder, name resolver, type result decoder, or object-tree
materializer is introduced. The existing opaque byte bridge remains unchanged; a separately named resource
entry reuses its byte-only orchestration with explicit new source bindings.
The type owner writes only private scratch until every policy check succeeds;
any refusal leaves the caller's output buffer unchanged.

## 4. Identity, visibility, layout and public ABI

The complete declaration graph is checked, including all unused/private nodes.
All references resolve before layout. The same v3 iterative DAG computation
checks repeated field widths, longest depth and unresolved cycles; a resource
leaf counts as one slot. The memo remains in private scratch. The original
4096-plus-ordinal declaration identities are restored before publishing results.

Every type export must name a local declaration. An exported record's nested
nominal field origins must all be exported by their declaring modules. Every
exported function, including an unused library export, must use exported
original nominal identities in its signature. Imported aliases do not need and
cannot receive a separate re-export. A private function may use private types.

Only exports from the selected entry module become public machine-code exports.
An entry export may accept only the old scalar IDs 1–11; `unit` is not an input.
It returns zero or one result, with any result restricted to the old scalar IDs
1–12. Resource IDs 13–15, all records including zero-width records, and multiple
results are rejected by the type owner before materialization. A library's
exported resource-bearing function remains an internal function after linking.
Neither an alias, a zero-width type nor an export-selector change widens this ABI.

## 5. Ownership and borrowing authority

The complete composite is materialized with nominal identities still present.
The existing complete nominal executable must accept those exact bytes before
erasure. The following existing guards must remain observable in new cases:

* Constructing an owning record consumes its owning operands. Duplicating an
  owned operand, using an already consumed record, or silently abandoning an
  owned value is rejected.
* `record.unpack` consumes the record and transfers its original field
  capabilities. `record.get` cannot copy a linear owner or loan field.
* `record.borrow` must name a primitive byte-owner/view field with an exact
  `read` or `mut` mode and matching view result. A nested aggregate field is not
  a substitute for that primitive field. Existing root identity and parent-view
  relationships survive both field extraction and cross-module calls.
* An owner cannot be moved, dropped or returned while a conflicting loan is
  live. A mutable view cannot be aliased or accessed while a child view suspends
  it. A parent cannot end before its children. A callee cannot end a caller's
  incoming loan. Incoming loan-only records remain caller-owned views.
* Any returned type containing a loan is rejected in composite.v1, including
  unused functions. Owned records without stored loans can follow the existing
  consuming return/call contract.
* Required `alloc`, `read`, `write`, and `trap` effects and all original
  instruction signatures remain checked. Correct type resolution cannot excuse
  an invalid opcode, forged permission, missing effect, or lifetime error.

After nominal lowering the existing native projector restricts entry exports,
and the existing native CoreAdmission independently accepts the exact resulting
primitive.v6 bytes. No stage's successful facts or receipt substitutes for a
later stage. No host reference is used on this production path.

## 6. Existing limits, unchanged

The raw limit remains 8 MiB. There are at most 1024 modules, 128 type declarations,
128 functions, 16 fields per declaration, 4096 type imports, 128 type exports,
65536 type occurrences, 2048 fields, 4096 function-dependency occurrences, and
128 function exports. Identifier bytes remain 1–96 under the existing syntax.
Type depth remains 32; repeated flattened field occurrences count toward the
existing 512-slot layout limit. Function declarations retain both their original
16 parameter / 6 result occurrence limits and their expanded 16 / 6 slot limits.

The original authoring function/block/instruction caps are not increased.
Actual rendered counts will be recorded before execution. Native JSON private
state remains 128 MiB; its existing 128-byte primitive-name region accommodates
the fifteen names in fifteen 8-byte slots. Output and all transport limits remain
unchanged. Native compile calls retain their original 20-second limits, the
nominal call retains 30 seconds, and any later machine-code call retains 20
seconds. A new finite component budget and complete actual method inventory will
be fixed separately; they do not alter any existing workflow gate or budget.

## 7. Finite acceptance work to freeze before native execution

The original 209 methods and all prior fixtures remain byte-for-byte inputs
and run against the unchanged original owner contract. The resource component
records its separate source/image identities and actual method count; both
counts are kept distinct in reports.
New cases will include:

1. A three-module reader/writer/owner program, origin aliasing, nested resource
   records, an owning return/call, caller-ended incoming views, and a private
   resource-bearing helper. The final public signature remains scalar.
2. Same-layout different resource-bearing origins; a mismatched inner field;
   an unused malformed declaration or private signature; a public private-origin
   leak; and the old cycle/width/visibility rules applied to resource records.
3. Resource parameters/results at entry, v2/v3 resource occurrences, `chain`,
   version-mismatched replies and out-of-version primitive IDs.
4. Actual nominal/primitive failures for duplicate ownership, consumption,
   linear `record.get`, owner drop with a loan, conflicting mutable views,
   parent suspension, a returned stored loan, and missing required effects.
   Refusals must bind their actual stage and semantic diagnostic. A formatting
   error is not evidence for ownership or type rejection.
5. A single separately reviewed real machine-code path after native component
   acceptance: raw JSON through the native owners/frontend/compiler/emitter and
   native shared linker, then an actual scalar call with a fixed expected value.
   Allocation failure, if part of the example, receives an explicit valid branch;
   a failed allocator result cannot silently become a successful memory access.

The existing Python reference may generate/check independent expected results
inside test data preparation, with its exact source pins recorded. It cannot
produce the runtime linked program or replace any HIA owner. Full current-source,
prior-product, environment and process-owner seals will be part of the later
frozen component protocol. No new native execution is claimed by this document.

## 8. What this reduces, and what remains

This slice enables native module composition of the byte-owner and view-bearing
records needed by parsers, bounded buffers and compilation state. It removes a
specific typed-workspace admission gap in front of already implemented Core
resource semantics. It does not implement returned-loan summaries, arbitrary
recursive heap data, generics across modules, complete module initialization,
concurrency, FFI safety, or whole-language selfhosting. Host orchestration,
existing native image selection, the separate complete nominal executable, and
the original bounds remain explicit dependencies.
