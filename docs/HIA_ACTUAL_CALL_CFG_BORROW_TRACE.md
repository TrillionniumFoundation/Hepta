# Actual calls, CFG backedges and borrowed-return resource invariants

This profile connects the production primitive v8 checker, returned-loan
leaf expansion, and checked CFG renaming. It adds no source syntax and
changes no production acceptance rule.

~~~sh
python -B tools/qualify_hia_capability_call_cfg_trace.py \
  --expected-head "$HIA_EXPECTED_HEAD" \
  --lean "$HIA_LEAN" \
  --output-directory "$HIA_EVIDENCE"
~~~

The CLI requires an exact full commit. The checkout must be clean, and every
execution source in the qualifier's complete source closure must be tracked
by that commit. Source, input, binary and support-file identities are checked
again after both cases. Calling the Python function with a null expected
head is local development evidence, not exact-head release evidence.

## Actual observations

Ordinary verification admits the original primitive Core. The production
leaf expander proposes the full expanded program, its independent ordered
checker validates the proposal, and ordinary verification admits that
expanded Core.

The exporter calls the same production block checker on every original
caller block, every expanded caller block and each actually called leaf. It
retains every source operation, expanded operation, typed callee operation,
normal terminator and call-return contract. Actual production CFG transfer
runs independently for original and expanded edges, including backedges.
Complete incoming capability records must agree at every predecessor.

No loop execution is unrolled to construct this evidence. Blocks are visited
by the checker's static work queue, and all accepted edges are retained.

## Selected source domain

The source is primitive v8 with one scalar exported caller, two to four
functions, two to eight caller CFG blocks, and one to eight calls. Every
other function is an actually called, single-block borrowed-view leaf with
at least one declared returned loan. Leaves use the existing call operation
subset; caller blocks additionally allow the existing comparison used by
the loop examples.

There are at most 128 expanded operations, 128 scoped resource declaration
identities and 16 live capabilities. Normal terminators are jumps, branches
and returns. The resource graph must contain a reachable positive cycle
including an actual returned-loan call.

Every selected edge preserves **all** local capabilities and their order.
Its finite name map renames every name, root and optional parent, and must
account for the original and expanded states. It is extended to a total
injective natural-number permutation for the existing Lean Transfer
relation. Other legal checker projections or reorderings are refused by
this profile.

Nested callee calls, recursion, owner/chain call interfaces, unsupported
operations and other schemas are also refused. These are domain limits,
not claims that the excluded language features are unsafe.

## Call composition

Two read parameters can share the same caller resource and root. Their
local callee records remain read capabilities even when the actual is
mutable. Fresh local declaration identities are injective and disjoint
from the full caller frame; parameter-root maps need not be injective.

Every local callee prefix and its complete field projection into the
expanded caller are retained. Temporary loans must appear and end in the
actual trace. Each returned loan is bound through return_loans to its exact
actual parent, not merely the same root. Forwarded parameters use the
existing explicit expansion event. Complete lists and order are retained;
different caller and expanded return orders use an explicit permutation.

For each call, Lean checks ContextValid and ReturnsValid from these records,
the typed local leaf trace, and the entire expanded resource trace from
the preserved caller frame to the post-call state.

## Resource induction

HiaCapabilityCallCfg defines Safe as Closed, Unique and Compatible. Flow
has three branches:

- An existing Borrow.Trace for an observed ordinary source operation.
- A CertifiedCall containing the actual context and return certificates,
  pre-call frame permutation, exact caller poststate and expanded body trace.
- An existing Transfer for an observed CFG edge.

Each branch derives Safe after from Safe before. Safe after is not a
constructor premise. Call safety follows the expanded trace and the
proved returned-state permutation.

Nodes contain block identity, operation position and capability records.
GraphValid checks every recorded edge against Flow. Walk counts finite
resource-graph steps. Preservation quantifies over every natural step
count and every Walk witness. A second induction composes a recorded
closed call-containing cycle for every natural repetition count. Generated
proofs include a concrete entry path, positive period and constructive
witness that the cycle contains a call.

Nine final theorem diagnostics establish:

1. Every observed source transition refines the resource relation.
2. Every observed caller, expanded and local callee prefix satisfies Safe.
3. All recorded call contexts and return contracts are valid.
4. Every original and expanded CFG edge satisfies Transfer.
5. Every finite resource walk from the entry preserves Safe.
6. The recorded returned-loan call cycle composes for every natural count.
7. Accessible aliases along such walks satisfy the existing exclusion rule.
8. Every recorded normal return discharges local entry resources.
9. Scoped caller and expanded resource declaration identities are unique.

The model contributes seven generic lemmas to the retained inventory.
Qualification checks exactly nine final axiom diagnostics per case and
rejects missing or duplicate diagnostics, placeholders and errors. The
existing standard axiom allowlist, pinned Lean binary and original
60-second per-process limit are unchanged.

## Concrete cases and controls

loop_shared_returns.hepta passes one mutable parent to two read formals
inside the loop. The callee creates and ends a temporary loan and returns
two read loans, including a forwarded parameter. The caller reads and ends
both returned loans, then carries the original owner and parent back.

loop_mutable_returns.hepta carries two distinct roots. Its leaf takes two
exclusive mutable actuals, creates and ends a temporary child, and returns
loans in reverse parameter order. The caller writes through both returned
loans, ends them, and carries both original parents back.

The controls execute original and expanded programs for counts 0, 1, 3 and
17 and compare results and resource balances. These finite VM observations
are separate evidence, not the induction.

The controls distinguish ordinary checker rejection of invalid calls and
edges, exporter refusal of accepted out-of-domain programs, and renderer
refusal of modified retained evidence. Rendering repeats original source
observations before generating proof text. All previous formal and actual
straight-line, CFG and call gates remain in CI.

## Remaining boundaries

The graph permits both recorded branch edges and omits scalar state and
branch feasibility. Arbitrary finite resource walks and repeated model
cycles therefore do not establish actual source execution, loop termination,
liveness, fuel or machine behavior.

Concrete heap bytes, allocation failure, bounds, initialization, traps,
call stacks, runtime failures, ABIs and concurrency are not modeled. Name
freshness concerns currently live capabilities, not global temporal
allocation identity. This layer makes no additional Ranked or acyclicity
claim.

The source-bound certificates do not establish universal refinement of the
Python checker, exporter or expander, or whole-language soundness. The
receipt grants no loading, execution, installation, deployment or adoption
authority.
