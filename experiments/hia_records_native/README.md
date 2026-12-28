# Complete four-command workspace comparison

**The assembly reader accounts for nearly all of the remaining gap.** Each optimized HIA pass took 1.730 times the elapsed time of Rust and 1.792 times that of C++ in the paired comparison. Both native routes won 24 of 24 passes. The two mixed routes, retained here as controls, were within half a percent of HIA. Sharing the HIA reader and writer hid most of the difference.

## Measured results

| Route | Planner ms | Reader ms | Records ms | Writer ms | Total elapsed ms | Child CPU ms |
|---|---:|---:|---:|---:|---:|---:|
| Original HIA | 138.141 | 1558.712 | 902.327 | 118.074 | 2812.515 | 2645.957 |
| Optimized HIA | 23.709 | 296.354 | 56.338 | 81.933 | 557.004 | 418.035 |
| Rust with HIA reader and writer | 20.885 | 297.876 | 59.508 | 82.850 | 556.196 | 422.566 |
| C++ with HIA reader and writer | 18.488 | 296.850 | 58.028 | 82.500 | 553.754 | 419.190 |
| Complete Rust | 21.636 | 55.221 | 59.140 | 91.736 | 320.218 | 193.751 |
| Complete C++ | 19.703 | 56.968 | 56.188 | 84.118 | 310.478 | 182.055 |

The table gives separate medians over 24 passes. Each stage and the complete elapsed time are aggregated independently. [Paired comparisons](summary.json) match the block and round before taking medians.

* Optimizing HIA reduced paired total time by 80.61% against its original route.
* Compared with complete Rust, HIA spent an additional 239.197 ms reading assembly per paired pass. Its record packer and writer saved 2.455 and 10.898 ms respectively. The overall gap was 226.793 ms.
* Compared with complete C++, HIA spent an additional 238.534 ms in the reader and 3.987 ms in the planner. Its writer saved 1.882 ms. The overall gap was 241.594 ms.
* Replacing the shared HIA reader and writer lowered paired total time by 42.28% in Rust and 44.25% in C++. Complete C++ also finished 4.14% ahead of complete Rust.

The relative gaps persisted in both blocks. For all available CPUs the paired HIA ratios were 1.672 versus Rust and 1.736 versus C++. On two cores the ratios were 1.778 and 1.862 respectively. The shared AMD Ryzen AI MAX+ 395 host had one-minute load averages between 26.9 and 47.1 at block boundaries. No major page faults were observed. Host load changed across the blocks, so the figures do not isolate the effect of CPU affinity.

## Command ownership

Each complete route uses four distinct static Linux x86-64 programs. All twelve executable digests are distinct across optimized HIA, Rust and C++. [measure.py](measure.py) verifies their identities before and after each timing block. The HIA route uses the [fused planner](../hia_partition_next/fused.hepta), [scan reader](../hia_records_scan/full.hepta), [record packer](../hia_records_tight/README.md) and [writer](../hia_workspace_writer/writer.hepta). The original HIA route is retained as a separate baseline.

The two native routes use the [partition implementations](../hia_partition_compare/README.md), the [record commands](../hia_record_compare/README.md), and the new reader and writer executables below. Rust and C++ run their own commands at every stage. Two mixed routes retain the shared HIA reader and writer to measure how much this choice affected the previous comparison.

| Stage | Rust | C++ |
|---|---|---|
| Planning | [partition.rs](../hia_partition_compare/partition.rs) | [partition.cpp](../hia_partition_compare/partition.cpp) |
| Assembly reader | [reader.rs](reader.rs) | [reader.cpp](reader.cpp) |
| Record packer | [records.rs](../hia_record_compare/records.rs) | [records.cpp](../hia_record_compare/records.cpp) |
| Workspace writer | [writer.rs](writer.rs) | [writer.cpp](writer.cpp) |

