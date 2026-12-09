# Typed workspace v5: parameter-bound returned loans

This is a separate development entry based on the published v4 source
`0745c5828b32ef4f755b2986c5b9863fc6764002`. Its source files do not replace the
v2, v3, or v4 workspace owners. The earlier 259 native methods continue to
select their original owners, including the v4 refusal of workspace v5.
This document is a source review snapshot. Rendering HIA source, checking a
Python reference result, and collecting a test inventory grant no native,
cold-build, distribution, or whole-language qualification.

## Explicit input and owner versions

The new byte API is `link_returned_workspace_json` in
`hepta/hia_returned_workspace_json_native.py`. It accepts only the explicit
workspace schema `hepta.hia.core-workspace.v5`. Every module declares
`hepta.hia.composite.v4`. The new HIA framer produces the same complete
occurrence layout with the distinct `HIATYP05` magic. Only the new type owner
accepts it and returns `HIATYR05`. New materializer and export projector
owners have distinct source paths and manifest schemas as well.

The input still consists of `entry` and `modules`. A module has `core`,
`imports`, `exports`, `type_imports`, and `type_exports`. Declarations are
non-generic records with a complete, acyclic field graph. Scalars, `buffer`,
`readbuf`, and `mutbuf` retain their v4 primitive identities. Nominal identities
remain declaration-origin identities until mandatory nominal admission.
Aliases do not create new types. Public signatures and public record fields
must expose types exported by their declaration's origin module. An alias
does not become an independent declaration and cannot be re-exported as one.

All functions and declarations, including unused private functions, are
transported and checked. Selecting entry exports occurs only after the
complete nominal program is admitted. This schema does not add enum, generic,
recursive by-value, chain, stored-loan aggregate-return, or public resource
ABI support.

## Original-parameter field origins

An internal function returning a primitive `readbuf` or `mutbuf` supplies a
`return_loans` list with one item per return value. Each loan item is exactly
an object containing `param` and `fields`. For example:

```json
{
  "returns": ["readbuf"],
  "return_loans": [{"param": "original", "fields": ["leaf", "view"]}]
}
```

`param` names an original function parameter. It cannot name an import alias,
a global function, an unpacked SSA value, or an integer slot. `fields` lists
the exact original declaration field names from that parameter to an incoming
primitive loan. An empty list names a primitive loan parameter directly.
Names such as `f1`, `t0`, or `buffer` are ordinary strings when they occur in
these positions; global function/type renaming must not rewrite them.

Nonloan results require a null origin. The list must have exact return arity;
the origin object permits no extra keys. The path must traverse real record
fields, have at most 32 edges, and end on an incoming loan with sufficient
permission. A mutable result cannot derive from a read-only origin. An owner
or a parameter containing ownership cannot serve as an incoming loan-only
origin. An aggregate that contains stored loans cannot be returned under this
contract, even when a direct primitive field return would be valid.

The existing complete nominal owner resolves field offsets using the exact
nominal layout and binds them to flattened original parameter names. Its
profile must be 4, its returned original bytes must equal the materialized
composite, and its primitive result remains `hepta.hia.program.v8`. The host
does not compute this slot mapping. The mandatory primitive owner checks the
exact projected result again.

The original capability rules remain active at every call and return:

- A return must name its declared original parameter or an eligible direct
  child, with no live child beneath the returned view.
- A local allocation cannot masquerade as an incoming parameter origin.
- An outstanding returned loan keeps the caller's owner and parent ancestry
  live. Moving or dropping that owner, taking a conflicting mutable view,
  using a suspended parent, or ending a parent before its child is rejected.
- A callee cannot end an externally supplied loan.
- CFG parameter renaming preserves original provenance. Predecessors with
  different origins or permissions cannot merge as one capability.

These last rules are the existing composite.v4/program.v8 rules. The new
workspace adds no host analysis for CFG or function recursion and does not
replace them with an assumed linear execution order. The finite acceptance
set includes one CFG-renaming example and one incompatible-origin join
refusal; it is not a proof of all control flow or recursive programs.

## Native processing and custody

The ordered chain is native JSON framing, native type policy, native function
graph policy, native materialization, complete native nominal admission,
native entry-export projection, and native primitive admission. Four new HIA
images implement the v5 type, framing, materialization, and projection stages.
The original function-graph and primitive-admission images are rebuilt from
their unchanged sources in the same component invocation. The selected
complete nominal executable is an explicitly pinned development dependency.

