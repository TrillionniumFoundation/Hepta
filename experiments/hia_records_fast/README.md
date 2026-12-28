# HIA assembly reader on 62 workspace builds

The [fused reader](fused.hepta) reduced paired elapsed time by **27.08%** for the complete HIA pipeline and **49.17%** on the separate reader-only replay. All 24 passes improved against the prior scan reader. The HIA pipeline still took **21.86% longer than Rust and 29.17% longer than C++** on the paired comparison. The remaining reader difference was 99.339 ms versus Rust and 101.629 ms versus C++ per pass.

## Complete commands

These are median milliseconds per pass. Columns have independent medians. The elapsed total includes the unchanged Python producer that frames requests, coordinates processes and assembles the final workspace. CPU sums child user and system time. The [summary](summary.json) pairs complete passes in the same block and round before aggregating ratios.

| Route | Planner | Reader | Records | Writer | Total elapsed | Child CPU |
|---|---:|---:|---:|---:|---:|---:|
| HIA scan baseline | 26.420 | 315.433 | 65.410 | 97.758 | 611.253 | 434.159 |
| HIA compact lists | 25.646 | 278.765 | 63.362 | 99.654 | 567.099 | 396.528 |
| HIA compact attributes | 25.789 | 247.498 | 61.570 | 99.119 | 539.923 | 362.192 |
| HIA fused | 25.364 | 160.284 | 61.202 | 95.374 | 440.839 | 276.051 |
| Rust | 26.301 | 61.225 | 66.711 | 111.134 | 369.289 | 200.277 |
| C++ | 21.643 | 59.196 | 61.957 | 96.707 | 341.028 | 177.493 |

[Measurement](measure_fast.py) reuses the exact command images and comparison harness of the [independent language comparison](../hia_records_native/README.md). Only the HIA reader varies. Both native routes keep their own optimized static planner, reader, record packer and writer. The native readers implement the previous scan algorithm. This trial tests an HIA-specific specialization against those fixed competing implementations. It does not determine how the same specialization would perform if ported to Rust or C++.

The fused route improved the median elapsed time on all 62 sources against the previous HIA reader, on 14 against Rust and on four against C++. It won zero complete passes against either native rival. The paired fused-to-scan ratios were 0.725 and 0.732 by block. The corresponding ratios against Rust were 1.228 and 1.210, and against C++ were 1.287 and 1.299. The shared AMD Ryzen AI MAX+ 395 host had one-minute load averages between 12.78 and 14.50 at block boundaries. No major page faults were observed. Compare the routes in this run together because machine load differs between studies.

## Reader attribution

The [separate trial](ablate.py) ran the six reader commands against the same 71 real input frames and byte-exact outputs. Each row uses the indicated reference in the paired columns. All 24 paired passes improved in every listed comparison.

| Variant | Wall ms | CPU ms | Reference | Paired reduction |
|---|---:|---:|---|---:|
| full | 309.957 | 296.779 | — | — |
| lists | 274.958 | 261.906 | full | 11.36% |
| attrs | 245.278 | 231.931 | full | 21.00% |
| joint | 212.955 | 200.385 | full | 31.44% |
| early | 190.234 | 177.535 | joint | 10.80% |
| fused | 157.236 | 145.490 | early | 16.47% |

* [generate.py](generate.py) rebuilds the [scan reader](../hia_records_scan/full.hepta) and verifies its source before changing the syntax tree. The lists variant emits canonical names and typed lists through bounded transfers and word stores. It requires space for a conservative upper bound and uses the original parser for source positions. A failed probe can only have written a prefix of the bytes the original list routine emits at the same offsets.
* The attributes variant recognizes bounded compact objects with a value atom, a mode string or a function string. It retains the key table, string hash, depth state and cursor of the general JSON preflight. Unusual spelling, escapes, a negative zero and unrecognized shapes use the original parser.
* Joint combines the two changes. Early dispatches version-one instruction lines starting with v or underscore inside an active block. Other phases, terminators and version-two comment handling keep their original routes.
* [fuse.py](fuse.py) adds a direct path for a single typed result beginning with v and zero to three compact input names. The path checks the whole line before changing output, uses the existing name and opcode validators and preserves the instruction counters and canonical widths. A source-position request, insufficient spare capacity or an unsupported shape goes through the ordinary instruction parser. An initial development version with up to 17 block parameters was refused by both compilers. Reducing live temporaries yielded an accepted program on both. The measured 213,275-byte ELF came from the [experimental compiler](../hia_records_tight/README.md), with no change to the installed compiler.

