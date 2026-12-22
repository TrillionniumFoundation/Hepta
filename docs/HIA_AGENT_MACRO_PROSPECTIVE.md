# Prospective Agent macro experiment

`tools/qualify_hia_macro_prospective.py` is a separately versioned experiment.
It leaves the original macro v1/v2 experimental policies, protocols and
historical evidence unchanged. The shared original-receipt collector has one
compatibility fix: JSON Schema property objects named `id`, `sha256` and `uri`
are no longer mistaken for issued artifact references. Actual string-valued
references still use the original bounded reader and complete digest check.
A successful functional test is not an Agent benefit measurement.
The new report always retains `p2_acceptance: HOLD` and
`economic_benefit_established: false`.

## What now controls actual work

Before each provider call, the controller chooses whether to stop, search by
algebraic cancellation, or search by reconstructing the public specification.
The chosen class is bound into the original provider prompt. After the actual
provider response, parser, proof, emission and complete native observation,
the controller receives that original outcome and decides again. A malformed
or incorrect proposal uses one of the original three attempts and keeps its
full cost. Unknown provider usage or process settlement freezes later calls.

The finite planner enumerates every sequence of one through the remaining
three slots over the two classes: at most fourteen search plans plus stop.
Only its first action is executed; it replans from actual feedback. The first
proposal that satisfies all original quality checks becomes the completion
candidate. There is no final NDU ranking of an already searched candidate pool.
Stopping with a checked candidate performs real adoption, full-domain use and
rollback. Stopping without one leaves an undelivered task.

All four arms retain the original 180-second / 32,768 conservative-token /
three-provider-turn cell limits. Fixed follows the registered class schedule;
Greedy uses the cheapest immediate search; StrongOrdinary enumerates the full
finite plan table; NDU sends that identical table through the unchanged
source-bound native scalar ABI. No Python result substitutes for native NDU.
All arms see the same permitted information, grammar, action menu and fit
rule. Their actual model answers and own calibration histories can differ.
That distinction prevents a noisy four-arm result from automatically being
attributed to NDU.

## Forecast and budget boundaries

The frozen prior is 20 seconds per search, 5 seconds uncertainty, 8,192 tokens,
2 ms adoption/rollback work, and 10 ms transition uncertainty. Per-class
forecasts use only settled prior calibration attempts and current-cell past
attempts. Maximum observed wall and tokens include failed attempts. The
explicit success estimate is `(successes + 1)/(attempts + 2)`. This estimator
is a small experimental model, not a calibrated probability guarantee.

The declared undelivered-task penalty is 180 seconds of decision-objective
value. It is never added to an observed time ledger. Expected future search,
completion and failure value determine the objective; separate worst
disclosed wall/token reservations determine feasibility. Models of successive
attempt outcomes are assumptions, not measured future behavior. No hidden
oracle or feasibility program enters a prompt or forecast.

Every successful planning event is followed by a separate dispatch admission.
It samples actual remaining allowance after controller execution and evidence
recording. A continuation that no longer fits is withdrawn without refunding
the controller or any prior failure. Owner-side timeouts and terminal token
audits remain in force; forecasts and process timeouts are not hard real-time
or mid-turn token reservations.

StrongOrdinary already minimizes the same finite scalar objective exactly.
NDU cannot beat that mathematical minimum on the same table. This change
makes its advice affect prospective Agent behavior; it does not create a
claim of incremental NDU value. A genuine improvement would need independently
justified prediction or search capabilities, compared against an equally
informed strong controller with all added costs retained.

## Original execution entry

Use a new task registration and the existing native feasibility and launcher
admissions described in `HIA_AGENT_MACRO_MULTISTEP.md`. The same launcher path
shape and bounded `StructuredProvider` are reused. The new prepare command
performs no model call and does not reuse a historical campaign as evidence.

```text
python -B tools/qualify_hia_macro_prospective.py prepare \
  --registration /absolute/private/REGISTRATION.json \
  --feasibility /absolute/feasibility/QUALIFICATION.json \
  --codex /absolute/launcher/codex_exec_v2.py \
  --launcher-binding /absolute/launcher/BINDING.json \
  --registered-warnings /absolute/launcher/REGISTERED_WARNINGS.json \
  --model EXPLICIT_QUALIFIED_MODEL \
  --native-binary /absolute/hia-ndu-bridge \
  --native-build-receipt /absolute/build-receipt.json \
  --output /absolute/NEW-PROSPECTIVE-PLAN.json
python -B tools/qualify_hia_macro_prospective.py run \
  --plan /absolute/NEW-PROSPECTIVE-PLAN.json --output /absolute/NEW-CAMPAIGN
python -B tools/qualify_hia_macro_prospective.py verify \
  --bundle /absolute/NEW-CAMPAIGN
```

Two calibration tasks and four heldout tasks give 24 cells, at most 72
provider CLI sessions and 24 native planning attempts. Cell wall allowances
sum to 4,320 seconds; outer setup and export are measured separately. All
planned failures remain in the matrix. Six tasks do not satisfy the separate
paired-holdout gate's eight-trial requirement. The code does not lower that
gate, pad it with calibration tasks, or invent billing/model-weight
attestation. Original process stderr remains private under the existing
provider evidence policy.

The offline verifier checks original object/source bytes, complete costs,
earlier-only forecasting inputs, decision-to-dispatch-to-model causality,
native response binding, all original tool and quality receipts, and actual
adoption/use/rollback. It runs no provider or executable. Its integrity result
does not authenticate clocks or the external provider. A qualified descriptive
cost difference requires every arm to complete every task within its budget;
it still excludes separately reported outer/build and unknown monetary,
energy and engineering costs and therefore remains an economic HOLD.

For development mechanism checks only, the separate `control` entry accepts a
task registration and the same exact native binary/build receipt. It runs the
actual HIA and NDU paths for Ordinary and NDU, with an explicitly authored bad
proposal followed by the private feasibility program. It records the teacher
use in each cell, makes zero model calls, and cannot pass the real-provider
campaign verifier. Its expected behavior is a charged real rejection, a second
search, then a prospective stop followed by actual adoption/use/rollback.

```text
python -B tools/qualify_hia_macro_prospective.py control \
  --registration /absolute/private/REGISTRATION.json \
  --native-binary /absolute/hia-ndu-bridge \
  --native-build-receipt /absolute/build-receipt.json \
  --output /absolute/NEW-NO-MODEL-CONTROL
```

Historical negative results remain applicable to their original source and
scope: the retained persistent scalar experiment has 1,020 native evaluations
and 510 ordinary controls; ordinary was faster in all 24 paired comparisons.
The archive `review-evidence/hia-ndu-persistent-20261108-5e6c/originals.tar.xz`
is not changed or superseded by this new protocol.
