# Experimental raw typed JSON pipeline

This is an isolated development successor to the eight-file typed workspace
slice based on F4 (`017242f1b0464149237165772a1d83fb01fbe3ca`). The original
typed v2 implementation, its 68 vectors and its nine controls remain byte-for-
byte unchanged. Its actual 77/77 native component result is separate evidence.
The files described here have been authored and statically checked; they have
not yet passed the new native component. No F4, F5, distribution, cold-build or
whole-language qualification is transferred to them.

## What is implemented

The public development API is `hepta.hia_typed_workspace_json_native.link_typed_json`.
It accepts immutable raw UTF-8 JSON bytes and six explicitly supplied native
owner objects. It does not accept a Python document graph or a user-provided
type/graph result. Its execution order is fixed:

| Stage | Executing owner | Responsibility |
| --- | --- | --- |
| Raw JSON and facts | New `core_typed_workspace_json.hepta` | Existing native JSON decoder; complete grammatical capture; original type and function fact encodings |
| Type policy | Unchanged `core_typed_workspace.hepta` | Origin identity, aliases, type visibility, exported-signature visibility, full occurrence resolution, union dependency graph and entry scalar ABI |
| Function policy | Unchanged `core_module_graph.hepta` | Function names, import visibility, dependency graph, every call target and entry export indexes |
| Composite materialization | New `core_typed_workspace_materializer.hepta` | Validate bounded native replies, rewrite exact type/call/name occurrences, avoid function-name capture, emit complete canonical composite and binary entry selector |
| Nominal admission | Existing complete nominal executable | Check every function including unused functions while nominal identities remain; then erase admitted records into primitive Core |
| Export projection | New `core_typed_workspace_projector.hepta` | Restrict nominal scalar exports to the native-selected entry names, retaining complete function bodies |
| Primitive admission | Unchanged `core_admission.hepta` | Admit the exact final primitive Core bytes, including the restricted public export list |

Python remains the byte-buffer and process-custody adapter. The new bridge has
no JSON value decoder, host type/function resolver, AST rewrite, host nominal
elaborator or host primitive-verifier fallback. Parsing small executable
manifests and native refusal/receipt envelopes remains part of the existing
artifact custody protocols. The bridge does not emit a machine-code object or
publish a file. A copied single-executable workspace/nominal/compiler pipeline
is a future integration task, not an implemented claim of this slice.

## Preserved language policy

The input schema is explicitly `hepta.hia.core-workspace.v2`; v1 is not silently
reinterpreted. Each module has exactly `core`, `imports`, `exports`,
`type_imports` and `type_exports`. Core has exactly `schema`, `module`, `types`
and `functions`, with `hepta.hia.composite.v1` as its schema.

This slice supports non-generic, non-recursive records whose fields are scalars.
Empty records are retained and have distinct origin identities even when their
layouts are equal. Unit fields retain the existing internal one-slot rule.
Type exports name declarations from their own module; imported aliases cannot
be re-exported as new declarations. Every exported function, including an unused
library export, must expose only nominal types that the declaring origin module
itself type-exports. A middle module may use an imported public-origin type in
its exported signature without re-exporting that alias. Private helpers may use
private records. Only entry-module function exports become public; their
signatures must already satisfy the unchanged scalar ABI.

The entire declaration/function inventory is processed before entry filtering.
Record fields, function parameter/result types, block parameter types and every
instruction output type are captured. Unknown fields and malformed non-call
attributes inside functions are preserved for complete nominal rejection;
they cannot be discarded to make the program acceptable. Exact call-function
attributes are rewritten using native target indexes. Ordinary strings, field
names, SSA names and unrelated attribute contents are never replaced merely
because their spelling matches a type or function name.

## Raw JSON, framing and canonical bytes

The original native decoder retains its 8 MiB input, 1,048,576 node and depth
128 limits. Duplicate keys, including equal decoded spellings written with
Unicode escapes, are refused. Whitespace and object-key ordering are not name
identity. Legal escapes of the same ASCII identifier produce the same fact
bytes. Array order remains meaningful: declarations receive native identities
`4096 + ordinal`, so arbitrary array permutations are not promised identical
fact bytes or lowered names.

