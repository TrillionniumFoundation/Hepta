# Robust horizon gate for contextual macro-plan selection

The earlier experiments found inconsistent branch profitability and negative
net value after overhead. A conservative policy must first decide whether
any context has replicated positive gain before spending on per-context
profiling. The incumbent is unchanged if no context qualifies.

For each context and independent training session, take the lower empirical
20% paired execution-time saving (incumbent minus proposed plan). Let
`g` be the minimum of these integer savings across sessions, measured in
nanoseconds per `C` calls. For a hypothetical isolated adoption of that
context, charge the full one-time actual training/reproof cost `K`; this
is conservative rather than an additive global cost ledger. At expected
call count `H`, require strictly `gH > KC`. If `g <= 0`, there is no
positive break-even horizon. Otherwise the first strict horizon is
`floor(KC/g)+1`. No floating rounding or positive selection at equality.

This is a deterministic empirical margin rule, not a statistical guarantee,
native NDU integration, or optimizer authority. It can form a conservative
admission component of a contextual utility policy; independent semantic
proof and all runtime gates remain separately mandatory.

Actual replay of the exact two retained training sessions: all nine
minimum margins are negative; no branch adoption at horizons of one million,
100 million, ten billion or one trillion future calls. The actual one-time
training and additional branch reproof costs total 4,910,809,887 ns. Because
all choices are incumbent, future per-context profiling need not be invoked
for this policy. The previously measured held-out CPU records are replayed
only after decisions are frozen. No new timing run, measured speedup, or
recovery of the already-paid training cost is asserted. Exact arithmetic,
equality, conflicting-session and invalid-horizon controls passed.

```sh
python3 -B robust_horizon_gate.py result.json repeat.json /abs/new-robust-replay.json
```
