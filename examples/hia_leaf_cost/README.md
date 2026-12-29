# When an optimizer should keep the original

Two independent clients ask the same private HIA service implementation
for a baseline and a candidate. Each client uses fresh state and selects a
different register preference. The request uses assembly v2 and the
existing v1 native scalar leaf plan. The [proposer](../hia_optimized_leaf/propose.py)
derives the register map from live intervals and the chosen order.

Both clients remove a redundant wrapping addition by zero. They ask for
Core admission, behavioral equivalence and independent native refinement,
then evaluate all 256 inputs on **both** linked artifacts. Each function
also receives 1,024 ABI probes. The loaded executable bytes must match
before and after execution, and the three unobserved external costs remain
unknown.

| Register preference | Baseline bytes | Candidate bytes | Decision |
|---|---:|---:|---|
| r8, r9, rdx | 13,168 | 13,168 | E_HIA_COST_INCOMPLETE |
| rdx, r9, r8 | 13,168 | 13,168 | E_HIA_COST_INCOMPLETE |

The different plans produced four distinct artifact hashes. Neither plan
reduced the chosen objective, total file size. The test deliberately permits
ties on that metric to isolate the existing strict cost condition. In both
runs the service refused adoption and returned the identical refusal for
the same request. The private slot remained absent with generation and
epoch zero. This observation covers an in-process client and real local
native builds and execution. It does not qualify a deployed service,
network transport, or a complete cost model.

## Replay

Use the pinned Linux x86-64 checkout
`c53a47f1727609d48b5a8464fc41dfc03d2b9bc7` with a successful cold report
and its original B3 image, GNU ld and the repository's Z3 bindings. Set
EXAMPLE to this example directory in a checkout that includes its sibling
proposer. Execute in the clean compiler checkout. Use an independently
retained SHA-256 for the original cold report. The observer creates a
temporary service and compiler selection and removes them after the run.

```sh
python3 -IB "$EXAMPLE/observe.py" "$COLD" "$COLD_PIN"
```

The [retained result](evidence.json) binds the particular cold report and
two scripts. A fresh cold run changes the report digest.
