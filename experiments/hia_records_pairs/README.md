# Whole-word parenthesis scan in the HIA assembly reader

[paren.hepta](paren.hepta) shortened the isolated reader by **7.82%** and the four-command workspace path by **2.48%** on median paired pass time against the preceding [regular reader](../hia_records_thread/regular.hepta). It won 24 of 24 isolated passes and 23 of 24 full passes. The four-command path still took 10.67% longer than Rust and 17.28% longer than C++ on the same paired metric.

## Measurement

The [manifest](fast.json) binds 62 source files at `d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9`, 2,112 functions, 71 reader slices, 71 record batches and 256 writer segments. Each pass consumed the actual outputs from the preceding stage, compared complete responses and checked 20,580,952 final bytes. The Rust and C++ controls use [independent static commands](../hia_records_native/README.md) at optimization level 3, native CPU selection and LTO. Those readers implement the earlier scan algorithm. All routes use the same Python host orchestration. Times include process creation, pipes and reassembly, excluding command compilation, source file reads, network transport and final verification.

All six routes ran 12 balanced rounds on the available 32 logical CPUs and 12 on CPUs 3 and 6 of a shared AMD Ryzen AI MAX+ 395. Every route occupied each launch position twice per file per block. Every ordered predecessor pair occurred twice. The [first](flow-0.csv) and [second](flow-1.csv) blocks include all 66,240 child invocations and 8,928 workspace conversions. The [reader](reader-0.csv) [repeats](reader-1.csv) contain another 10,224 invocations on identical assembly slices. The [summary](summary.json) distinguishes marginal medians from paired ratios. Each entry below is a median in milliseconds per 62-file pass.

| Route | All CPUs | Two CPUs | Pooled wall | Child CPU | Reader in route | Isolated reader |
|---|---:|---:|---:|---:|---:|---:|
| Regular | 374.255 | 399.586 | 382.509 | 234.038 | 114.260 | 112.716 |
| Parentheses | 365.749 | 385.313 | 368.770 | 226.123 | 105.397 | 104.289 |
| Indexed names | — | — | — | — | — | 105.546 |
| Parentheses and names | 364.160 | 386.407 | 372.442 | 224.048 | 105.635 | 104.793 |
| Short copies | — | — | — | — | — | 110.568 |
| All three | 369.034 | 387.650 | 371.090 | 226.501 | 107.534 | 106.977 |
| Rust | 335.391 | 341.019 | 338.489 | 198.652 | 57.600 | — |
| C++ | 315.807 | 330.315 | 321.774 | 180.638 | 57.482 | — |

The [two-change variant](paired.hepta) reduced paired end-to-end wall time by 2.70% against regular and by 0.38% against the parentheses change alone. Its isolated reader took 1.04% longer than the parentheses variant. The [three-change version](both.hepta) also failed to improve on that isolated time. The smaller change has the clearest isolated benefit. Small timing differences on this shared machine warrant independent replication.

## Correctness

[generate.py](generate.py) rebuilds the verified reference from the earlier author. The parentheses change clears the low bit of each byte so that `(` and `)` both map to 40. It compares eight bytes at a time, isolates the first possible match and inspects that exact input byte to select close or refusal. A bounded scalar tail preserves partial words. The existing syntax and capacity checks still apply.

The second change specializes decimal suffixes after `v` and `b`. It requires a complete delimiter or an exact end position. Other inputs take the original name recognizer. The last variant emits a full word for a short identifier only on a committed path where a following literal overwrites the redundant bytes. The terminal attribute copy keeps its exact length. [Boundary controls](edges.json) compare all six HIA images and the reference on 10,167 cases, including all 256 octets in each of eight positions in block and jump lists. Another 627 interpreter comparisons check return status, output, scratch and input preservation with short buffers and position tracking.

The [rebuild checks](validation.json) require byte agreement from the original M3 and installed Agent for all five changes and the stock reader. The experimental driver must reproduce the timed binaries. The 12 images matched all 71 real slices and 6,350 syntax controls. The [additional checks](controls.json) cover 80 resource limits and 1,365 instruction cases. The preceding 97 partial-write comparisons and 375 instruction cases with nonzero scratch also passed. No production service or compiler was changed.

## Reproduction

Keep earlier experiments alongside this directory for offline replay.

```bash
python3 -I -S -B test_pairs.py
python3 -I -S -B analyze.py | cmp - summary.json
```

Start a fresh run using [the preceding setup](../hia_records_thread/README.md#reproduce) through native BASE preparation. Use absolute paths to a private output directory outside the checkouts, the same pinned tools and a permitted pair of separate cores.

```bash
set -eu
umask 077
RESULT="$OUT/pair-study"
CHECK="$OUT/pair-check"
ISO="$OUT/pair-isolated"
python3 -I -B run.py measure --native "$N" --baseline "$BASE" --root "$ROOT" \
  --compare "$COMPARE" --flow "$EXP/hia_records_flow" --originals "$FLOW/bin" \
  --previous "$EXP/hia_records_reader" --scan "$SCAN" --driver "$DRIVER" \
  --output "$RESULT" --cpus 3 6
for name in paren paired both; do
  cmp "$name.hepta" "$RESULT/$name.hepta"
done
python3 -I -B run.py ablate --native "$N" --root "$ROOT" --flow "$EXP/hia_records_flow" \
  --results "$RESULT" --output "$ISO"
python3 -I -B run.py verify --native "$N" --root "$ROOT" --scan "$SCAN" \
  --flow "$EXP/hia_records_flow" --results "$RESULT" --compiler "$SEED" \
  --driver "$DRIVER" --agent "$AGENT" --output "$CHECK"
python3 -I -B edges.py --root "$ROOT" --scan "$SCAN" --results "$RESULT" --output "$RESULT/edges.json"
cp "$CHECK/validation.json" "$CHECK/controls.json" "$ISO/ablation.json" \
  "$ISO/reader-0.csv" "$ISO/reader-1.csv" "$RESULT/"
python3 -I -S -B analyze.py --records "$RESULT" > "$RESULT/summary.json"
```
