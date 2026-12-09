# Typed workspace v6: owned chains across modules

This is a separate development entry based on
`a5669cc24b26e524a57a8487032cb6b14850d03f`. It adds new source paths and
versioned owners. It does not replace any v2, v3, v4, or v5 source or test.
The prior 319 methods continue to select their original owners, including
the v5 refusal of workspace v6. This document is the source review snapshot:
the new source has been rendered and the finite reference expectations have
been checked; new native execution remains pending.

## The implementation gap and the new boundary

The existing composite.v4 and primitive program.v8 contracts already contain
the owned `chain` primitive and its six operations. The compiler's existing
chain emitter uses the same allocation and ownership rules. In contrast,
the published v5 workspace type policy recognizes only primitive identities
1–15, and its materializer has no identity or spelling for `chain`. Thus a
valid composite chain program cannot pass that workspace entry. Increasing
an inventory limit would not supply this missing type binding.

The new byte API, `link_chain_workspace_json` in
`hepta/hia_chain_workspace_json_native.py`, requires the explicit schema
`hepta.hia.core-workspace.v6`. Every module still declares
`hepta.hia.composite.v4`. A new HIA framer emits `HIATYP06`, a new HIA type
owner returns `HIATYR06`, and a new HIA materializer preserves the admitted
chain occurrences. The primitive identity is 16. Identities 1–12 remain the
original scalars and unit; 13, 14, and 15 remain buffer, readbuf, and mutbuf.
No existing identity is reassigned.

The complete nominal profile must remain 4 and its primitive result must
remain program.v8. The host bridge does not decode a JSON value graph,
resolve names or field origins, flatten records, verify capabilities, or
emit code. It transports opaque bytes between the admitted native owners.

## Names, records, and public visibility

The input retains `entry` and `modules`, with each module carrying `core`,
function imports/exports, and type imports/exports. Records remain non-generic
and acyclic by value. A field can contain a scalar, an existing resource,
another admitted record, or the newly transported chain primitive. A chain
is one opaque owned slot; its runtime list structure is not permission to
make recursive by-value record declarations.

Nominal identities remain the origin module and original declaration.
Aliases preserve that identity; equal layouts from different declarations
remain unequal. Every declaration, field, signature, block parameter and
instruction output is checked, including unused private functions and
declarations. Exported signatures and fields retain their declaration-origin
visibility checks. An alias is not a new declaration or an alias re-export.

Only grammatical type and function-reference occurrences are renamed.
Ordinary field names, SSA names and the `param`/`fields` strings inside
returned-loan annotations retain their original spelling. A field called
`chain` or a formal called `f1` is not a global rename target.

## Existing chain ownership and borrowing rules

The semantic authority remains the existing complete native nominal and
primitive owners. The workspace transports these operations without adding
a host implementation of them:

| Operation | Inputs and outputs | Required boundary |
| --- | --- | --- |
| `chain.empty` | no input → chain | creates an empty owned chain |
| `chain.try_push` | chain, buffer → chain, buffer, bool | consumes both input owners; both result owners must be handled on either allocation outcome |
| `chain.pop` | chain → chain, buffer, bool | consumes the original chain; even the empty path returns owners that must be consumed or transferred |
| `chain.is_empty` | chain → bool | observes without consuming the chain |
| `chain.head_read` | chain → readbuf | creates a shared head loan with the original read/trap contract |
| `chain.head_mut` | chain → mutbuf | creates an exclusive head loan with the original read/trap contract |

Push and pop retain the allocation effect. Reads and writes through head
views retain their read/write/trap requirements. Existing owner-free checks
run before moving, dropping, returning, pushing or popping a borrowed chain.
Concurrent shared head views are permitted; a live mutable head view
conflicts with another mutable or shared view. Ordinary buffer borrowing does
not become a substitute for the chain-specific head operations.

The original returned-loan contract also remains active. A head view may be
passed to a helper as an incoming loan, and that helper may return its
declared original parameter or an eligible direct child. An owned chain
parameter cannot itself be declared as the incoming loan-only origin of an
escaping head view. The caller must end returned descendants before ending
their parent or consuming the chain. No stored-loan aggregate return,
enum, generic, task type, or new resource ABI is added.

## Native stages and custody

The ordered stages are native JSON framing, native type policy, the unchanged
native function graph, native materialization, complete native nominal
admission, native entry-export projection, and unchanged native primitive
admission. Four new images own v6 framing, types, materialization, and
projection. The projector retains the v5 algorithm with a distinct source
identity; it still runs after nominal admission and can only narrow the
original scalar public export set to the workspace entry exports.