Both readers use the **same parsing algorithm** as the HIA scan command. [readers.py](readers.py) rebuilds the scalar syntax tree, verifies that its HIA rendering exactly matches the published source and emits native Rust and C++ source for all 74 functions. The [Rust support](support.rs) and [C++ support](support.cpp) implement checked buffer access, little-endian words, wrapping arithmetic and ordinary standard I/O. Each generated source compiles directly with its own toolchain. The native writers are separate implementations of the binary framing, module visibility, import and export rules, and workspace serialization.

The original [Python producer](../hia_workspace_frontend/producer.py) selects slices, moves bytes and joins replies in all six routes. This comparison covers complete assembly-to-workspace requests. It leaves the host producer in place. It does not measure compiler startup, complete toolchain bootstrap or service network latency.

## Workload and verification

The workload uses Hepta `d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9` and the [original run](../hia_records_flow/README.md) as the source, graph and reply inventory. The optimized C++20 and Rust 2021 commands use optimization level 3, native CPU tuning, LTO and static linking. The [build metadata](../hia_records_flow/build.json) binds exact flags and compiler versions.

Every complete pass processes 62 assembly sources, 2,112 functions, 71 reader and packer batches each, and 256 writer segments. The final 20,580,952 bytes per pass are checked against the original workspace references. The process observer compares each request and reply byte for byte, checks return code and stderr, and requires the exact original graph, segments, function inventory and final workspace. Output from each command feeds the next one. No measured output is substituted by a reference.

All 66,240 timed invocations and 8,928 complete workspace builds are retained in [block zero](flow-0.csv) and [block one](flow-1.csv). Each source runs in a balanced order for twelve rounds per block. Block zero uses 32 logical CPUs. Block one uses logical CPUs 3 and 6 on distinct physical cores. Timers include process startup and pipe I/O. The outer timer includes framing, transport comparisons and workspace reassembly. It excludes source loading, compilation and the final reference comparison. Child CPU time sums user and system time.

Both complete native routes checked every original reader and writer frame before measurement. [verify.py](verify.py) compares HIA, Rust and C++ on another 6,350 reader cases, 80 resource-boundary cases and 1,475 writer frames. The [transcript](controls.json) checks exact status codes and bytes. The reader controls reproduce the previously recorded [syntax](../hia_records_scan/validation.json) and [limit](../hia_records_scan/limits.json) digests. Each writer separately passed the canonical 16 workspace cases, 646 segments, one extra positive frame and 27 refusals. The earlier planner and record controls are unchanged.

## Reproduce

Run the offline checks with the original workspace benchmark beside this directory.

```bash
python3 -I -S -B test_native.py
python3 -I -S -B analyze.py | cmp - summary.json
```

For a fresh Linux x86-64 trial first follow the [workspace build instructions](../hia_records_flow/README.md#controls-and-replay) and retain the original absolute paths. Use the same clean checkout, original tools, toolchain versions and compiler options. The published generated source files are included so that the C++ and Rust readers can also be inspected and compiled independently. The build regenerates them in a private output directory.

```bash
set -eu
umask 077
EXP="$(cd .. && pwd)"
WORK="$OUT/native"
python3 -I -B measure.py --root "$ROOT" --compare "$COMPARE" --flow "$EXP/hia_records_flow" \
  --originals "$FLOW/bin" --previous "$EXP/hia_records_reader" --scan "$EXP/hia_records_scan" \
  --driver "$T/runs/build-0/lanes-2" --output "$WORK" --cpus 3 6
cmp reader.rs "$WORK/reader.rs"
cmp reader.cpp "$WORK/reader.cpp"
python3 -I -B verify.py --scan "$EXP/hia_records_scan" --tools "$WORK/bin" \
  --output "$WORK/controls.json"
python3 -I -S -B analyze.py --records "$WORK" > "$WORK/summary.json"
```

The [measurement](native.json) and [analyzer](analyze.py) bind command digests, checked inputs, every stage request and response digest, full order and controls. Fresh timing values naturally vary.
