# Conditional branches and word scans in the HIA assembly reader

**The regular variant reduced paired workspace time by 9.66% and isolated reader time by 28.01% against the previous fused reader.** It still took 9.40% longer than Rust and 14.54% longer than C++ for complete jobs. It beat the prior HIA reader in all 24 complete passes and on 61 of 62 file medians. It won zero passes against either native competitor and won 26 file medians against Rust and 11 against C++.

## Results

These are separately aggregated median milliseconds per pass. The [paired results](summary.json) match block and round before computing ratios or savings. CPU sums user and system time of the child processes.

| Route | Planner | Reader | Records | Writer | Total elapsed | Child CPU |
|---|---:|---:|---:|---:|---:|---:|
| Fused | 23.428 | 150.119 | 57.073 | 89.243 | 414.471 | 264.964 |
| Thread | 24.062 | 132.023 | 56.330 | 88.243 | 392.138 | 244.725 |
| Opcode window | 23.193 | 116.932 | 55.767 | 85.781 | 376.110 | 231.692 |
| Regular | 24.357 | 108.966 | 57.168 | 91.576 | 376.453 | 225.580 |
| Rust | 26.443 | 60.475 | 62.094 | 99.472 | 344.899 | 198.552 |
| C++ | 21.887 | 57.402 | 58.845 | 91.690 | 323.942 | 178.560 |

The regular reader saved 41.274 ms against fused per paired pass but still needed an additional 49.510 ms against Rust and 51.212 ms against C++. Its complete route saved 2.466 ms versus opcode window in the paired comparison and won 15 of 24 passes. Opcode window had a slightly lower marginal median across passes. The last difference is small relative to variation on this shared host. One-minute load averages at block boundaries ranged from 20.81 to 23.67. No major faults were observed.

The isolated trial distinguishes branch and lexical effects on the 71 actual reader frames. Every row after the first compares against the preceding row.

| Reader | Elapsed ms | CPU ms | Paired reduction | Pass wins |
|---|---:|---:|---:|---:|
| Fused | 146.462 | 137.475 | — | — |
| Thread | 129.794 | 121.103 | 10.86% | 24/24 |
| Combined | 128.110 | 119.064 | 1.62% | 20/24 |
| Window | 116.299 | 107.466 | 8.61% | 24/24 |
| Opcode window | 114.361 | 104.855 | 2.00% | 20/24 |
| Regular | 105.350 | 97.147 | 7.80% | 24/24 |

## Sources and scope

[thread.py](thread.py) operates on the verified [fused assembly reader](../hia_records_fast/fused.hepta). It substitutes arguments simultaneously when a jump only forwards parameters into an empty conditional block. A conditional edge can bypass a second test when it tests the exact same boolean. Unknown conditions remain in place, and the transformation requires the same operation count. The regular Core verifier checks the rewritten program. The combined variant also uses the established integer constant folder. Neither transformation changes the compiler of user programs.

[lexical.py](lexical.py) regenerates the same reader from the verified authoring source. The window variant locates the first line feed or exceptional byte in a bounded eight-byte word by isolating its first set high bit. Later bits can be affected by subtraction borrows, so only the first is used. Text with any byte outside the ordinary ASCII and line-feed subset or any possible limit violation still reaches the original full text check. A scalar tail handles the end of the buffer. The opcode variant also compares complete tokens including the opening parenthesis.

[regular.py](regular.py) specializes common version-one instructions. It recognizes an exact two-space prefix, checks the active phase and version, bounds short decimal identifiers and requires an exact delimiter. Common scalar types use bounded prefix reads. The fixed unsigned 64-bit constant spelling still validates the complete attribute region before emission. The ordinary instruction parser handles unsupported forms and source-position requests. The [resulting HIA source](regular.hepta) produces a static Linux x86-64 command of 208,905 bytes via the [earlier experimental compiler](../hia_records_tight/README.md). No system compiler or service setting changes.

