# A measured plan decision written in HIA

[choose.hepta](choose.hepta) is a single effect-free HIA assembly v2 function
over primitive Core v8. The routine makes the final choice. The Python caller
admits the candidate images, prepares costs for a fixed workload and checks
the result against an independent integer oracle. No compiler default, worker,
agent permission or adoption slot changes.

## Decision contract

Six unsigned 64-bit inputs describe costs in nanoseconds for the same work.

| Input | Meaning |
| --- | --- |
| `direct` | Incumbent cost |
| `planned`, `leaf` | V5 and leaf-v2 base costs |
| `planned_charge`, `leaf_charge` | Extra cost or uncertainty allowance for each candidate |
| `min_gain` | Required positive saving below the incumbent |

A zero base represents an unavailable alternative. The largest u64 value
marks an unknown cost. Zero charge is allowed only when explicitly supplied.
Missing direct cost or minimum gain, zero minimum gain and a gain larger than
the incumbent force action 0. Each alternative needs a positive measured cost
and a known charge. If the sum wraps, that alternative is ineligible. The
selector uses the subtraction only after checking the required gain against
the incumbent. It returns 1 for V5 or 2 for leaf only when the unique lowest
admissible sum meets the minimum saving. A tie or lack of a qualifying choice
returns 0, keeping direct.

## What the measurements support

The fixed workload is one hot batch of 2,097,152 calls from the
[existing benchmark](../../benchmarks/hia_scalar_comparison/README.md).
For each kernel we sort 30 batch durations from the CPU 7 pass. We use
the eighth value for direct and the fifteenth for each alternative, then
charge each alternative the gap from its fifteenth to its twenty-third
value. These are nearest-rank quartiles. We require a saving of at least
one percent of the direct reference, rounded up to a whole nanosecond.
This conservative separation rule is a policy choice. It carries no
statistical significance claim. The charge describes timing variation.
Build, verification, deployment and dispatch costs were outside the recorded
timing window. The separate lifecycle decision supplies unknown charges
and consequently keeps direct for every kernel.

The replay rechecks source pins, sample order and costs. It rebuilds all nine
HIA images, requires the original proof and live-mapping checks, compares
their complete recorded identities, and reruns 256 byte inputs per image.
The first pass chooses leaf for all three hot kernels. A control that excludes
leaf keeps direct for offset and selects V5 for affine and mix.

The driver serializes these decisions and unloads the selector before reading
the CPU 6 file. It verifies both passes measured the same images and workload.
Both historical records were available when designing this experiment.
The second pass serves as a retrospective holdout.

| CPU 6, three kernels × 30 batches | Total recorded time (ns) | Selected / reference |
| --- | ---: | ---: |
| Direct | 1,151,154,209 | 0.401675 |
| V5 | 1,111,410,371 | 0.416039 |
| Always leaf v2 | 462,389,828 | 1.000000 |
| Rust | 462,264,741 | 1.000271 |
| C++ | 465,243,832 | 0.993866 |

The policy ties the strongest fixed HIA choice exactly on this workload.
The timings exclude the selector itself. There is no observed incremental
gain over always using the eligible leaf implementation and no evidence for
a general lead over Rust or C++. The Rust and C++ values come from the original
paired samples. The replay does not rebuild these two references.

## Validation and reproduction

Use the same Linux x86-64 environment as the benchmark, including GNU
binutils, procfs and memfd sealing. Run from the repository root.

```sh
python3 -B tools/run_hia_unittest_gate.py experiments.hia_plan_selection.test_selection
python3 -m pip install z3-solver==4.15.4.0
python3 -B experiments/hia_plan_selection/replay.py
python3 -B tools/run_hia_unittest_gate.py experiments.hia_plan_selection.native_controls
python3 -m pip install unicorn==2.1.4 pyelftools==0.32
python3 -B tools/run_hia_unittest_gate.py experiments.hia_plan_selection.instruction_controls
```

Use `--output` with a new path to retain a replay. [OBSERVATION.json](OBSERVATION.json)
records the tested inputs, frozen choices, object, final image and query digests.

The source policy check searches all six u64 words symbolically for any
divergence between the independent Core model and a widened 66-bit cost
objective. The loaded x86-64 implementation uses an explicit v3 plan with
register-only CMOV for scalar selection. The supplied-byte Safe Core checker
must discharge all five original obligations. A sealed image is bound to
its actual executable mappings before and after calls. We compare 146
control cases and nine benchmark decisions across the VM, native function
and unbounded integer oracle. The negative control replaces a carry check
and requires the policy proof to reject that source. These checks depend on
the trusted Python models, solver, loader and hardware assumptions.

The optional instruction controls exercise both unplanned Linux x86-64 and
Linux AArch64 direct objects for the 146 controls under emulation. Comparisons,
boolean logic and selection exceed the narrow mobile scalar subset. This
experiment supplies no mobile, Darwin or native AArch64 qualification.
