# A bounded agent edit through M3 and Rust MCP

The original u8 function computes `(x + 23 + 233) mod 256`. The deterministic
client identifies inverse constants and proposes `x`. It verifies every input,
allows the baseline and the equivalent revision to proceed, and blocks a wrong
candidate `x + 1` with counterexample 0. The baseline and revision emit 832 and
776 bytes, with 172 and 120 bytes of text. Neither is installed or executed.
This measures a single, deliberately constructed task. It does not estimate
a model's ability to select an optimization.

| Route | Calls | Evidence |
| --- | ---: | --- |
| M3 Direct Worker | 44 | [Replayable records](m3) |
| M3 Core Worker | 44 | [Replayable records](m3-core) |
| M3 JSON/Core Worker | 50 | [Private replay summary](json-summary.json) with six extra reads |
| M3 Direct via Rust MCP | 43 plus one RPC refusal | [Request and terminal bindings](mcp-summary.json) |

Every route produced the same two objects and refused the v5 instruction
plan, shared-library output and alternate backend. A client may revise Core
in these M3 profiles. The separate default direct backend accepts a supported
machine plan. The RPC refusal created zero jobs. The other 43 jobs reached a
confirmed terminal state. These calls are additional to the qualification
matrix in [capacity-m3](../capacity-m3).

The first JSON experiment stopped after call 44 when the policy blocked
export of a transcript containing private installation paths. The new
[JSON client](../plan-json) replays the original bytes in memory on the
qualification host and publishes an allowlisted summary. It checked 25 owner
bindings, 75 image fields and 75 manifest fields with no unexpected private
fields. Neither the JSON trace nor the loopback transport's private files are
included. The two Direct/Core archives are actual Worker transcripts.

Run the first command here with standard Python. For the subsequent commands
use the pinned clean Hepta checkout and dependencies in [plan-admission](../plan-admission).
The [MCP protocol tests](../plan-mcp) and [independent machine checks](../m3-object-review)
have their own prerequisites. The latter include explicit ABI and stack
conditions for the two fixed functions. Their conclusions are separate from
the Worker's own same-producer re-encoding check.

```sh
python3 -I -S -B check.py
python3 -I -B ../plan-admission/m3.py replay --checkout "$CHECKOUT" --evidence m3
python3 -I -B ../plan-admission/m3.py replay --checkout "$CHECKOUT" --evidence m3-core
```