[run.py](run.py) reuses the previous build, timing and differential drivers. This trial compares the earlier fused reader, branch threading, the opcode and window combination, and the regular variant against the unchanged [complete Rust and C++ implementations](../hia_records_native/README.md). Each route has its own planner, assembly reader, record packer and writer. The native controls use optimization level 3, static linking, native CPU selection and LTO. Their readers still implement the earlier scan algorithm. The Python host producer remains common. This measures the assembly-to-workspace request on one Linux x86-64 host, including process creation, I/O and reassembly. It leaves compiler construction, file reads, network transport and final whole-workspace verification outside the elapsed timer.

## Measurement and checks

[The manifest](fast.json) binds the frozen source d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9, compiler, commands, code and request and response hashes. A pass converts 62 source files with 2,112 functions, including 71 reader and packer calls each and 256 writer segments. Its 20,580,952 output bytes must match the original workspaces. Each child takes the previous stage's actual bytes and the harness requires exact responses, successful exit and empty stderr.

Each route ran 12 balanced rounds in [block zero](flow-0.csv) on the 32 available logical CPUs and 12 in [block one](flow-1.csv) on CPUs 3 and 6 on separate physical cores. Order balances each launch position and every ordered predecessor pair per file. The two blocks retain all 66,240 invocations and 8,928 complete workspace builds. The separate [reader study](ablation.json) used identical input frames for 10,224 isolated invocations in [reader zero](reader-0.csv) and [reader one](reader-1.csv).

The trusted M3 and installed Agent independently emitted identical bytes for each of five new sources and the original stock control. The experimental compiler reproduced the timed HIA reader images. [The 12 executable checks](validation.json) covered 71 real input frames, 6,350 syntax cases and 97 dirty interpreter cases. [Additional controls](controls.json) covered 80 resource boundaries, 1,365 instruction and attribute cases and 375 more dirty interpreter comparisons. Each interpreter case compares the result, entire output and scratch, and checks that source bytes remain unchanged.

[edges.py](edges.py) tested the original, previous fused and both regular builds against another 5,862 cases, including every byte at eight positions in names and arguments, pattern mutations and line boundaries. All four commands agreed on the [response bytes and status codes](edges.json). The fused and regular interpreter programs agreed for another 186 dirty-state comparisons. The tests cover this reader and workload, without claiming a general proof for arbitrary input programs.

## Reproduce

Run these checks from this directory alongside the preceding experiments.

```bash
python3 -I -S -B test_thread.py
python3 -I -S -B analyze.py | cmp - summary.json
```

For a fresh experiment first follow [the preceding native setup](../hia_records_fast/README.md#replay) through construction of BASE with its frozen manifest and the rebuilt native commands. Use the same absolute paths, clean checkout, interpreter with Hepta dependencies, compiler identities, permitted CPU pair and a new private output location outside these inputs.

```bash
set -eu
umask 077
RESULT="$OUT/thread-work"
CHECK="$OUT/thread-check"
ISO="$OUT/thread-isolated"
python3 -I -B run.py measure --native "$N" --baseline "$BASE" --root "$ROOT" \
  --compare "$COMPARE" --flow "$EXP/hia_records_flow" --originals "$FLOW/bin" \
  --previous "$EXP/hia_records_reader" --scan "$SCAN" --driver "$DRIVER" \
  --output "$RESULT" --cpus 3 6
cmp regular.hepta "$RESULT/regular.hepta"
python3 -I -B run.py verify --native "$N" --root "$ROOT" --scan "$SCAN" \
  --flow "$EXP/hia_records_flow" --results "$RESULT" --compiler "$SEED" \
  --driver "$DRIVER" --agent "$AGENT" --output "$CHECK"
python3 -I -B run.py ablate --native "$N" --root "$ROOT" --flow "$EXP/hia_records_flow" \
  --results "$RESULT" --output "$ISO"
python3 -I -B edges.py --root "$ROOT" --scan "$SCAN" --results "$RESULT" \
  --check "$CHECK" --output "$RESULT/edges.json"
cp "$CHECK/validation.json" "$CHECK/controls.json" "$ISO/ablation.json" \
  "$ISO/reader-0.csv" "$ISO/reader-1.csv" "$RESULT/"
python3 -I -S -B analyze.py --records "$RESULT" > "$RESULT/summary.json"
```
