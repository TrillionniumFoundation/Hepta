# Compiler and algorithm effects on canonical function records

Two process-level experiments use the unchanged [reference and comparators](../hia_record_compare/measure_records.py) at source snapshot `d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9`. They rebuild the original HIA reader and planner, reconstruct 71 batches from 62 genuine source files, and compare every byte against independently sorted JSON with length prefixes. A pass contains 2,112 functions, 20,418,048 input bytes and 20,427,125 output bytes.

[measure.py](measure.py) asks how much a different backend changes the original [batch program](../hia_workspace_frontend/batch.hepta). [bulk.py](bulk.py) repeats the comparison and also compiles the [bulk algorithm](../hia_record_bulk/bulk.hepta) with both backends. The original and full variants compile identical HIA source within each pair. Full is the [isolated experimental backend](../hia_partition_qualify/README.md). Tests used the M3 seed to self-compile full, then required identical second and third generations. This study measures commands produced by the compiler. Compilation time is outside the timed region.

## Results

All figures are median milliseconds per complete 71-process pass, including launch, pipes, computation and exit. CPU covers child user and system time. Blocks 0 and 3 used the original CPU set. Blocks 1 and 2 used logical CPUs 3 and 6, which are on different physical cores. Each block used its own fresh rebuild. Samples are local to this host and workload.

| Four-program run | Wall 0 | Wall 1 | Wall 2 | Wall 3 | Pooled wall | Pooled CPU |
|---|---:|---:|---:|---:|---:|---:|
| Original HIA | 923.823 | 883.256 | 923.772 | 924.090 | 920.178 | 903.600 |
| Full compiler | 431.592 | 409.074 | 438.479 | 428.223 | 430.170 | 415.397 |
| Rust | 72.005 | 67.170 | 74.377 | 69.538 | 70.244 | 59.232 |
| C++ | 70.469 | 62.811 | 72.579 | 65.951 | 67.142 | 55.766 |

| Six-program run | ELF bytes | Wall 0 | Wall 1 | Wall 2 | Wall 3 | Pooled wall | Pooled CPU |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original HIA | 65,707 | 908.668 | 894.142 | 890.070 | 928.579 | 909.106 | 894.538 |
| Full compiler | 42,789 | 424.577 | 414.029 | 412.825 | 429.853 | 422.732 | 409.943 |
| Bulk algorithm | 183,812 | 163.524 | 156.813 | 158.079 | 164.407 | 162.099 | 149.770 |
| Full compiler + bulk | 122,070 | 109.278 | 99.637 | 98.717 | 107.535 | 105.077 | 92.666 |
| Rust | 1,166,528 | 71.581 | 65.011 | 63.476 | 68.852 | 67.460 | 56.532 |
| C++ | 821,736 | 69.800 | 62.413 | 62.266 | 67.083 | 65.887 | 53.805 |

For the original batch program, full cut elapsed time by 53.38% in the first experiment and 53.53% in the second. Changing just the algorithm cut time by 82.27%. On the bulk algorithm, full saved another 35.15%. Combining both changes saved 88.52% versus original HIA. All percentages use the median of paired same-pass wall ratios. They can differ from ratios of pooled medians.

Full + bulk won all 48 passes and all 71 batch medians against each other HIA variant. It still took 55.22% longer than Rust and 60.09% longer than C++. It won zero complete passes against either. The median paired child CPU ratios were 1.63216 and 1.72644. This remaining gap is also present in the computation and system work within child processes.

## Controls and measurement

Each program was rebuilt four times per experiment. All shared executables, inventories, environments and flags matched across both studies. Rust 1.99.1 and g++ 15.2.0 used native CPU tuning, level 3 optimization, LTO and static non-PIE builds. The Rust binary digest differs from the separately published three-program study built in another source path. Both new trials use the same Rust source, flags and executable digest as each other.

For each build and program, all 31 valid and 44 invalid controls passed. Each rejected input required exit 2, empty output and empty stderr. After those 75 cases, every program ran once on each of the 71 real batches before timing. Warmups are excluded from the totals. Every timed observation compared the entire output, exit status and stderr. There were no major page faults.

Each block used 12 passes with freshly shuffled batch order. A balanced Latin square gave every program every position and every ordered predecessor pair equally often on each batch. The [first receipt](report.json) binds 13,632 timed processes. The [second receipt](bulk/report.json) binds another 20,448. The eight CSVs retain individual observations. [summary.json](summary.json) provides each block, each affinity group and both pooled comparisons.

## Verification

Run offline from this directory with no native execution.

```bash
python3 -I -S -B test_measure.py
python3 -I -S -B analyze.py | cmp - summary.json
```

For fresh measurements, set `ROOT` to the absolute path of the clean d4d84c5 checkout and `SEED` to the trusted executable with SHA-256 `763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`. Set `OUT` to a fresh private path outside the source trees. Use Linux x86-64, a Python environment with the authoring dependencies, Rust, g++ and static libraries. Choose two allowed logical CPUs on separate physical cores, with more than two available in the original set.

```bash
set -eu
umask 077
mkdir -m 700 "$OUT"
COMPARE=$(realpath ../hia_record_compare)
SOURCE=$(realpath ../hia_record_bulk/bulk.hepta)
python3 -I -B measure.py --root "$ROOT" --compiler "$SEED" --compare "$COMPARE" \
  --output "$OUT/first" --cpus 3 6
python3 -I -B bulk.py --root "$ROOT" --compiler "$SEED" --compare "$COMPARE" \
  --output "$OUT/second" --source "$SOURCE" --cpus 3 6
python3 -I -S -B analyze.py --first "$OUT/first" --second "$OUT/second" > "$OUT/summary.json"
```

The reproduction requires the same source snapshots and control transcripts. Independent runs have different elapsed times and receipt digests. The offline regression tests pin this published study.
