# Inline indexed-name scans and two-word line probes

The [type recognizer](../hia_records_lists/types.hepta) remains the reference reader. [Inlining both groups](inline.hepta) saved 0.42% of paired complete-route time, with 17 wins in 24 passes, but added 0.65% in isolation. [Inlining indexed names](index.hepta) alone saved 0.94% in isolation and cost 0.95% in the complete route. [Adding two-word line probes](combo.hepta) to both inline changes increased paired isolated and complete times by **6.40%** and **2.78%** respectively. The trial supports keeping the simpler version.

The two complete-route medians for the reference changed from 371.582 to 476.964 ms across the two CPU settings on this shared host. The small differences between inlining variants warrant caution. Against Rust and C++, the complete route with both scans inlined still took 7.38% and 13.66% more paired wall time.

## Measured workload

The [manifest](fast.json) binds 62 source files at `d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9`, 2,112 functions, 71 reader slices, 71 record batches and 256 writer segments. Each pass consumed the actual outputs from the preceding stage, compared complete responses and checked 20,580,952 final bytes. The Rust and C++ controls use [independent static commands](../hia_records_native/README.md) at optimization level 3, native CPU selection and LTO. Those readers implement the earlier scan algorithm. All routes use the same Python host orchestration. Times include process creation, pipes and reassembly, excluding command compilation, source file reads, network transport and final verification.

All six routes ran 12 balanced rounds on the available 32 logical CPUs and 12 on CPUs 3 and 6 of a shared AMD Ryzen AI MAX+ 395. Every route occupied each launch position twice per file per block. Every ordered predecessor pair occurred twice. The [first](flow-0.csv) and [second](flow-1.csv) blocks include all 66,240 child invocations and 8,928 workspace conversions. The [reader](reader-0.csv) [repeats](reader-1.csv) contain another 10,224 invocations on identical assembly slices. The [summary](summary.json) distinguishes marginal medians from paired ratios. Each entry below is a median in milliseconds per 62-file pass.

| Route | All CPUs | Two CPUs | Pooled wall | Child CPU | Reader in route | Isolated reader |
|---|---:|---:|---:|---:|---:|---:|
| Type recognizer | 371.582 | 476.964 | 411.567 | 245.581 | 116.906 | 112.526 |
| Inline indexed names | 378.167 | 481.542 | 410.407 | 241.564 | 116.326 | 112.301 |
| Inline instruction digits | — | — | — | — | — | 112.503 |
| Both inline changes | 370.388 | 467.402 | 406.329 | 245.389 | 119.581 | 113.262 |
| Two-word probes | — | — | — | — | — | 112.978 |
| Both and two-word probes | 378.043 | 474.629 | 417.168 | 254.286 | 127.330 | 119.059 |
| Rust | 342.154 | 448.272 | 377.151 | 214.165 | 65.667 | — |
| C++ | 328.294 | 409.802 | 358.040 | 193.713 | 62.918 | — |

## Validation

The [generator](generate.py) expands the existing digit probes at four regular instruction sites and the indexed-name probes in compact lists, targets, blocks and operations. The latter retain their exact delimiter requirements. The two-word version advances by sixteen bytes only after two complete words pass the relevant control-byte or newline check. All other inputs retain the eight-byte and scalar logic.

[Additional controls](edges.json) exercised seven command images on 16,658 inputs. They include the preceding list controls, all possible octets at all sixteen probe positions and 306 transition cases covering line endings and branch identifiers. Comparing the type recognizer with the combined version in the interpreter covered 2,436 return, output and scratch comparisons across 812 separate shapes.

The [rebuild checks](validation.json) require byte agreement from the original M3 and installed Agent for all five changes and the stock reader. The experimental driver must reproduce the timed binaries. The 12 images matched all 71 real slices and 6,350 syntax controls. The [additional checks](controls.json) cover 80 resource limits and 1,365 instruction cases. The preceding 97 partial-write comparisons and 375 instruction cases with nonzero scratch also passed. No production service or compiler was changed.

## Reproduction

Keep earlier experiments alongside this directory for offline replay.

```bash
python3 -I -S -B test_index.py
python3 -I -S -B analyze.py | cmp - summary.json
```

Start a fresh run using [the preceding setup](../hia_records_thread/README.md#reproduce) through native BASE preparation. Use absolute paths to a private output directory outside the checkouts, the same pinned tools and a permitted pair of separate cores.

```bash
set -eu
umask 077
RESULT="$OUT/index-study"
CHECK="$OUT/index-check"
ISO="$OUT/index-isolated"
python3 -I -B run.py measure --native "$N" --baseline "$BASE" --root "$ROOT" \
  --compare "$COMPARE" --flow "$EXP/hia_records_flow" --originals "$FLOW/bin" \
  --previous "$EXP/hia_records_reader" --scan "$SCAN" --driver "$DRIVER" \
  --output "$RESULT" --cpus 3 6
for name in index inline combo; do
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