The Python bridge transports immutable byte frames and provides source and
image custody. It does not parse a JSON value graph, resolve a type or call,
derive a loan origin, lower nominal types, or emit machine code. All six
in-process owners must have the exact classes and admitted source digests
matching current complete source reads. After those initial checks succeed,
a final full source/image-marker sweep runs on success and refusal. An initial
source mismatch executes no native stage. The separate nominal selector has
its own full selection checks. This is not a claim to freeze every host module
or system library.

The materializer re-captures the same raw JSON and checks bounded reply
headers, counts, reserved fields, permutations, indexes, exact declaration
identities, and call targets. It preserves complete function/block/instruction
and terminator subtrees, including the return annotations, while changing only
the grammatical type, declaration, and function-reference occurrences. It is
an internal stage requiring replies from the admitted owners; it is not a
public verifier for arbitrary forged success replies.

The projector can only select the original entry's scalar public functions.
It preserves the program.v8 schema and function bodies, including their
primitive `return_loans` contracts. Library exports never become public ELF
exports merely because they were visible to another workspace module.

## Unchanged bounds and ABI

Each generated owner remains under the original 128 functions, 1536 blocks,
8192 instructions and 1 MiB compile-output capacity. Its generated source is
also required to fit within the original compile-input capacity. Native JSON
input/output remains bounded at 8 MiB; the existing private parser workspace
and transport regions are unchanged.

The type policy retains 128 declarations, 16 fields per record, a complete
by-value DAG of depth at most 32, and recursive width at most 512 slots.
Signature occurrence limits of 16 parameters and 6 returns remain separate
from the expanded slot limits of 16 and 6. Zero-width records cannot bypass
the occurrence counts. Primitive identities 13–15 are internal resources;
entry public signatures still admit only the old scalar identities 1–12,
with unit accepted only as a return according to the original public rules.

The planned component retains 20 seconds for each original native compile,
30 seconds for each complete nominal call including its refusal diagnostic,
and a separate aggregate 900-second owner with a 930-second supervisor. No
bound is raised to accommodate these new sources or fixtures. A timeout is a
failed attempt, not an invitation to reuse a success from an earlier version.

## Finite validation plan and evidence boundaries

The new corpus has 51 JSON fixtures and 9 additional controls: 60 new methods.
Its expected stages are 9 full-chain acceptances, 5 framing refusals, 7 type
refusals, and 30 exact nominal diagnostics. Independent fixture-only name
tables construct expected composite values; the unchanged Python composite
and primitive reference verifies those values. It is a test oracle, never a
production fallback. The reference has checked 39 of these paths. The 12
earlier-stage cases retain their native expectations without a nominal
reference acceptance claim.

The 46 non-framing cases each have complete independent type and function
fact wires. These 92 wires are framing expectations, not 92 executed semantic
decisions. The native plan expects 46 type calls, 39 function-policy calls,
39 nominal calls, and 9 complete-chain acceptances for the fixture methods.
Controls perform additional explicitly reported calls, including type-only
boundary examples which do not establish nominal acceptance.

Every accepted fixture must match its complete expected primitive Core bytes.
Every nominal refusal must match the exact reference code and message and
occur before export projection or primitive acceptance. The new observer
records complete admission/diagnostic stdout bodies without changing the
original executor, arguments, or deadlines. Input JSON, fact wires, type and
graph replies, materialized nominal input, entry selector, final Core and
receipt are retained as applicable, including on a failed assertion.

The old 77 + 82 + 50 + 50 = 259 methods run unchanged against their original
v3 and v4 owner selections. Summing them with the new 60 gives a planned 319
methods; it does not mean the v5 images have passed the old 259. The first
recovered fixture drafts and their failed reference reports remain separate.
No lost earlier draft result is transferred to this recovery.

A later, separate machine-code component can take the three-module positive
case through the existing native JSON frontend, native compiler and native
shared linker, then invoke only `main(u64)->u64`. That run must compare its
actual return with 42 and bind every input/output. Allocation uses the
existing exact `calloc`/`free` import contract, with libc and the loader in
the trusted execution base. It is not a freestanding allocator, single-ELF
workspace pipeline, fresh cold build, F5 qualification, or whole-Core proof.
