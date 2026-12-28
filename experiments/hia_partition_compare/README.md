# Weighted partitioning of 62 HIA compiler sources

On this AMD Ryzen AI MAX+ 395 machine, the fixed HIA planner took **6.34 times the wall time of Rust and 7.18 times that of C++**. Every request produced byte-identical output. HIA's median elapsed time exceeded both comparison programs on each of the 62 files. These measurements include launching a new process for each request, standard I/O and exit.

| Program | Executable bytes | Wall ms per pass | Child CPU ms per pass | Source MiB/s | Process p95 µs |
| --- | ---: | ---: | ---: | ---: | ---: |
| HIA | 64,014 | 145.723 | 138.023 | 53.73 | 6,175 |
| Rust | 1,168,576 | 22.980 | 16.806 | 340.71 | 776 |
| C++ | 821,736 | 20.302 | 14.218 | 385.66 | 646 |

One pass sums 62 invocations of a single program interleaved with the other programs. The table uses the median of 24 passes per program. Dividing the HIA median by each baseline median gives CPU ratios of 8.21 and 9.71. P95 is the nearest-rank percentile over 1,488 timings per implementation. Throughput divides the original source size by the median pass duration.

## Where the difference grows

| Subset or scheduling condition | HIA ms | Rust ms | C++ ms | HIA / Rust | HIA / C++ |
| --- | ---: | ---: | ---: | ---: | ---: |
| Smallest 16 sources, 599,782 bytes | 12.66 | 4.18 | 3.62 | 3.03 | 3.50 |
| Largest 16 sources, 4,500,699 bytes | 75.59 | 8.76 | 7.42 | 8.63 | 10.18 |
| Full corpus, inherited affinity | 145.55 | 22.24 | 20.87 | 6.55 | 6.97 |
| Full corpus, two allowed cores | 149.09 | 24.93 | 19.79 | 5.98 | 7.53 |

The subsets use equal process counts. A constant startup penalty alone cannot account for this increase with input size. The [HIA author](../hia_native_partition/generate.py) scans source bytes with scalar loops and checks all 256 potential callees per function. The [C++ scanner](partition.cpp) uses string views and bulk search over dense edge rows. The [Rust scanner](partition.rs) uses byte search and bit sets to enumerate callees. The process measurements cannot attribute exact costs to these stages or separate language, implementation and compiler effects.

The host was shared. The paired full-pass wall ratios ranged from 5.00 to 7.73 against Rust and 5.38 to 9.29 against C++. The restricted block followed the inherited-affinity block. Differences between blocks include load and ordering effects. All programs ran single-threaded. No timings were discarded.

## Correctness and method

The [inventory](../../docs/evidence/hia-native-f94386a/roles.json) identifies 64 roles in 62 files at [57627c2](https://github.com/TrillionniumFoundation/Hepta/commit/57627c2c9bf1f14af4938989fe1023ef56a3022c). One pass covers 8,209,909 source bytes, 2,112 functions, 2,104 strongly connected components, 148,119 operations, 23,335 calls and 5,504 unique directed edges. Each source used four modules. The 62 single-byte module counts and 200,888 output bytes also travelled over pipes.

The [reader](reference.py) verifies source hashes, original workspace fingerprints and [published partition hashes](../hia_native_partition/records.json). It recomputes components with a two-pass Kosaraju traversal independent of the three Tarjan implementations. It orders components by increasing last finish, places the entry last and computes weighted cuts by ceiling division. Outputs must match the complete header, operation counts, source intervals, component numbers, module assignments and every call matrix byte. The input profile presumes admitted assembly. Full Core admission, workspace serialization, generation and compilation are outside the timer.

For each program 79 singleton-only graphs and 110 cyclic graphs passed complete output checks. Another 43 requests with too few components and 11 invalid frames had to exit 2 with empty stdout and stderr. These 729 checks and two complete warm-up passes per program were excluded from measured results.

The [driver](measure.py) verifies the selected compiler before and after building the [HIA program](../hia_native_partition/partition.hepta). It compiles Rust 1.99.1 and g++ 15.2.0 at optimization level 3 with native CPU targeting and link-time optimization. All commands are static, non-PIE x86-64 ELF executables. Sizes include each selected runtime. The [receipt](receipt.json) records flags, hashes, processor, system, time windows and load.

Each 12-round block shuffles sources with a fixed seed and uses all six invocation orders twice per file. Block one inherits 32 allowed logical CPUs. Block two restricts the driver and its children to CPUs 3 and 6 on distinct physical cores. One child runs at a time. Python measures elapsed nanoseconds around process launch, pipe transfers and wait. Child resource deltas cover user CPU, system CPU, context switches and page faults. Preparing inputs and comparing outputs happen outside the timer. The difference between elapsed time and child CPU includes parent work and scheduling delays.

## Reproduction

Recompute the [summary](summary.json) from the [raw samples](samples.csv). The source column indexes the receipt's input order from zero. The reader checks publication digests and source bindings, replays the schedule and recalculates the statistics.

```sh
python3 -I -B analyze.py
python3 -I -B test_comparison.py
```

Use Linux x86-64, Python 3.12, Rust and g++ with static linking support. Set `ROOT` to the absolute checkout of the measured revision, `CC3` to the verified compiler-3 from the [M3 replay](../hia_m3_agent/README.md) and `FRESH` to a nonexistent directory outside the checkouts. Choose two allowed CPUs on separate physical cores. The seed SHA-256 is `763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`.

```sh
python3 -I -B measure.py --root "$ROOT" --compiler "$CC3" --output "$FRESH" --cpus 3 6
python3 -I -B analyze.py --root "$ROOT" --fresh "$FRESH"
```
