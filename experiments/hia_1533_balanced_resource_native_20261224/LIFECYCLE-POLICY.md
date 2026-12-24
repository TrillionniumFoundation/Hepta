# Contextual resource-strategy lifecycle decision

Independent deterministic re-analysis of exact #1544 paired physical timings,
#1546 exact leaf16 bounded result model, and #1550 independent VM/model-cost
evidence. No new performance run or source change is claimed.

For candidate j, finite observed call mixture p, and horizon N, use a
strict conservative empirical score:

  N * lower_observed_saving(j,p) - compilation_elapsed(j) - K(j) > 0

subject to the exact object's relevant semantic model and additional text
budget. K denotes explicitly specified unpriced search/proof/publication/
restore costs, in the same elapsed-time units if the objective is wall
time. The observed floor is the minimum of all 81 independent cross-
combinations of the nine paired rounds per workload, not a probability
bound. CPU-only fields plus elapsed compile cost are an explicitly
equal-weighted cost proxy; the primary wall fields use elapsed units.

Warm incumbent is already compiled: the full candidate compile time must
be paid, rather than only the difference between two cold builds.
For leaf16, the uniform workload warm threshold is 543,778 calls by the
paired median CPU-cost proxy and 3,310,908 calls by the finite wall-time
floor. For the quarter-invalid workload the finite floor is negative,
so the robust rule does not switch at any horizon. A 50% mixture has a
much higher break-even than uniform input (see machine-readable rows).
The alternative leaf8/leaf4 timings are counterfactual until their own
matching machine model is established. No unconditional claim that HIA
outperforms conventional implementations is made.

This is an illustrative NDU-compatible macro-strategy cost term rather
than introducing a new NDU algorithm or connecting to a live agent.
The different-host model validation cost observations are retained by
hash but not subtracted from physical compilation/call time.

Replay from this directory:

    python -B lifecycle_policy.py observed_native_comparison.json observed_leaf16_machine_model.json observed_exact_model_cost.json NEW_REPORT.json

The exact evidence hashes are checked. All 180 explicit horizon/mixture/
extra-cost/memory-budget scenarios are finite sensitivity calculations,
not new native timings, and none activates production.
