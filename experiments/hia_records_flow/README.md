# Complete assembly-to-workspace comparison

The HIA candidate reduced the paired elapsed time of a 62-source pass by **69.20%** against the original HIA route. Median elapsed time fell from 2,871.7 to 886.1 ms. Recompiling the assembly reader and replacing the record packer accounted for most of the difference. The reader remains the largest cost at roughly 614 ms per pass.

The two native comparison routes use independent optimized Rust or C++ implementations for **planning and record packing**. They use the same optimized HIA assembly reader and workspace writer as the fused HIA route. The small measured differences apply to these mixed implementations on a shared Linux x86-64 host. No conclusion follows about full Rust or C++ compilers, service latency, mobile devices or universal language performance.

## Inputs and execution

Each pass starts with 8,209,909 bytes from the 62 real MCP HIA assembly sources on Hepta `d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9`. A native planner returns the complete graph with 2,112 functions and 2,104 components. The original [producer](../hia_workspace_frontend/producer.py) frames the source using that graph, sends the reader output to the record packer and dispatches the actual record bytes to the native workspace writer for each of four parts. The concatenated workspace payload totals 20,580,952 bytes.

| Stage | Processes per pass | Input bytes | Output bytes |
|---|---:|---:|---:|
| Planner | 62 | 8,209,971 | 200,888 |
| Assembly reader | 71 | 8,210,393 | 20,418,048 |
| Record packer | 71 | 20,418,048 | 20,427,125 |
| Workspace writer | 256 | 82,725,848 | 20,581,208 |

The writer returns one status byte per request. Each measured pass starts 460 fresh processes. The two balanced 12-pass blocks cover 66,240 measured invocations and 8,928 complete workspace builds. Every timed call uses the bytes returned by the preceding stages, checks the entire request and reply against the stock run and requires exit zero and empty stderr. All workspaces, graph bytes, source slices and segment records must match. The independent graph oracle recomputes the expected plan. A separate JSON reference checks every record. The retained [workspace](../hia_workspace_writer/results.json) and [frontend](../hia_workspace_frontend/results.json) inventories bind the input and output digests.

[flow.py](flow.py) creates private instances of the original producer function with explicit executable bindings. A local transport observer captures each invocation using identical pipes, a 15-second wall limit and the same minimal environment for all routes. It checks all executable identities at block boundaries. This avoids charging an entire executable hash to every process launch. The stock reference also runs the original per-invocation hash checks. The outer wall clock includes framing, transport validation, content hashes, the commands and assembly of the final result. It excludes initial source loading, compilation and the final comparison to the reference. Child CPU sums user and system time. All raw durations, scheduling positions, page faults and context switches are in [block zero](flow-0.csv) and [block one](flow-1.csv). Stage 4 records the enclosing workspace operation.

## Where time changed

The [build](build.json) binds every ELF and compiler option. The four HIA variants use the stock commands, the qualified [SSE2 copy candidate](../hia_records_tight/README.md) and the [fused graph scanner](../hia_partition_next/fused.hepta). The Rust and C++ planner and record commands are freshly built with native CPU optimization level 3, LTO and static linking. All six routes produce the same full workspaces.

| Route | Planner ms | Reader ms | Records ms | Writer ms | Total wall ms | Child CPU ms |
|---|---:|---:|---:|---:|---:|---:|
| Stock HIA | 140.499 | 1,596.143 | 894.085 | 124.684 | 2,871.721 | 2,684.808 |
| Replace record command | 141.761 | 1,601.071 | 72.830 | 116.510 | 2,032.036 | 1,863.109 |
| Recompile remaining HIA commands | 58.922 | 613.649 | 62.071 | 92.261 | 921.297 | 767.986 |
| Fused HIA planner | 23.950 | 614.232 | 62.303 | 89.274 | 886.129 | 735.760 |
| Rust planner and records | 26.650 | 609.897 | 72.079 | 92.458 | 895.738 | 744.897 |
| C++ planner and records | 23.117 | 613.385 | 65.951 | 92.498 | 889.269 | 738.918 |

All entries are medians over 24 passes. Each stage is aggregated separately. Stage medians do not sum to total wall time. Paired comparisons match block and pass before taking medians.

* Replacing only the stock record command saved 842.057 ms per paired pass. The record stage itself saved 822.256 ms.
* Recompiling the other three commands with the isolated candidate saved another 1,109.908 ms. The assembly reader alone saved 986.955 ms. Planner and writer savings were 82.080 and 24.280 ms.
* Replacing the planner source with the fused scanner saved a further 33.020 ms. These three changes each improved all 24 complete passes. Small changes in identical stage times reflect noise and interactions.
* Fused HIA had a paired median advantage of 1.34% over the Rust combination and 0.86% over the C++ combination. It won 20 and 19 of 24 passes respectively. The C++ planner itself took 1.125 ms less per paired pass. On the two-core block the complete HIA and C++ routes were especially close, with a median paired ratio of 0.998516 and seven HIA wins in twelve passes.

The host was an AMD Ryzen AI MAX+ 395. Block zero used all 32 logical CPUs. Block one used logical CPUs 3 and 6 on separate cores. One-minute load averages ranged from 38.8 to 46.3 at measured block boundaries. Host sharing and normal run variation limit the interpretation of the small native-comparator margins. No measured invocation was discarded. No major page faults were observed.

## Controls and replay

Every planner passed 243 graph controls, including 11 refusals. Both readers refused all three malformed frames. Each record packer passed the 75 original controls. Both writers ran the 16 original framing cases with 646 segments, one extra accepted frame and 27 refusals. [analyze_flow.py](analyze_flow.py) verifies the stage sequence, transfer sizes, order balance, resource counters and exact frame inventory. [test_flow.py](test_flow.py) binds the published source and report hashes and rejects changed routes, dropped observations, missing controls and broken byte links.

From this directory with the supporting experiments alongside it, run the following offline checks.

```bash
python3 -I -S -B test_flow.py
python3 -I -S -B analyze_flow.py | cmp - summary.json
```

To reproduce on Linux x86-64, follow the [12-program study](../hia_records_tight/README.md#fresh-reproduction) first. Keep its absolute `ROOT`, `COMPARE`, `SEED`, `OUT` and `T` paths. The build uses the published study report as a fixed executable and source reference. Create a separate reference folder containing that report and the two freshly built inputs. Preserve the new timing report in its own output directory.

```bash
set -eu
umask 077
FLOW="$OUT/flow"
mkdir -m 700 "$FLOW" "$FLOW/tight" "$FLOW/tight/build-0"
cp ../hia_records_tight/report.json "$FLOW/tight/"
cp "$T/runs/build-0/lanes-2" "$T/runs/build-0/lanes_short.hepta" "$FLOW/tight/build-0/"
python3 -I -B build.py --root "$ROOT" --compare "$COMPARE" --tight "$FLOW/tight" \
  --seed "$SEED" --work "$FLOW/bin"
python3 -I -B flow.py --root "$ROOT" --compare "$COMPARE" --tools "$FLOW/bin" \
  --output "$FLOW/runs" --cpus 3 6
python3 -I -S -B analyze_flow.py --records "$FLOW/runs" --build "$FLOW/bin/build.json" \
  --experiments "$ROOT/experiments" > "$FLOW/summary.json"
```

The two input files from the rebuilt trial must match the original compiler and HIA source digests. The new build checks both, independently compiles the full set of binaries and rejects changed references or native tool versions. Timings and trial hashes naturally vary.
