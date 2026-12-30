# Four-way updates for the HIA histogram

This [experimental x86-64 lowering](lanes.py) processes the histogram left
unchanged by the [two-byte scanner](../hia_leaf_pairs/README.md). It admits
one fixed verified [HIA program](../hia_state_workloads/tasks.hepta), checked by
Core digest and export limits. It runs independently of the scanner experiment.
All default profiles remain unchanged.

## Observed effect

The [raw report](results.json) retains six warmups and 144 measured processes.
Each process counts 135,051,864 bytes from 4,644 files in 129 chunks. Each
row summarizes 24 rounds on CPU 5 of a shared AMD EPYC 9V74 Linux x86-64 host.
The [controls](controls.py) used G++ 14.2 and Rust 1.90 at optimization level 3
targeting the native CPU.

| Implementation | Median ms | P95 ms | Four-way HIA time divided by this arm | Rounds with faster four-way HIA |
|---|---:|---:|---:|---:|
| HIA tables | 113.600 | 210.669 | 0.6962 | 21 |
| HIA four-way | 69.537 | 147.146 | 1.0000 | — |
| C++ matched | 117.131 | 306.751 | 0.6446 | 21 |
| C++ four-way | 69.933 | 231.129 | 0.9195 | 14 |
| Rust matched | 111.739 | 165.646 | 0.6283 | 23 |
| Rust four-way | 65.597 | 121.680 | 0.9660 | 13 |

Ratios are medians of within-round ratios. Four-way Rust had the lowest
overall median and P95. The paired ratio slightly favors four-way HIA.
CPU service varied with concurrent workloads, so the relative order of the
four-way arms remains inconclusive. The larger gain within HIA supports
testing this approach on the intended deployment host.

## Constraints and cost

Repeated adjacent bytes can form a dependency chain on one counter. For
chunks of at least 4,096 bytes the prefix routes successive updates to
four independent counter arrays. The first updates the caller's bins and
the other three occupy private stack storage. An eight-byte iteration runs
only when all eight input bytes remain. The prefix merges nonzero deltas
into the original bins, preserving nonzero starting values and unsigned
64-bit wraparound. It skips bins with no private contribution. The original
loop handles short inputs and tails.

The borrowed ABI limits chunks to 1 MiB, requires 2,048 output bytes and
checks disjoint ranges. The frozen loop has no intermediate observation,
other effects or reachable failure on this path. Each index is one byte.
Its scaled offset is at most 2,040 and each access is eight bytes. The
caller must supply valid live buffers. The private frame grows from 48 to
6,192 bytes. The normal prologue probes it in steps of at most 4 KiB.
The shared library grew from 19,296 to 19,304 bytes. This hosted Python
emitter generates machine instructions and ELF directly, then uses the
system linker. It has no formal machine refinement proof or production
qualification.

## Checks and reproduction

The driver reuses the original [corpus reference](../hia_leaf_portable/results.json)
and the [six-way schedule](../hia_leaf_pairs/measure_pairs.py). Each arm occupies
each position four times and each ordered pair of distinct arms is adjacent
four times within rounds. The observer times all chunks, writes and return
words. Startup, compilation, prefaults and reference checks are outside the
timer. It checks all bins, return words and a trailing canary. All arms passed
1,068 ABI checks each and detected an incorrect reference for 4,096 copies
of one byte. A second build reproduced every artifact byte for byte.

Use Linux x86-64 with Python 3.11 or newer, recent Git, GNU binutils, cc, g++
and rustc. The differential tests exercise all six arms with unaligned inputs,
nonzero bins, wraparound, threshold crossings, all tail lengths and bad
arguments. The audit works from the retained result and matching source
files. For fresh timings choose an available CPU. The original run used the
optional `--cache` flag for an input and oracle regenerated from this checkout
and checked against the pinned digests. Omitting it rebuilds the data.

```sh
python3 -IB experiments/hia_leaf_lanes/test_lanes.py -v
python3 -IB experiments/hia_leaf_lanes/audit_lanes.py

out=$(mktemp -d)
git clone --no-tags --depth 1 --revision=0833b58fbced0cbeac2c45b3349ad9474f9aa81d \
    https://github.com/TrillionniumFoundation/Hepta.git "$out/corpus"
taskset -c 5 python3 -IB experiments/hia_leaf_lanes/measure_lanes.py \
    --corpus "$out/corpus" --out "$out/fresh"
python3 -IB experiments/hia_leaf_lanes/audit_lanes.py "$out/fresh/results.json"
```
