# Cold replay timing and M3 installation

One clean run of c3c4409 produced a complete [14-step projection](over-budget.json)
with a passing child status and eleven true cold checks. The nested qualification
reported 177,068,001,809 ns. The aggregate clock reported 190,396,096,378 ns.
This run is excluded from the accepted installations.

The child process owner checks timely child exit and cleanup. The aggregate
clock in `tools/replay_hia_selfhost_cold.py` also spans report handling and both
source-manifest rechecks. The previous M3 driver checked the declared 180 s
limit and child status. The independent M3 evidence checker has always required
the measured aggregate time to be strictly below that limit. The new driver
requires a positive integer elapsed time below 180,000,000,000 ns before M0.
Neither the child timeout nor the aggregate threshold changed.

The [test](check.py) feeds the retained projection to the driver at the cold
return boundary, verifies that the driver asks for no second stage and checks
that the independent observer also refuses the projection. This exercises the
admission decision without starting an installation. The retained cold report
had SHA-256 `c8f82b42e7b9bf022026256b1f844de5cddb39cb8268897ae2a3ee1d7646b846`.
The complete run had SHA-256 `714297d7ef204910e33453a98979a7bcc8e2cf9317dccccde7e241dae8d9a703`.

Run `python3 -IB docs/evidence/hia-native-c3c4409/check.py` and
`python3 -B tools/run_hia_unittest_gate.py tests.test_hia_m3_chain`.

A new [installation](m3.json) of the same commit used a separate private
checkout with the original wall limits. The cold run took 142.42 seconds.
All 14 steps passed, including the three installed Worker variants. The
[separate replay](../../../experiments/hia_m3_agent/c3c4409.json) checked
the generation bodies, private compiler and edited successors. The original
over-budget report remains rejected.
