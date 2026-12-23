# Explicit pre-proposal macro boundary

`tools/hia_macro_preproposal.py` is an opt-in host dispatcher for one decision
immediately before one provider proposal. It leaves the registered v2 campaign,
the StructuredProvider, its launcher, and every HIA verifier and effect owner
unchanged. The original v2 campaign still evaluates its completed proposal pool;
it does not automatically call this new boundary.

This interface is deliberately finite. It chooses among caller-supplied plans
using the existing native NDU policy or the complete ordinary plan comparison.
It does not learn a new agent, invent a search strategy, choose a device, prove
an optimization beneficial, or authorize a HIA effect.

## Decision and effect scope

| Decision | What this boundary does |
| --- | --- |
| Continue | Calls the original provider once, after the policy decision and a fresh check of remaining wall time and tokens. Returns an unverified proposal or its original content rejection. |
| Stop | Retains the incumbent and all incurred costs; makes no provider call. |
| Adopt advice | Returns complete, context-bound arguments for the original HIA adoption owner. Does not call that owner. |
| Blocked | Preserves the unavailable, unknown, out-of-budget, or unsettled condition. Makes no replacement attempt. |

The two admitted plan shapes are the complete
`propose → verify → emit → evaluate → adopt → use → rollback → stop`
continuation and the already-prepared
`adopt → use → rollback → stop` continuation. Every proposal plan carries an
explicit token forecast. An adoption plan carries zero forecast model tokens
and is considered only when all required current-context references are present.
The advice uses the current published `hia_adopt.inputSchema`, including its
`request_key`, the context's exact `{id, sha256}` shape, artifact URI and ID
patterns, and the server's canonical u64 range. A different catalog or malformed
writer arguments exclude that plan before any effect. Reference completeness is
not authentication, successful verification, or permission to adopt. The
original HIA owner must still admit every effect.

## State and cost contract

An input bundle has exactly `state`, `request`, and `readiness`. The state is
the existing macro policy document; the request is the existing structured
provider document; readiness contains `unsettled_owners` and
`adoption_arguments`. The original budget and observed cost prefix must agree
between state and request. Earlier failed attempts remain charged.

The boundary permits at most the original three proposal rounds and cannot
raise the original 180-second or 32,768-token allowances. A smaller supplied
allowance stays smaller. It reserves room in the existing ledger before any
effect, compares all admissible plans, and checks the remaining allowance again
after controller work. Selection forecasts never become claimed actual savings.

Controller, model, and publication intervals are charged through a stated
measurement endpoint. Original policy receipts and new ledger receipt preimages
are retained in the evidence store. Actual model usage comes from the unchanged
provider receipt. Missing usage, incomplete cleanup, contradictory terminal
status, or an exception after dispatch leaves an unknown ledger entry and
blocks continuation. Known failed or malformed responses remain charged.
`provider_process_receipt_present` records only the presence of the provider's
process report; even an authored fixture can supply that object. This boundary
does not attest real model execution (`model_execution_attested` stays false).
That conclusion requires the original provider's process, launch and stream
receipts to be independently checked. Money billed, undisclosed HTTP requests,
and successful downstream delivery are not inferred from token counts.

The final result explicitly states that writing its final evidence event and
exporting the result lie outside its finalization sample. A complete campaign
must account for that surrounding work as well. This boundary alone is not a
complete end-to-end economic measurement.

## Original launch path and replay

Before controller work, an explicit launcher binding must select the same
public task and evidence root. The provider output path retains the unchanged
launcher's `provider-<task>-<ordinary|ndu>-<round>` convention. The original
launcher continues to enforce its full argv, feature, binary, model, and host
dependency contract; this interface supplies no alternative launcher policy.

A context/generation intent is created before native selection or provider
dispatch. Repeating that intent in the same evidence store fails before a new
call. A retained provider unsettled marker cannot be cleared by an empty
caller readiness list. A transport or receipt-publication failure does not get
a free retry.

The caller owns the actual HIA ledger and must retain it together with the
intent and original observations. Supplied cost documents and references are
not authenticated merely because they are well shaped. The interface does not
provide a service-wide transaction log, a cross-root replay authority, or a
replacement for Runtime's durable process owner.

## Invocation

For one explicit ordinary-control boundary:

```sh
python3 -B tools/hia_macro_preproposal.py ordinary \
  --input /absolute/boundary-input.json \
  --output /absolute/registered-campaign-root \
  --codex /absolute/registered-launcher.py \
  --model explicit-registered-model \
  --launcher-binding /absolute/BINDING.json
```

For native NDU selection, choose `ndu` and provide both
`--native-binary` and `--native-build-receipt`. Missing native inputs never
fall back to an ordinary or model implementation. Omitting the provider/model
pair records a blocked readiness result without making a model call.

The CLI creates a new evidence store and handles one boundary. A multi-round
caller uses `dispatch_once` with the same original evidence store, appends
actual intervening HIA owner receipts, retains feedback in the original request
history, and supplies the returned state to its next decision. It must not
reset the budget, fabricate settled ownership, discard failed attempts, or
pass returned assembly directly to execution. This is an explicit integration
step; the existing campaign and public MCP catalog have not been rewired.

## Current evidence

The source controls use explicitly authored provider and native-ranker
fixtures. They cover policy-before-provider ordering, the unchanged launcher's
pure argv/path contract, full ordinary plan comparison, stop and adoption
feasibility, original budgets, costs of rejected attempts, unknown completion,
failed publication, and replay refusal. They establish those finite control
paths only. They are not real model calls, native NDU performance measurements,
verified HIA task completion, or evidence that NDU beats the ordinary control.

A real run still requires an already configured provider that passes the
original launcher contract, an admitted native ranker for the NDU arm, and
complete source-bound observations. Provider readiness and economic acceptance
remain separate gates. The result retains `p1_acceptance: HOLD` and does not
claim net optimization benefit.
