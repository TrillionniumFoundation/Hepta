# HIA direct x86-64 performance on another host

This [run](results.json) tests the HIA backend in [632c7a9](https://github.com/TrillionniumFoundation/Hepta/commit/632c7a928a762b2de842fed56f4d658ad07ff675)
on the [original inputs](../hia_leaf_matched/README.md). It adds a comparison
with ordinary direct emission in the same randomized rounds. No default
compiler, admission setting or earlier qualification changed.

## Measurements

The columns show median elapsed milliseconds per complete input. The first
kernel builds a 256-bin histogram over 135,051,864 bytes from 4,644 files.
The other two columns measure one JSON structural indexer on 24,884,893 bytes
from 979 files and a separate 53,015,541-byte CI report. The indexer identifies
quoted spans and delimiters. It omits JSON grammar validation.

| Implementation | Histogram | JSON files | CI record |
|---|---:|---:|---:|
| HIA ordinary direct | 3749.847 | 1567.636 | 3282.104 |
| HIA compact | 531.148 | 308.651 | 444.647 |
| HIA flow | 183.587 | 204.666 | 416.937 |
| HIA tables | 160.405 | 140.694 | 239.505 |
| C++ ordinary | 258.939 | 95.243 | 156.991 |
| Rust ordinary | 190.862 | 152.696 | 188.320 |
| C++ matched | 136.234 | 117.867 | 190.848 |
| Rust matched | 148.395 | 96.719 | 163.384 |

Tables beat ordinary direct HIA in all 72 comparisons. On the two JSON inputs
the same algorithm in C++ and Rust generally completed sooner. The table below
uses medians of the 24 within-round elapsed time ratios. A value above 1 means
HIA took longer. Each win count gives the rounds where HIA took less time.

| HIA tables divided by | Histogram | JSON files | CI record |
|---|---:|---:|---:|
| C++ matched | 1.0188 (12 wins) | 1.2089 (9) | 1.0617 (9) |
| Rust matched | 0.9266 (14 wins) | 1.5406 (8) | 1.2331 (8) |

Variation is large. On the histogram, HIA tables had a 336.568 ms P95 and the
Rust matched arm had a 426.973 ms P95. Their median paired ratio and the ratio
of marginal medians disagree on which was faster. The histogram supplies no
compelling reason to favor either implementation. Measure the intended host
and workload before choosing a profile.

The direct HIA path generates its own machine instructions and ELF object.
The system linker packages the shared library. The four HIA builds share one
verified Core digest. The optional profiles replace only eligible leaf code.
In the histogram and indexer the ordinary private function bodies contain
188 and 451 static instructions, including 119 and 323 frame references.
The tables profile emits 88 and 148 instructions with 18 frame references
each. These are disassembly counts, which do not measure retired instructions.
The matched C++ and Rust controls also unroll histogram updates eight ways
and use a 256 × 4 transition table for JSON. All four control builds use
optimization level 3 and target the local CPU.

## Scope and checks

The host reported AMD EPYC 9V74 on Linux x86-64. The run used CPU 5, GCC/G++
14.2.0, Rust 1.90.0, GNU binutils 2.44 and Python 3.12.16. It was a shared
environment with concurrent workloads, variable CPU service and no frequency
control. Both cycle-level attribution and cross-host rankings remain open.
The [previous Intel comparison](../hia_leaf_matched/README.md) used different
toolchains and binaries. Do not attribute changes between reports to the CPU
alone.

A fresh process ran each implementation once per input per round. The 24
warmups are retained separately from all 576 measured calls to the observer.
Each arm occupied each position three times and every ordered pair of different
arms occurred consecutively three times within rounds. Input order rotated.
[The observer](../hia_state_workloads/observe.c) timed all chunks including
state transfer and output writes. The timer excludes startup, loading, page
prefaults, compilation, verification and reference comparisons. All output bytes,
chunk return words and the trailing canary were checked outside the timer.

Each build passed 1,068 ABI checks. The two historical sets of negative checks
contribute 48 invocations covering 32 distinct arm and mismatch combinations.
Every deliberate change to a payload or return byte was diagnosed at its exact
offset. A second build reproduced the observer and eight libraries byte for byte.
The results retain all samples and build identities. The checker recomputes
medians, the 23rd sorted observation as P95, paired ratios and win counts.
It checks sample coverage and ten deliberately altered records. These results
give no universal performance or machine refinement guarantee.

## Reproduction

Run the offline check at the recorded backend revision with this experiment
present. For a fresh Linux x86-64 measurement use GNU binutils, cc, g++, rustc,
Python 3.11 or later, a separate checkout of the original corpus and a single
available logical CPU. The corpus is read as data. The driver verifies its
committed tree and every tracked file against that revision.

```sh
python3 -IB experiments/hia_leaf_portable/audit.py

out=$(mktemp -d)
git clone --no-tags --depth 1 --revision=0833b58fbced0cbeac2c45b3349ad9474f9aa81d \
    https://github.com/TrillionniumFoundation/Hepta.git "$out/corpus"
taskset -c 5 python3 -IB experiments/hia_leaf_portable/run.py \
    --corpus "$out/corpus" --out "$out/new"
python3 -IB experiments/hia_leaf_portable/audit.py "$out/new/results.json"
```

A new run records its own host, versions, binary hashes and timings. It cannot
replace the historical result or establish the profitability of adopting a
profile for another workload. The `--revision` example requires recent Git.
