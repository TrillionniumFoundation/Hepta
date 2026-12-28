# HIA, Rust and C++ with matched assembly readers

The newer reader reduced HIA workspace conversion time by **34.30%** in the [first trial](summary.json) and **36.05%** in the [repeat](repeat/summary.json). Rust and C++ benefited too. With all three languages using the newer algorithm, HIA still took **16.27% and 11.78% longer than Rust** and **21.57% and 18.20% longer than C++**. These are medians of paired 62-file wall time ratios over 24 passes per trial.

## Comparison

The [earlier comparison](../hia_records_native/README.md) uses the [scan parser](../hia_records_scan/full.hepta) for all three languages. This study also compiles the newer [type-recognizing parser](../hia_records_lists/types.hepta) for each language. Within each language only the reader changes. Planning, packing and writing use the same binaries across both versions. Across languages all four commands are independent. The six routes use 15 distinct static executables.

[The generator](generate.py) captures the 81-function scalar definition used to produce the HIA program, then passes the same syntax to the [native renderers](../hia_records_native/readers.py). The [Rust](matched.rs) and [C++](matched.cpp) commands retain checked buffer operations and unsigned arithmetic. The first Rust build refused two unused encoder temporaries. The generator now marks those names as unused and retains the assignments. Both final builds keep the original warning flags, optimization level 3, native CPU tuning, LTO and static linking. The HIA executable uses the earlier [experimental compiler](../hia_records_tight/README.md).

Each cell below is a marginal median in milliseconds per 62-file pass. Reader time is measured inside the complete workflow. Child CPU includes all four stages. Marginal medians and medians of paired ratios can differ.

| Route | First wall | Repeat wall | First reader | Repeat reader | First CPU | Repeat CPU |
|---|---:|---:|---:|---:|---:|---:|
| HIA scan | 703.560 | 608.731 | 353.946 | 317.270 | 488.231 | 435.112 |
| Rust scan | 418.386 | 365.131 | 71.537 | 60.877 | 229.626 | 197.226 |
| C++ scan | 390.023 | 343.876 | 67.056 | 58.032 | 204.720 | 177.560 |
| HIA types | 460.466 | 391.410 | 130.532 | 109.768 | 268.621 | 226.913 |
| Rust types | 399.715 | 351.405 | 56.549 | 50.159 | 211.472 | 187.435 |
| C++ types | 388.864 | 338.493 | 57.139 | 48.884 | 197.418 | 168.483 |

Each newer reader won all 48 paired reader comparisons within its language. HIA won all 48 complete passes against HIA scan. Rust and C++ won 42 and 37 respectively against their own scan routes. HIA types beat Rust types zero times and C++ types once. Comparing HIA types with the older Rust and C++ readers would have reduced its measured first-trial deficits to 11.48% and 17.64%.

## Where time went

[Per-source accounting](gaps.json) sums elapsed and child CPU time using integers. Positive differences mean HIA took longer. These values are **means** in milliseconds per pass over both trials, so stage differences add to the total before rounding. The residual measures work outside the four command timers.

| HIA minus | Planner | Reader | Packer | Writer | Residual | Total wall | Reader CPU |
|---|---:|---:|---:|---:|---:|---:|---:|
| Rust | 1.319 | 72.585 | −4.613 | −12.208 | −0.731 | 56.351 | 67.928 |
| C++ | 5.000 | 73.096 | −2.959 | −0.576 | −0.535 | 74.026 | 68.855 |

HIA used more reader CPU on every source. The largest five contributors were `agent_response_schema`, `mcp_input_diagnostic`, `mcp_service_setup`, `mcp_sdk_request` and `mcp_job_bridge_registry`. They accounted for 25.86% of the reader CPU difference against Rust and 25.44% against C++. Most of the difference spans the remaining 57 files. The measurements do not distinguish instruction selection, runtime checks or standard I/O costs within the reader.

## Workload and controls

[The first manifest](matched.json) and [repeat manifest](repeat/matched.json) bind 62 sources at `d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9`, 2,112 functions, 71 assembly slices, 71 record batches and 256 writer segments. All routes use the same Python host producer. Actual output feeds each successive stage. The observer checks every request, reply, status, empty stderr and the final 20,580,952 bytes per pass. Timings include process creation, pipes and reassembly. Source loading, compilation and the final reference comparison are outside the timed region. The comparison covers the workspace producer on Linux x86-64 and excludes service network latency and compiler bootstrap.

The [first](flow-0.csv) [trial](flow-1.csv) and [repeat](repeat/flow-0.csv) [blocks](repeat/flow-1.csv) retain all 132,480 child invocations and 17,856 workspace conversions. Each trial ran twelve rounds on all 32 available logical CPUs, then twelve on CPUs 3 and 6 on distinct physical cores of a shared AMD Ryzen AI MAX+ 395. Within every file and block, every route occupied every position twice and each ordered predecessor pair occurred twice. The repeat rebuilt all three newer readers byte for byte, reversed the route list and used different file permutations. All samples remain included. Four major faults were observed in C++ types, one in packing during the first trial and three in reading during the repeat.

[First](verified.json) and [repeat](repeat/verified.json) controls compared all six readers on 20,051 inputs per trial. These included 6,350 syntax cases, 80 resource cases, 1,365 instruction cases and 12,256 edge cases. All statuses and complete output bytes matched the retained transcripts. Earlier planner, packer and writer controls also passed.

## Reproduction

Keep the other experiments in sibling directories. The offline check replays both schedules, checks every timing sample and verifies that the elapsed time differences sum to the complete route gap in integer nanoseconds.

```bash
set -eu
set -o pipefail
python3 -I -S -B test_matched.py
python3 -I -S -B analyze.py | cmp - summary.json
python3 -I -S -B analyze.py --repeat --records repeat | cmp - repeat/summary.json
python3 -I -S -B attribute.py | cmp - gaps.json
```

For new runs follow the [native setup](../hia_records_fast/README.md#replay) through construction of the frozen BASE with independently rebuilt binaries. Keep the same compiler versions, paths, interpreters and driver. Use a fresh private output directory and two permitted logical CPUs on different physical cores. All six reader inputs are regenerated or retained at their original digests.

```bash
set -eu
umask 077
FIRST="$OUT/matched-first"
SECOND="$OUT/matched-repeat"
for task in first second; do
  if test "$task" = first; then
    result="$FIRST"
    run=measure.py
    check=verify.py
  else
    result="$SECOND"
    run=repeat.py
    check=repeat_controls.py
  fi
  python3 -I -B "$run" --native "$N" --baseline "$BASE" --root "$ROOT" \
    --compare "$COMPARE" --flow "$EXP/hia_records_flow" --originals "$FLOW/bin" \
    --previous "$EXP/hia_records_reader" --scan "$SCAN" --driver "$DRIVER" \
    --output "$result" --cpus 3 6
  cmp matched.cpp "$result/matched.cpp"
  cmp matched.rs "$result/matched.rs"
  cmp ../hia_records_lists/types.hepta "$result/types.hepta"
  python3 -I -B "$check" --native "$N" --scan "$SCAN" --results "$result"
done
python3 -I -S -B analyze.py --records "$FIRST" > "$FIRST/summary.json"
python3 -I -S -B analyze.py --records "$SECOND" --repeat > "$SECOND/summary.json"
python3 -I -S -B attribute.py --first "$FIRST" --second "$SECOND" > "$OUT/gaps.json"
```
