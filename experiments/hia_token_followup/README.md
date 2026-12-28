# P1 · Longer HIA token spans and register placement

The new HIA source and plan achieved paired speedups of **1.075×** on the
historical workload, **2.405×** on fresh arithmetic programs and **1.496×**
on a new JSON byte workload over the [previous planned HIA word loop](../hia_token_optimized/README.md).
The source change accounts for most of the gain. Even on the generated
programs, the closest result, HIA took 1.032× the Rust time and 1.732×
the C++ time.

## Timing results

Median elapsed milliseconds per sweep, from six medians of six blocks
each. The first four rows separate the effects of source and register
placement on the existing direct backend.

| Counter | Historical | Generated | JSON bytes |
|---|---:|---:|---:|
| Previous HIA source and plan | 253.092 | 60.487 | 84.000 |
| Previous HIA source, new placement | 248.338 | 59.646 | 84.085 |
| Extended HIA source, previous placement | 242.262 | 25.024 | 56.772 |
| Extended HIA source, new placement | 243.202 | 25.022 | 56.381 |
| Rust 1.95.0, opt-level 3 | 90.269 | 24.382 | 13.782 |
| G++ 14.2, -O3 | 64.237 | 14.498 | 13.248 |

Paired ratios divide times within the **same block** before computing
process medians and their median. They differ from quotients of the
displayed marginal times. Only same-run comparisons usefully control for
host variation. The prior HIA object hash reproduced exactly.

| Paired comparison | Historical | Generated | JSON bytes |
|---|---:|---:|---:|
| Prior / new placement only | 1.019 | 1.004 | 1.009 |
| Prior / source change only | 1.084 | 2.405 | 1.488 |
| Prior / combined | 1.075 | 2.405 | 1.496 |
| Combined faster than prior, blocks | 28/36 | 36/36 | 36/36 |
| Combined / Rust | 2.710 | 1.032 | 4.089 |
| Combined / C++ | 3.637 | 1.732 | 4.197 |

On the generated set HIA trailed Rust in 30 of 36 blocks. The six
process-level HIA/Rust ratios ranged from 0.991 to 1.076. On the new
source the changed placement won only 19, 15 and 20 blocks respectively.
The evidence does not justify selecting that placement universally.

## Candidate and workload selection

[candidate.py](candidate.py) emits directly assemblable HIA by replacing
specific blocks of the previous v9 source. A long identifier can now
continue in seven-byte spans with full ASCII case, digit, dot and
underscore tests. Strings re-enter the word path when the forced stop
falls on lane seven. Numeric runs use an independent decimal mask.
The symbol path can consume one following space. Eight-byte loads
retain the length guard. The historical punctuation set, read-only
1 MiB ABI and lexical failure result remain unchanged.

[placement.py](placement.py) selects weighted nonoverlapping inclusive
scalar live intervals over five register tracks. Each use contributes
1,000 cost units, finishing within the block adds 200 and duration
reduces the score. Residual paths can revise earlier interval choices.
The Agent supplies the result to the existing v5 plan checker. For the
extended source, the change assigns 348 scalars instead of 338 and
reduces the local frame from 1,088 bytes to 1,008. The final object
contains 10,941 text bytes. The sole undefined symbol of each HIA object
is the trap function `abort`.

Development explored block layout, branch selection, placement and source
edits using every eighth entry of the historical file list. The original
loop had already been tuned on that corpus. The final source generator
and placement script hashes were fixed in [evaluate.py](evaluate.py)
before the two new workloads were timed. [fresh.py](fresh.py) recreates
both. Each fresh input hash is checked against the old population.

| Population | Inputs | Over 1 MiB | Lexical refusals | Timed files | Timed bytes | Tokens |
|---|---:|---:|---:|---:|---:|---:|
| Historical .hepta | 411 | 0 | 2 | 409 | 50,108,838 | 16,664,569 |
| Generated arithmetic | 160 | 0 | 0 | 160 | 6,421,246 | 866,996 |
| Archived .json | 975 | 3 | 258 | 714 | 15,102,283 | 1,072,312 |

The generated programs use 512 arithmetic or constant instructions per
function with varied names, operands and constants. Every program passed
the pinned Agent assembler. The JSON workload covers every regular
`.json` file in the frozen Git archive. It measures the same lexical
counter on a different byte distribution. It does not parse JSON.
The three oversized files total 4,272,016 bytes and were excluded before
calling the counter. Lexical refusals total 5,351,831 bytes in JSON and
487 bytes in historical source. Every in-range file and the previous
86,374 controls and six ABI guard checks agreed across the linked
implementations and reference judgments. [fresh.jsonl](results/fresh.jsonl)
lists new inputs, hashes, exclusions, oracle results and generated Core
identities.

## Reproduction and limits

The harness rebuilds Git tree `8476a26e6890ff57d5525af0154adc89d94c57b6`,
checks the prior build identities, and reuses the prior six-entry C loop
with four symbol and name pairs changed. Rust and C++ objects are reused
unchanged. Each workload uses a balanced six-row Williams design with
six fresh sequential processes on logical CPU 8 of one shared Intel Xeon
Platinum 8573C host. Each process warms every entry once. The
[648 sweeps](results/measurements.json) include elapsed and thread CPU
times, checked totals, pairing keys, identities and all derived ratios.
[plans.json](results/plans.json) records the exact plans. Timing excludes
generation, admission, input loading, correctness checks and warmup.

[verify.py](verify.py) applies independent local bit-vector contracts to
the measured HIA Core. It checks every block, including the extended
span search, taken edge arguments, load bounds, shift counts, successor
premises and cursor progress. The retry length ranges over all three-bit
values. Its only incoming edge is checked against a scalar lane search
that always returns an index from 0 to 7. All 29 local premises were
satisfiable and all 29 disagreement queries covering 224 conditions were
unsatisfiable. The [local results](results/local_checks.json) do not
prove whole-program equivalence or machine-code refinement.

Use the preceding experiment's pinned toolchain and Python environment
with Z3 4.15.4. Supply an absolute `--rustc` path if needed.

```sh
set -eu
e=experiments/hia_token_followup
out=$(mktemp -d)
python3 -I -B "$e/candidate.py" > "$out/extended.hepta"
python3 -I -B "$e/evaluate.py" --output "$e/results" --replay
python3 -I -B "$e/verify.py" > "$out/local_checks.json"
cmp "$e/results/local_checks.json" "$out/local_checks.json"
python3 -I -B "$e/evaluate.py" --output "$out/fresh"
```

Replay rebuilds and rechecks judgments and statistics. Only a fresh run
produces new clock samples.
