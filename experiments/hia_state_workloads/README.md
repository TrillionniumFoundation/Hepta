# Histogram and stateful JSON indexing on a real repository

This study uses the ordinary checked direct x86-64 compiler at
[0833b58](https://github.com/TrillionniumFoundation/Hepta/commit/0833b58fbced0cbeac2c45b3349ad9474f9aa81d).
The historical checkout supplies both the compiler and all input bytes.
`tasks.hepta` goes through `assemble_program` and
`build_program_machine` with two explicit borrowed-buffer exports.
The HIA object uses no machine plan, special scan profile, fallback,
assembler, or C, Rust or LLVM code generator. The default external
linker builds the shared library. The driver rebuilt that library after
timing and compared every byte with the first build.

* **Histogram** consumes every tracked file in sorted pathname order,
  including binary data. All 4,644 files total 135,051,864 bytes.
  Each of the 129 bounded calls increments 256 little-endian 64-bit
  bins in a caller-provided buffer. The test checks every bin in each
  chunk against an independent Python Counter, plus the complete
  return value. There are 33,024 individually compared bin values per run.
* **JSON structural index** consumes all 979 tracked JSON files in
  sorted pathname order. Each document must first decode with Python's
  JSON parser. All 24,884,893 bytes receive a label. The labels are
  opening quote, closing quote, the exact structural punctuation
  outside strings, or zero. A three-state machine carries its state across
  8,191-byte chunks. Of 3,039 returns, 2,022 ended inside a string and
  20 after an unpaired escape. An independent matcher finds complete
  quoted spans and computes each boundary state from backslash parity.
  Every label and all 3,039 returns must agree. The workload extracts
  the structural index only. Full grammar validation and DOM construction
  are outside the timed code.

The language implementations share a five-argument borrowed-byte ABI.
The return packs a 32-bit ABI status and a 32-bit result. Each library
passed 1,068 controls including every byte and JSON state, invalid
ranges, nulls, aliasing, overlapping buffers, unaligned histogram writes
and wrapping 64-bit counts. Six deliberately incorrect references
produced the expected native mismatch exit with the first differing
offset. Those six diagnostics are retained separately. The driver
retains failed calls in the run list and rejects a failed qualification.

## Results

All 144 measured processes and all six warmups returned exact results.
On this machine, the ordinary HIA path took **24.88× the Rust time and
23.09× the C++ time** for histograms. For JSON indexing the ratios
were **14.60× and 13.14×**. The measurements establish a substantial
performance gap for these two workloads. The earlier specialized
SIMD scan results cannot be extrapolated to them.

| Workload | Library | Median ms | P95 ms | Median CPU ms | Peak RSS KiB |
| --- | --- | ---: | ---: | ---: | ---: |
| Histogram | HIA | 2,245.807 | 2,335.957 | 2,243.890 | 133,912 |
| Histogram | Rust | 90.259 | 114.158 | 90.269 | 134,212 |
| Histogram | C++ | 97.257 | 112.517 | 97.197 | 135,892 |
| JSON index | HIA | 730.277 | 849.903 | 730.217 | 50,460 |
| JSON index | Rust | 50.021 | 58.306 | 50.027 | 50,696 |
| JSON index | C++ | 55.585 | 56.820 | 55.587 | 52,376 |

For each task and language, 24 measured invocations followed one
warmup. Each invocation was a separate process. The order used all six
language permutations four times each, with a deterministic shuffle.
The two tasks alternated their relative positions by round. The native
observer used one logical CPU of an Intel Core i5-3230M and ran at
niceness 15. The Rust 1.98 and Clang++ 18.1 controls used optimization
level 3 and native CPU targeting. Frequency and other system activity
were left to Linux.

Elapsed milliseconds include the complete chunk-call loop, result
stores and state transport. Input preparation, loading, prefaulting,
zeroing the output buffers, the correctness comparisons and teardown
are outside that interval. The 95th percentile uses the nearest-rank
rule. CPU time is the sum of user and system time over the loop.
The maximum high-water RSS is the highest Linux `VmHWM` among the
24 processes, sampled after the loop and before mapping the reference.
It includes the loader, library, input mapping and output. It is a
whole-process measure. The receipt also records the high-water value
immediately before timing, page faults and context switches.

## Replay

Python 3.11 or newer can audit the retained record and exercise the
negative tests without a compiler or device. Run from this directory.

```sh
python3 -IB audit.py
python3 -IB test_cases.py
```

For complete data replay, supply a separate clean checkout at the
pinned commit. The driver checks the Git tree and file identities.
Use the compiler's supported Python on Linux x86-64 with `cc`,
`clang++-18`, `rustc` and `taskset`. Choose a permitted idle CPU.
The recorded run used logical CPU 2. The output directory must be new
and outside the frozen checkout.

```sh
set -eu
root=/absolute/path/to/Hepta-at-0833b58
work=$(mktemp -d)
export TMPDIR="$work"
nice -n 15 python3 -IB audit.py --source "$root"
nice -n 15 taskset -c 2 python3 -IB measure.py --source "$root" --out "$work/trial"
```

The checkout identity, compiler and object hashes, source files,
input and reference hashes, controls, order and per-process measurements
are in `results.json`. The audit pins this historical observation.
Fresh runs have their own observations and timing hashes.

## Explicit current-checkout runs

`current.py` runs the same two programs, independent complete-output oracles,
1,068 controls per library, six deliberately incorrect references, 24 measured
processes per cell and original shuffled order on a named current commit.
The producer must run from its own clean checkout, including ignored files;
source selectors and hidden index flags are rejected before building or timing.
The historical driver, source programs, observer and published observations
above remain pinned to their original revision.

```sh
python3 -IB experiments/hia_state_workloads/current.py \
  --source /absolute/clean/checkout --commit FULL_40_CHARACTER_COMMIT \
  --out /absolute/new/result --cpu ALLOWED_LOGICAL_CPU --cpp /usr/bin/clang++-20
```

The current driver keeps every child process's original output and terminal
outcome, including failures and timeouts. It checks the complete source and
all timed binaries again after measuring, independently rebuilds the HIA
shared library byte for byte, and retains the four executable artifacts.
Results cover histogram updates and stateful JSON structural indexing; their
performance is measured separately from the specialized SIMD scan profiles.

## Explicit v5 plan on the unchanged programs

`current_planned.py` adds a fourth arm, `hia_plan`, to the current-checkout
experiment. `plan.py` supplies one hand-specified, Core-bound v5 machine plan
for the original `tasks.hepta`. The existing production verifier checks the
closed-block inclusive scalar lifetimes, staged edge copies, callee saves,
leaf opcode inventory and compact stack frames. Histogram word loads and
stores use only the existing callee-saved value-register set. They are not
added to the r8/r9 leaf whitelist; only the JSON function uses those registers.
The plan also explicitly selects exact short immediates and register-only
scalar CMOV. It does not change the compiler's ordinary path or add automatic
profitability search. These finite checks do not prove whole-backend refinement.

```sh
python3 -IB experiments/hia_state_workloads/current_planned.py \
  --source /absolute/clean/checkout --commit FULL_40_CHARACTER_COMMIT \
  --out /absolute/new/result --cpu ALLOWED_LOGICAL_CPU --cpp /usr/bin/clang++-20
```

All four libraries execute the original 1,068 ABI controls and both deliberately
incorrect references. The same original observer and complete-output oracles
read every tracked file and every tracked JSON document from the named current
checkout. Rust and C++ retain their original sources and compiler options.
One warmup and 24 measured rounds produce 200 native processes, of which 192
are measured. All 24 arm permutations appear once in a deterministic shuffle;
each arm occupies each position six times and each directed neighbour pair
occurs six times. The two workloads continue to alternate position by round.

The producer retains every sample, original process stream and terminal
receipt, exact corpus and reference bytes, all five executables, the emitted
plan and production preservation witnesses. It keeps that stage on failure
as well as success. After timing it rechecks the entire checkout and every
input and binary, then rebuilds both HIA libraries byte for byte. A failed or
incomplete observation fails qualification. Performance summaries include all
24 samples per arm, paired per-round plan speedups, median reductions (including
negative reductions for a slower plan) and both HIA-to-Rust/C++ ratios. The
historical result above is not used as a paired timing denominator.