All six in-process owners must be exact expected classes whose admitted
source digests match complete current source reads. Once those initial
checks finish, success and refusal both run the existing final source/image
marker sweep. An initial source mismatch starts no native stage. The
separately selected complete nominal executable retains its own pinned
selection and timeout checks. This is not a claim to freeze every Python
module, libc, or system loader.

The materializer re-captures the same immutable raw JSON and checks reply
magics, lengths, counts, reserved fields, permutations, declaration identities
and target ranges before changing occurrences. It is an internal stage fed
by the admitted owners, not an independent public verifier of arbitrary
forged successful replies. Unknown and decoded duplicate JSON keys retain
the original parser's refusal rules.

## Original capacities and scalar ABI

No limit is raised. Each generated image still obeys 128 functions, 1536
blocks, 8192 instructions and the original 1 MiB compile input/output
capacity. The rendered sources currently have these measured counts:

| New owner | Functions | Blocks | Instructions | Source bytes |
| --- | ---: | ---: | ---: | ---: |
| Type policy | 29 | 504 | 1566 | 101089 |
| JSON facts | 48 | 721 | 2976 | 181652 |
| Materializer | 68 | 1018 | 4193 | 261791 |
| Entry projector | 37 | 529 | 2223 | 142467 |

These are pure authoring counts, not compiler or native execution results.
JSON/fact input/output retains its existing 8 MiB bound and private parser
workspace. The existing primitive-spelling scratch already reserves 128
bytes; sixteen eight-byte slots fit without a larger allocation.

The type policy retains 128 declarations, 16 fields per record, complete
by-value DAG depth at most 32, and expanded width at most 512 slots.
Signature occurrence limits of 16 parameters and 6 returns remain separate
from the expanded slot limits of 16 and 6. A chain contributes one slot;
zero-width records do not bypass occurrence counts. Public entry signatures
still allow only the original identities 1–12, exclude unit parameters, and
allow at most one scalar result. Internal chain parameters and results never
become public resource ABI parameters through export projection.

The builder first invokes the unchanged prior builder for its thirteen
images, then compiles four new images. Each of the seventeen compilations
keeps the original 20-second bound. Complete nominal calls keep 30 seconds.
The planned development component keeps 900 seconds with a 930-second
supervisor. The compiler and complete nominal executable are explicitly
pinned development dependencies; their reuse grants no fresh cold status.

## Finite validation contract

The new corpus contains 34 fixed JSON fixtures: 7 complete-chain positive
cases, 18 exact nominal refusals, 5 type refusals and 4 framing refusals.
Fixture-only name tables build independently stated composite expectations.
The unchanged Python composite and primitive reference has checked all 25
nominal-eligible cases, with subprocess and native image loading forbidden.
It supplies expected bytes and exact diagnostics only; it is never imported
as a production workspace resolver.

All 30 non-framing cases contain full independent type and function fact
wires. Those 60 framing goldens are not 60 semantic owner executions. The
fixture plan expects 30 type calls, 25 function-policy/nominal calls, and 7
full-chain acceptances. Each positive must match its entire projected
primitive Core, including only `main` as public export. Each semantic negative
must match the exact original error code and message, before primitive
acceptance. The three-module main performs allocation, nested record wrapping,
push, mutable-head write, shared-head read, pop, empty inspection and complete
owner cleanup across module calls.

Nine additional methods check reply-version and identity ranges, misuse of
prior owner versions, full refusal-output canaries, mandatory nominal
admission, occurrence-only renaming, JSON duplicate/escape handling, explicit
v5/v6 isolation, and independent count/slot boundaries. Some controls exercise
only framing, type policy or materialization and are labeled accordingly.
The new 43 methods and old 319 yield a planned total of 362; this does not
mean the v6 owners have passed the old matrix.

The observer must retain each input, fact wire, successful type/graph reply,
materialized nominal input, entry selector, full nominal admission and
diagnostic stdout, accepted Core and receipt as applicable. It must preserve
failed attempts and the original deadlines. Pure fixture authoring failures
are recorded separately from future product results.

A later separate E2E can compile the same cross-module positive through the
existing native JSON frontend, native compiler and native shared linker,
then invoke the unchanged scalar `main(u64)->u64` with 42. The existing exact
allocator imports remain `calloc` and `free`; libc and the loader remain in
the trusted execution base. This plan grants no machine-code result, single
ELF workspace pipeline, fresh cold build, F5 qualification, whole-language
proof, or automatic integration into an Agent worker.