## Data and controls

The [inventory](fast.json) binds Hepta d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9, the reference run, the source and executable hashes, and the exact requests and replies. Every pass processes 62 real sources with 2,112 functions, 71 reader and packer batches each, 256 writer segments and 20,580,952 final bytes. Every command consumes actual producer data and its output feeds the next step. Timing covers startup and pipe I/O. Each round checks every command response and complete workspace byte for byte and checks statuses and stderr.

[Block zero](flow-0.csv) used the original 32 logical CPUs. [Block one](flow-1.csv) used CPUs 3 and 6 on different physical cores. Each contains 12 rounds with balanced launch positions and ordered predecessors per source. Together these files contain 66,240 commands and 8,928 complete workspace timings. [Reader zero](reader-0.csv) and [reader one](reader-1.csv) retain the additional 10,224 isolated invocations with the same order design. [Ablation metadata](ablation.json) binds the inputs and executable images to the complete replay.

[check_fast.py](check_fast.py) compares the original M3 and installed Agent assembly byte for byte, then checks the experimental compiler output against each measured executable. The stock reader and all five new sources each ran through both executable forms. All twelve matched on 71 real frames, 6,350 prior controls, 80 resource limits and 1,365 new cases including malformed delimiters, object spellings and arities around 256. The interpreter compared the full dirty output, scratch buffers, return value and unchanged input for the 97 [prior cases](validation.json) and 375 [new cases](controls.json). The additional truncated programs expose the final instruction's width and scratch words even on refusal. These tests provide differential evidence within this command profile. They do not establish a general proof of equivalence.

## Replay

Run the published offline checks from this directory.

```bash
python3 -I -S -B test_fast.py
python3 -I -S -B analyze_fast.py | cmp - summary.json
```

For a fresh trial use the [native build](../hia_records_native/README.md#reproduce) on the same clean checkout with its toolchain, original absolute path variables and WORK/bin. The frozen native.json is the baseline manifest. The build checks each newly supplied executable against it. Use fresh private output paths outside all inputs.

```bash
set -eu
umask 077
EXP="$(cd .. && pwd)"
N="$EXP/hia_records_native"
SCAN="$EXP/hia_records_scan"
DRIVER="$T/runs/build-0/lanes-2"
BASE="$OUT/fast-baseline"
RESULT="$OUT/fast-work"
CHECK="$OUT/fast-check"
ISO="$OUT/fast-iso"
mkdir -m700 "$BASE"
cp "$N/native.json" "$BASE/"
cp -r "$WORK/bin" "$BASE/"
python3 -I -B measure_fast.py --native "$N" --baseline "$BASE" --root "$ROOT" \
  --compare "$COMPARE" --flow "$EXP/hia_records_flow" --originals "$FLOW/bin" \
  --previous "$EXP/hia_records_reader" --scan "$SCAN" --driver "$DRIVER" \
  --output "$RESULT" --cpus 3 6
cmp fused.hepta "$RESULT/fused.hepta"
python3 -I -B check_fast.py --native "$N" --root "$ROOT" --scan "$SCAN" \
  --flow "$EXP/hia_records_flow" --results "$RESULT" --compiler "$SEED" \
  --driver "$DRIVER" --agent "$AGENT" --output "$CHECK"
python3 -I -B ablate.py --native "$N" --root "$ROOT" --flow "$EXP/hia_records_flow" \
  --results "$RESULT" --output "$ISO"
cp "$CHECK/validation.json" "$CHECK/controls.json" "$ISO/ablation.json" \
  "$ISO/reader-0.csv" "$ISO/reader-1.csv" "$RESULT/"
python3 -I -S -B analyze_fast.py --records "$RESULT" > "$RESULT/summary.json"
```
