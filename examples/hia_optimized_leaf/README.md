# Propose a register plan for one HIA scalar leaf

An Agent can fold two wrapping additions by 1 and 2 into one addition by 3.
The original function first computes `x xor 255`. The candidate keeps this
step. The supplied context uses an exact signed 32-bit immediate for 255
and a signed 8-bit immediate for 3.

Run the proposal from the repository root on Linux. It reads the candidate
and context and writes one JSON plan to stdout. It needs no compiler manifest.

```sh
python3 -B -m examples.hia_optimized_leaf.propose \
  --candidate examples/hia_optimized_leaf/candidate.hepta \
  --context examples/hia_optimized_leaf/context.json
```

`core_sha256` pins the candidate's verified Core. Supply the plan version and
a nonempty ordered subset of `rdx`, `r8` and `r9`. For v2, also supply every
constant and operation form. For v1, omit both form maps. The tool reuses
[the existing assignment proposer](../../tools/qualify_hia_selfhost_leaf_plans.py).
It picks the first free listed register at each definition. An input's last
use and the output of that instruction overlap. Even an embedded constant or
a dead write needs a register. The tool rejects incomplete placement and
rechecks the plan against the candidate.

In this example `x` and `mask` occupy `rdx` and `r9` through the XOR. Its
output uses `r8`. Once the XOR is complete, `delta` can reuse `rdx` and
`y` can reuse `r9`. Restricting the order to two registers fails at the XOR.

## Verify the proposed rewrite and build

Run this step separately on Linux x86-64 with the pinned Z3 package and GNU
ld. Supply a new output path and the independently reviewed [native v2
producer manifest and digest](../../docs/HIA_NATIVE_SCALAR_LEAF_IMMEDIATES_V2.md).

```python
from pathlib import Path
from examples.hia_optimized_leaf.propose import propose_leaf_plan
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_api import build_optimized_core_leaf

folder = Path("examples/hia_optimized_leaf")
original = assemble_program((folder / "original.hepta").read_text())
candidate = assemble_program((folder / "candidate.hepta").read_text())
plan = propose_leaf_plan(candidate, (folder / "context.json").read_bytes())
receipt = build_optimized_core_leaf(
    original, candidate, output,
    machine_plan=plan, manifest=producer_manifest, manifest_sha256=reviewed_pin,
)
```

The [checked builder](../../docs/HIA_OPTIMIZED_SELFHOST.md) verifies the Core
rewrite, invokes the selected native HIA producer, links the object and
checks the actual ELF. The caller controls the producer and output. This
example does not install a slot, execute the program or establish a speedup.

## Replay

The test uses the matching cold compiler to build both producers. It checks
the original Core interpreter against the loaded v1 and v2 functions for all
256 inputs with two high-bit patterns. It runs the v2 build a second time
and compares the object and final image bytes.

```sh
HEPTA_HIA_SOURCE_BUILD_COLD_REPORT=/absolute/cold.json \
  python3 -B tools/run_hia_unittest_gate.py tests.test_hia_leaf_proposal
```
