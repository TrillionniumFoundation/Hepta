# Contextual plan advisory: measured independent train/holdout and net cost

This finite experiment follows the exact proof-gated branch/CMOV objects
from #1472. It is an *advisory cost experiment*, not integration with the
original native NDU evaluator or automatic adoption. The same safe
semantics are independently proved on each run. Actual object/linked symbol
bytes are pinned and reread. Each candidate is measured on 9 training
contexts and 8 separate held-out contexts, 13 paired rounds per context,
524,288 real calls per candidate per round. Profile sample and timing corpus
use separate fixed seeds. Every held-out choice is frozen before any
held-out timing; the baseline CMOV and 20th percentile paired-margin
threshold >0.10 ns/call were declared before measurement. A distant
context falls back to CMOV. No test or held-out outcome changes the policy.

Both runs retain all raw paired rounds (no exclusion), and both fail the
net-cost criterion:
| Measure | First API-candidate run | Exact predecessor lab-checker repeat |
|---|---:|---:|
| Calls per held-out candidate | 54,525,952 | 54,525,952 |
| Branch choices / 104 held-out contexts | 0 | 13 |
| Gross savings | 0 ns | 7,198,320 ns |
| Profile wall cost | 12,025,209 ns | 33,691,275 ns |
| Gross minus profile | -12,025,209 ns | -26,492,955 ns |
| Net including training and branch reproof | -1,977,497,355 ns | -2,971,830,696 ns |

The repeat chose branch only for the alternating context, unlike the first
run, showing instability even for the same seed/profile policy. These tests
add evidence against unconditional contextual machine-plan switching; a
native NDU integration should include measured costs, independent held-out
gain, robust margin, invocation horizon and an incumbent-preserving decision.
The oracle comparison is descriptive, not a selectable plan. Profiling
wall time includes synthesizing a separate workload sample in Python;
execution timing is thread CPU and the charged net is deliberately
conservative, rather than a claim about real deployment latency.

## Reproduce

Prepare the original #1472 fixture with its sibling experiment
`hia_x64_acyclic_branch_plan_20261224/prepare.py` and `measure.py`, which
produce persistent object and linked fixtures and the original observer.
Then run:

```sh
python3 -B context_study.py /abs/Hepta /abs/fixture /abs/new-repeat.json /abs/Hepta/experiments/hia_x64_acyclic_branch_plan_20261224
```

First run used a separate API candidate implementing the same supplied-byte
checker (exact source included here as `api_candidate_validation.py`,
SHA-256 21ec5d16ef92a8c311239d630353006040fd15f33fb6ed8651e701690ce51278).
For reproduction in a separate disposable exact checkout, copy that module
to `hepta/hia_x64_acyclic_branch_validation.py`, and copy the exact
predecessor `branch.hepta` to
`tests/fixtures/hia_x64_acyclic_branch/branch.hepta`. Run
`context_study_api.py /abs/checkout /abs/fixture /abs/new-result.json`.
The first and repeat algorithms otherwise match. Original results are
retained as result.json and repeat.json. No production activation.
