# Returned-loan contracts in Agent interfaces

Primitive Core v8 and v9 bind each borrowed result to an original loan parameter with
`return_loans`. This relationship is part of the function interface: identical
parameter and return types can still select a different caller-owned resource.
Whole-module admission does not prove that this interface change preserves
caller behavior.

| Admitted Core | Local query | Atomic batch | Inspection |
| --- | --- | --- | --- |
| Primitive v1–v7; composite v1–v3 normalization | `hepta.hia.edit-query.v2` | `hepta.hia.edit-batch-query.v2` | `hepta.hia.inspect.v1` |
| Primitive v8/v9; composite v4 normalization | `hepta.hia.edit-query.v3` | `hepta.hia.edit-batch-query.v3` | `hepta.hia.inspect.v2` |

Every displayed v8/v9 function and callee signature includes an arity-matched
`return_loans`. Scalar and owner results use `null`; loan results name input
loan parameters. Omitted all-null annotations are displayed explicitly.
Function headers, callee views and deduplicated batch signatures retain this
contract. Renderers reject missing, malformed, unbound or permission-escalating
contracts, and batch rendering rejects conflicting signatures.

Inspection and editing select this protocol through the canonical
`parameter_loan_returns` feature, including v9 fixed-width memory programs.
Clients retaining a v9 query from an older producer must prepare a fresh query
so its function and callee contracts are present in the displayed context.

Presentation has only the supplied view: a structurally plausible forged
origin cannot be distinguished from a real origin without the source. Applying
an edit still reconstructs the entire query from the actual verified snapshot
and compares exact bounded JSON bytes. A forged origin, protocol downgrade or
altered metadata never grants permission to apply a candidate. Neither a
displayed digest nor a valid-looking signature replaces canonical admission.

Whole-function patch interface comparison includes normalized `return_loans`.
Patch v1 and v2 `interface_policy=preserve` reject origin reassignment, even
when all ordinary types remain identical. Explicit v2 `migrate` can admit the
changed self-contained module after ordinary verification. Its receipt still
states that external callers have not been revalidated. The patch impact
observer uses the same normalized interface view, retains old and new call
edges, and reports direct and transitive callers. An omitted versus explicit
all-null annotation has one interface meaning.

## Independent proof and Rust boundaries

The selected-function acyclic scalar checker retains its primitive v1–v7
boundary. Compositional optimization declares three separate profiles: the
original primitive v1–v7 resource CFG, explicit primitive v8/v9 scalar CFG
with acyclic calls, and explicit primitive v8/v9 resource relations. The last
profile checks scalar rewrites while retaining exact formal returned-loan
origins, CFG edges and ordered resource/call barriers. Its v9 word operations
also replay complete u64 range, endian and failed-store heap relations.
A changed returned-loan origin or resource operation is not a scalar rewrite;
an older receipt cannot qualify either new profile. Agent consumption binds
the exact model to the admitted programs and keeps native refinement and
termination unproved. See [the resource relation and its replay tests](HIA_V89_COMPOSITIONAL_OPTIMIZATION.md)
for the full boundary. The route inventory obtains these separate declarations
from the same registry.

The separately implemented Rust owned executor uses one independently checked
Machine and selects its execution profile from the actual primitive input:

| Primitive input | Execution profile |
| --- | --- |
| v1–v7 without chain signatures or operations | `bounded-cfg-byte-owner-bulk-v3` |
| v8 without chain signatures or operations | `bounded-cfg-byte-owner-loan-returns-v4` |
| v7/v8 containing chain signatures or operations | `bounded-cfg-owned-memory-v5` |

The v5 profile composes chains with v8 parameter-bound returned loans; v4 keeps
its no-chain boundary. The v8 owned static receipt uses `rust-owner-shadow.v2`;
older versions retain their original static receipt/profile. See
[the independent returned-loan contract](HIA_RUST_RETURNED_LOANS_V8.md) and
[the combined chain/returned-loan contract](HIA_RUST_RETURNED_CHAINS_V8.md).

Rust scalar-only execution remains restricted to resource-free primitive
v1–v7 and refuses v8 and chain resources. The canonical Python Core verifier
remains the production admission authority; these Rust profiles remain shadow
qualification. An Agent query or edit receipt does not grant execution
qualification. External lifetimes, whole-language soundness and native
refinement are outside these finite contracts.

## Converged presentation controls

PR #330 (`91225c023b3d61bd8b87bfbd16ac5990c3fb0a62`) also added batch presentation
controls on its older branch. The current v2 baseline already preserves mixed
snapshot refusal, duplicate instruction refusal and signature/block conflict
checks, with additional control-reachable CFG context. This increment retains
those current mechanisms, adds #330's string-typed outer snapshot requirement
and reuses its regression cases. It does not replace the newer v2 view with
the older v1 representation.

These tests establish finite editing mechanism behavior. They are separate
from the prospectively repaired atomic maintenance study and do not establish
a model success-rate, token-cost or development-cost advantage.
