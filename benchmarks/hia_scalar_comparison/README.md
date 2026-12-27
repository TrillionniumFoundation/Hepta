# Out-of-line unsigned byte kernels on Linux x86-64

This benchmark compares the same public call across five implementations.
The three kernels apply an offset, an affine transform, or a sequence of
wrapping addition, XOR, AND and subtraction. All use the low byte of the
argument and return a zero-extended byte in a full 64-bit result register.

## Reproduce

Use a Linux x86-64 host with procfs, memfd sealing, GCC, G++, GNU binutils,
Python 3.12 or later and rustc on PATH. The HIA validation dependency is
`z3-solver==4.15.4.0`. Run from the repository root with a fresh output path.

```sh
python3 -B benchmarks/hia_scalar_comparison/compare.py \
  --rounds 30 --calls 2097152 --seed 617 --output /tmp/hia-byte-comparison.json
```

The runner pins its calling thread to the first allowed logical CPU by
default. Select an allowed CPU with `--cpu`. The JSON retains raw nanosecond
batches, execution order, exact plans, source and image hashes, tool versions,
CPU, median and inclusive quartiles. The paired time ratios divide the
candidate's elapsed time by the reference's elapsed time within each round.
Values below one indicate shorter observed time for the candidate.

## Controls and scope

* Each HIA source is assembled once to checked primitive v8 Core for all three
  plans. Direct uses the default producer. V5 explicitly assigns the ordered
  values to r8, r9 and r12, selects compact instruction forms and omits
  eligible stack slots. Leaf v2 explicitly uses r8, r9 and rdx, with immediate
  operands where supported. These choices were fixed before measurement.
* Each HIA image must pass the independent Safe Core check with its original
  five solver obligations. The runner checks the live mappings against the
  same artifact bindings before and after the calls. All five implementations
  use sealed images. Rust and C++ are trusted local builds tested against
  the same finite oracle. The SMT check applies only to HIA.
* Both baselines target generic x86-64 with level-three optimization and emit
  one PIC object per function. GNU ld links each reference object without
  startup code. All functions share the SysV `uint64_t(uint64_t)` register
  interface. The C runner makes one indirect call per input and observes
  the full return value. It checks each of the 256 low bytes under four upper
  word patterns against the HIA interpreter before timing.
* After one warmup batch per method, ten-round groups balance each method's
  position and each directed neighboring pair within rounds. Order is seeded.
  Each round uses the same permutation of 256 low bytes across all methods.
  Every batch checks its result sum. CLOCK_MONOTONIC_RAW covers the compiled C
  loop, input arithmetic, call, return and sum. It excludes Python dispatch,
  proof, build and load. No timing outliers are removed.
* Sizes cover the linked `.text` section, including any wrapper and trap path.
  These hot calls can be dominated by call overhead, host scheduling and
  frequency changes. Pinning a thread does not reserve a physical core.
  This protocol excludes inlining, cross-function optimizations, workloads
  involving memory or control flow, throughput of vectorized loops and mobile
  machines. Quartiles describe the observed sample, without a significance test.

## Local observation

On an AMD EPYC 9V74 host with rustc 1.90.0, GCC/G++ 14.2.0 and GNU binutils
2.44, each pass used 30 rounds of 2,097,152 calls per method and kernel.
The first pass used CPU 7 and seed 617. A repeat used CPU 6 and seed 1617.
All fifteen compiled image hashes matched across passes.

The first pass measured the following median nanoseconds per call, with
the middle half of the sample in brackets.

| Kernel | HIA direct | HIA v5 | HIA leaf v2 | Rust | C++ |
| --- | --- | --- | --- | --- | --- |
| Offset | 5.17 [5.10, 5.24] | 5.16 [5.10, 5.33] | 2.07 [1.85, 2.56] | 2.30 [1.87, 2.61] | 2.45 [2.16, 2.61] |
| Affine | 5.95 [5.83, 6.09] | 5.54 [5.44, 5.61] | 2.68 [2.62, 2.76] | 2.64 [2.41, 2.73] | 2.60 [1.93, 2.71] |
| Mix | 6.35 [6.28, 6.41] | 5.77 [5.69, 5.83] | 2.39 [1.74, 2.43] | 2.42 [2.40, 2.44] | 2.43 [2.40, 2.44] |

Linked text sizes in bytes were stable across both passes.

| Kernel | HIA direct | HIA v5 | HIA leaf v2 | Rust | C++ |
| --- | ---: | ---: | ---: | ---: | ---: |
| Offset | 197 | 176 | 21 | 8 | 7 |
| Affine | 247 | 205 | 38 | 9 | 9 |
| Mix | 344 | 260 | 48 | 26 | 16 |

Across both passes the direct backend took 2.03–2.88 times the baseline
time by median paired ratios. V5 reduced text size in every case. Its
offset time stayed close to direct. The leaf-to-Rust median paired time
ratios ranged from 0.987 to 1.003 and leaf-to-C++ from 0.926 to 1.009.
All twelve leaf/reference interquartile intervals included one. These
results support testing explicit leaf selection for eligible small kernels.
They do not establish a consistent lead over either optimizing compiler.

The [CPU 7 sample](observations/cpu7-seed617.json) and
[CPU 6 repeat](observations/cpu6-seed1617.json) preserve all batches,
pairing order, machine plans, tool flags and image digests. The measurements
belong to this host and the recorded source hashes. The default build remains
unchanged.
