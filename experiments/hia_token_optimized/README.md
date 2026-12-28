# P1 · Contextual HIA token counting

The fastest HIA candidate achieved a **4.36× paired speedup per
sweep** over the original bootstrap counter. It took **2.81 times the Rust
time and 3.64 times the C++ time**. The original, the candidates, Rust and
C++ ran in the same executable on the same bytes. In all 36 blocks, the
planned word loop beat the original HIA and trailed both Rust and C++.

| Implementation | Wall ms | MB/s | Local frame bytes | Text bytes |
|---|---:|---:|---:|---:|
| Original HIA bootstrap prefix | 1,050.552 | 47.70 | Multiple functions | 13,497 |
| HIA byte loop with plan | 359.912 | 139.23 | 752 | 6,234 |
| HIA word loop, default | 268.359 | 186.72 | 2,848 | 11,346 |
| HIA word loop with plan | 242.499 | 206.64 | 896 | 8,561 |
| Rust 1.95.0, opt-level 3 | 86.750 | 577.62 | — | — |
| G++ 14.2, -O3 | 66.954 | 748.41 | — | — |

The register and instruction plan improved the word loop in 31 of 36
blocks, with a paired speedup of 1.10×. The byte loop took 1.49 times the
planned word loop's time. The original HIA prefix contains unused helpers,
so its full text length overstates the reachable code size.

## Agent choices and boundaries

The HIA sources are standalone counter experiments. The original lexer,
language, compiler and Worker policies have no edits here. Inputs use the
original lexer's punctuation set at Git revision
`8476a26e6890ff57d5525af0154adc89d94c57b6`, including its two historical
wildcard refusals. The candidates share the original read-only buffer
contract, trap effects, invalid-token sentinel, 1 MiB extent and checked
64-bit ABI return word. Each native candidate has just the trap function
`abort` as an undefined symbol. The C runner supplies the harness only.

- [lanes.hepta](lanes.hepta) fuses token counting with recognition in Core
  v8. It handles common lowercase names and digits inline. It checks other
  name continuations, whitespace, punctuation, quoted strings and escapes
  on explicit scalar paths.
- [swar.hepta](swar.hepta) uses Core v9 little-endian 64-bit buffer loads
  to test up to eight bytes in parallel within one register. Both word
  loads have an eight-byte remaining-length guard. Clearing each high bit
  before adding repeated byte constants prevents carries between lanes.
  The original high bits are then included in the stop mask. A set bit in
  lane seven caps a speculative run. Multiplying the isolated lowest bit
  by `0x0001020304050607` places the first stop index in the high byte.
  A fast name path consumes only a lowercase/digit span and a recognized
  separator. A fast string path resumes only after a closing quote. Other
  stops transfer to scalar handling at the stop byte, including escapes,
  uppercase letters, dots, underscores, non-ASCII bytes and the final byte.
- [plan.py](plan.py) assigns short-lived scalars to five checked registers,
  uses narrower immediates where exact and requests register conditional
  moves. The existing v5 plan checker verifies register lifetimes and frame
  layout. The two word-loop variants differ in the selected plan and the
  public symbol needed for distinct linkage. [plans.json](results/plans.json)
  stores the exact submitted plans.

## Evidence

[measure.py](measure.py) first recreates the [P1 baseline](../hia_token_corpus/README.md)
and checks its tool identities and object hashes. It reuses the original
Rust and C++ objects, the original direct HIA object and the exact frozen
timed byte stream. It checks the independent Python byte-regex oracle for
each file. All six linked entries agreed on 411 files totaling 50,109,325
bytes, 86,374 controls including 73,685 invalid inputs, and six ABI cases.
The controls include all two-byte inputs, all byte values at sixteen
positions within four scanner contexts, truncated combinations and
maximum-length examples. The additional checks are untimed. One sweep
counts 16,664,569 tokens over 409 accepted files totaling 50,108,838 bytes.
The two excluded files total 487 bytes. See [files.jsonl](results/files.jsonl).

Six sequential processes pinned themselves to logical CPU 8 on an Intel
Xeon Platinum 8573C. After a full warmup per counter, each ran a six-row
Williams design. Each position is balanced, every pair occurs three times
in each order and each ordered pair occurs once as direct neighbors. The
first row rotates per process. [measurements.json](results/measurements.json)
retains all 216 sweeps, identities and both clock readings. Wall times are
medians of process medians using CLOCK_MONOTONIC_RAW. Speed ratios first
divide times within each block. The within-process medians of the original
over the planned word loop ranged from 4.27 to 4.44. The paired median
based on thread CPU times was 4.34. These are exploratory measurements on
one shared host. The candidates were developed using this corpus, so a
fresh workload is needed to assess generalization.

[check_steps.py](check_steps.py) independently interprets the subset of
operations in the measured word loop using Z3 bit vectors. It checks 23
local Core block contracts with 171 conditions, including byte and word
bounds, shift counts, branch decisions, taken-edge arguments, successor
premises and cursor progress. For the two word paths it compares against
a scalar first-stop search over eight arbitrary byte lanes. The cursor is
bounded and cannot move backward. Edges that leave it unchanged must
increase a finite rank. Each local premise was satisfiable and every
disagreement query was unsatisfiable under that premise. The local models
and hashes are recorded in [local_checks.json](results/local_checks.json).
There is no end-to-end equivalence proof against the original lexer or
formal proof of the emitted machine code in this experiment.

## Reproduce

Use the pinned P1 toolchain, the original Git object, Python 3.12 and
z3-solver 4.15.4. The scripts accept an absolute `--rustc` path for
measurement and replay. Run from the repository root.

```sh
set -eu
e=experiments/hia_token_optimized
out=$(mktemp -d)
python3 -I -B "$e/measure.py" --output "$e/results" --replay
python3 -I -B "$e/check_steps.py" > "$out/local_checks.json"
cmp "$e/results/local_checks.json" "$out/local_checks.json"
python3 -I -B "$e/measure.py" --output "$out/fresh"
```

Replay checks the historical statistics and reruns the judgments. Fresh
measurements generate new timing samples. Timing variance is expected.