The framer uses two complete walks. The first validates transport structure and
counts every occurrence. The second writes the facts and node-position tables;
all twelve final counters must equal their frozen first-walk counts. Type and
function strings have separate occurrence-preserving pools. In particular, a
function's type-fact name follows its parameter and return reference strings,
as in the original independently checked encoder. Field references remain a
complete contiguous prefix. HIA policy, not this transport walk, decides name
validity, equality, origin, privacy, cycles and binding.

Both old binary fact formats are unchanged: `HIATYP02` and `HIAMOD01`. A private
64-byte little-endian outer frame (`<8s7Q`) uses magic `HIAJTF01`, followed by
type-fact length, function-fact length and five zero words; the two exact fact
wires follow with no padding or trailing bytes. Each inner wire remains capped
at 8 MiB. The bridge checks only those byte-envelope bounds before passing the
complete wires to their mandatory native policy owners.

## Private materializer ABI

All new images retain the original borrowed triple-buffer entry ABI. The first
argument is immutable raw JSON; the second and third are disjoint output and
workspace buffers. Materializer input is private to the trusted byte bridge:
the complete native type reply is placed at workspace offset 126 MiB, the
function reply at 127 MiB, and their two byte lengths at offsets 128 MiB minus
16 and minus 8. The materializer regenerates facts from the same immutable raw
JSON using the exact framer functions. It verifies reply magics, complete byte
lengths, all inventory counts, both module permutations, declaration identity
sequence, index ranges, reserved words and equal entry/public selections.

These checks do not make arbitrary externally supplied reply buffers policy
authority. The public bridge accepts no such buffers and always obtains them
from the current source-bound policy images. Standalone `materialize` and
`project` helpers are private stages, not independent semantic admission APIs.

Every declaration and grammatical type reference is rewritten by its native
identity to `t<ordinal>` or its canonical scalar name. Entry-public function
names are retained. Internal function names use a deterministic `f<suffix>`
name that does not collide with any entry-public or prior internal name. This
also handles inputs that intentionally use these spellings. There is no global
string substitution and no comparison of types merely by flattened layout.

The materializer serializes the complete composite with the original native
canonical subtree functions. Its output is a `HIAJTM01` 64-byte frame containing
composite byte length, selector byte length and five zero words, followed by
both byte strings. Complete nominal admission must return profile 1 and exactly
the same canonical original bytes; an ordinary Python JSON equality comparison
is not used to repair a mismatch.

The selector uses `HIAJXP01`, count, total name bytes and one zero word in a
32-byte header, then `count` pairs of contiguous byte offset/length and the
decoded UTF-8 name pool. Count is at most 128 and names are at most 96 bytes;
the whole selector is at most 14,368 bytes. It is generated by HIA from the
entry-only public indexes and is not caller input to `link_typed_json`.

## Export projection and final admission

The projector decodes the nominal owner's complete lowered Core. It requires
the expected four root fields, `hepta.hia.program.v6`, module
`typed_workspace`, the original function bound and the existing export array.
It validates the selector's complete envelope, contiguous ranges and unique
names. Each selected name must identify exactly one existing function and
exactly one scalar export already present in the nominal output. Thus this
stage can restrict that prior export set, not invent a new nominal role.
It retains all function subtrees and serializes the entry-only export list.
The final complete native primitive checker is mandatory after this change.

## Budgets and static authoring counts

No existing compiler cap is increased. Each stage remains within the original
128 functions, 1,536 blocks, 8,192 instructions and 1 MiB compiler source,
output and workspace limits. The unchanged compile-stage child still has its
20-second invocation budget and original CPU/address/stack limits.

| New generated image source | Functions | Blocks | Instructions | Source bytes |
| --- | ---: | ---: | ---: | ---: |
| JSON facts | 46 | 703 | 2,897 | 177,388 |
| Composite materializer | 66 | 992 | 4,071 | 255,161 |
| Entry projector | 37 | 529 | 2,223 | 142,467 |

