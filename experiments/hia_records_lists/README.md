# Compact block parameters and edge arguments in the HIA reader

[Type recognition](types.hepta) reduced the median paired reader time by **3.88%** over the [paired reader](../hia_records_pairs/paired.hepta), winning 22 of 24 reader passes. The complete four-command route saved **0.97%** and won 18 of 24 passes. Its paired median time still exceeded Rust by **9.11%** and C++ by **15.18%**. The improvement is confined to this reader study on one shared x86-64 host.

## Measured workload

The [manifest](fast.json) binds 62 source files at `d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9`, 2,112 functions, 71 reader slices, 71 record batches and 256 writer segments. Each pass consumed the actual outputs from the preceding stage, compared complete responses and checked 20,580,952 final bytes. The Rust and C++ controls use [independent static commands](../hia_records_native/README.md) at optimization level 3, native CPU selection and LTO. Those readers implement the earlier scan algorithm. All routes use the same Python host orchestration. Times include process creation, pipes and reassembly, excluding command compilation, source file reads, network transport and final verification.

All six routes ran 12 balanced rounds on the available 32 logical CPUs and 12 on CPUs 3 and 6 of a shared AMD Ryzen AI MAX+ 395. Every route occupied each launch position twice per file per block. Every ordered predecessor pair occurred twice. The [first](flow-0.csv) and [second](flow-1.csv) blocks include all 66,240 child invocations and 8,928 workspace conversions. The [reader](reader-0.csv) [repeats](reader-1.csv) contain another 10,224 invocations on identical assembly slices. The [summary](summary.json) distinguishes marginal medians from paired ratios. Each entry below is a median in milliseconds per 62-file pass.

| Route | All CPUs | Two CPUs | Pooled wall | Child CPU | Reader in route | Isolated reader |
|---|---:|---:|---:|---:|---:|---:|
| Paired | 390.468 | 421.592 | 393.145 | 235.577 | 116.019 | 117.278 |
| Type recognition | 385.737 | 408.850 | 390.642 | 231.739 | 110.780 | 114.802 |
| Packed typed suffixes | 389.929 | 413.576 | 394.833 | 234.660 | 115.466 | 114.325 |
| Quoted edge arguments | — | — | — | — | — | 113.135 |
| Both encodings | 387.609 | 406.648 | 394.571 | 234.237 | 116.063 | 114.120 |
| Suffixes and six-byte arguments | — | — | — | — | — | 113.062 |
| Rust | 344.874 | 378.959 | 358.065 | 200.476 | 61.233 | — |
| C++ | 324.612 | 361.600 | 342.106 | 182.470 | 60.066 | — |

The [combined encoder](join.hepta) had a 1.30% paired median wall advantage over the baseline, winning just 14 of 24 full passes. It saved only 0.58% in the isolated reader. [Packed typed suffixes](suffix.hepta) saved 1.38% in isolation and 0.22% in the complete route. The measured benefits of packing varied across blocks. The simpler type recognizer has the better evidence for a reader improvement. For this route the reader took 110.780 ms against 61.233 ms in Rust and 60.066 ms in C++. These medians are computed separately and do not add up to paired timing differences.

## Correctness

[The generator](generate.py) recognizes seven frequent type tokens after the colon. It reads a word only with eight source bytes available. The complete token must end at a comma or list boundary. The original name recognizer handles every other case. One variant uses overlapping stores to write the JSON suffix after a short identifier. Another writes short quoted arguments in a single word that preserves any preceding bytes. Both use the original capacity checks.

[Additional controls](edges.json) exercised seven command images on 12,256 inputs. The cases include every possible octet after each of the seven type names, identifier lengths one through nine, extra separators, truncated tokens and the prior reader boundaries. The paired and combined HIA programs also matched for 1,518 interpreter checks of status, output and scratch on 506 shapes with three buffer and position-tracking configurations.

The [rebuild checks](validation.json) require byte agreement from the original M3 and installed Agent for all five changes and the stock reader. The experimental driver must reproduce the timed binaries. The 12 images matched all 71 real slices and 6,350 syntax controls. The [additional checks](controls.json) cover 80 resource limits and 1,365 instruction cases. The preceding 97 partial-write comparisons and 375 instruction cases with nonzero scratch also passed. No production service or compiler was changed.

## Reproduction

Keep earlier experiments alongside this directory for offline replay.

```bash
python3 -I -S -B test_lists.py
python3 -I -S -B analyze.py | cmp - summary.json
```

Start a fresh run using [the preceding setup](../hia_records_thread/README.md#reproduce) through native BASE preparation. Use absolute paths to a private output directory outside the checkouts, the same pinned tools and a permitted pair of separate cores.

```bash
set -eu
umask 077
RESULT="$OUT/list-study"
CHECK="$OUT/list-check"
ISO="$OUT/list-isolated"
python3 -I -B run.py measure --native "$N" --baseline "$BASE" --root "$ROOT" \
  --compare "$COMPARE" --flow "$EXP/hia_records_flow" --originals "$FLOW/bin" \
  --previous "$EXP/hia_records_reader" --scan "$SCAN" --driver "$DRIVER" \
  --output "$RESULT" --cpus 3 6
for name in types suffix join; do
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