These are generated HIA source counts, not measured compiled-image sizes.
Authoring used the original `Builder` and `compact_authoring_cfg`, which checks
both original and compacted documents with the existing reference verifier.
The current static environment was Python 3.12.16/Clang 23.1.3. No native image
was run to obtain this table. The three actual native compilations are still
required, and any image above the original 1 MiB executable cap must be refused.

The new runtime stages use a private 128 MiB JSON arena/workspace. Their reusable
output buffer is 16 MiB plus 4,096 bytes: the existing decoder needs up to
2^21 eight-byte duplicate-key slots, and a facts frame can hold two independently
bounded 8 MiB wires. This is runtime parser/transport storage, not an increase
to the compiler's 1 MiB buffers. Materialized composite and projected Core each
remain capped at 8 MiB. The decoded graph, facts and occurrence tables must end
below 96 MiB, before the fixed reply/selector regions.

The input inventory bounds are unchanged from the prior typed slice: 1,024
modules, 128 types/functions/exports, 4,096 type imports and function imports,
65,536 type references, 2,048 fields and 16,384 calls. A record has at most 16
fields; signatures retain their existing parameter/result/flattened-slot rules.
The transport preserves the old per-function block and per-block instruction
bounds. Final compilation has its own original aggregate limits; successful
link admission by itself is not a promise that every admitted Core fits them.

## Source custody and result scope

Before any native stage executes, the bridge requires all six exact owner
classes and opens each current source with the existing descriptor-based
no-symlink, nonblocking regular-file reader. Each admitted source digest must
equal those actual bytes. A final no-callback sweep checks all six source byte
and physical snapshots plus owner image/source digests on success and refusal.
The complete nominal adapter retains its separate actual executable, selected
manifest and 25-source custody. Initial owner-admission failure executes no
native stage and does not claim a completed six-source terminal sweep.

Receipts retain every stage's byte hashes and all six admitted source/image
bindings. They explicitly state host byte orchestration, no host JSON graph,
no resolver/checker fallback, no single-native-executable qualification, no
whole-host-code freshness proof, no fresh cold qualification and no production
activation. Executable manifests are artifact authority; they are not proofs
of arbitrary machine-code correctness. The planned component additionally
binds the actual native compilation receipts and its full isolated source and
environment snapshots.

## Required new finite acceptance

The new module collects 82 distinct methods: the unchanged 68 independent
documents plus 14 new controls. All 66 grammatical inputs must yield byte-for-
byte identical type and function wires to the existing 132 golden wires. All
28 successful type replies must match their full independent golden bytes.
Expected terminal stages remain 22 accepts, 38 type refusals, 3 function
refusals, 3 nominal refusals and 2 framing refusals. A successful type stage
does not substitute for subsequent actual graph, nominal or primitive admission.

The three nominal negatives preserve exact diagnostics: the two same-layout
argument cases require `E_HIA_CALL: nominal call argument types differ`; the
unused return mismatch requires `E_HIA_TYPE: nominal return types differ`.
The 14 controls cover JSON spellings, decoded duplicate keys, malformed UTF-8
and syntax, precise rewrite occurrences, generated-name collisions, mandatory
owners, wrong source admissions, real late source changes, blocked host
resolvers/materializers, malformed native reply/selector packets, preservation
of unknown function fields until nominal refusal, short buffer canaries and
immutable raw-byte ingress.

The previously passed original 77-method module must run unchanged alongside
the new 82 in the isolated component; neither denominator is replaced. The
proposed new aggregate component budget is 900 seconds with a 930-second outer
supervisor, six original 20-second compile calls and original 30-second nominal
calls. A fixed operator request and source/environment/product sealing are
required before that execution. No product run has been started for this new
JSON slice. Old 53/24 native failure and later 77/77 success remain separate,
unmodified records. F5 cold/formal results are not inherited by either slice.
