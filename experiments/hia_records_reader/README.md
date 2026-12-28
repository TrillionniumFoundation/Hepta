# Assembly reader on complete workspace builds

A checked HIA reader reduced paired elapsed time by **26.16%** against the previous fused HIA route. It won all 24 paired passes and lowered the median for each of the 62 source files. The median for one complete pass moved from 942.916 to 699.384 ms. The two native comparison routes replace planning and record packing with Rust or C++. Both use the same new HIA reader and HIA writer. The data leave the HIA and C++ routes effectively tied.

## What changed

[reader.py](reader.py) transforms the assembly reader from Hepta `d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9`. It verifies the original generator and the original emitted HIA source before changing the authoring syntax tree. Each generation runs in its own process. Only the reader varies among the four HIA routes.

* **Ranges** uses `buffer.copy_range` for a nonempty source slice that fits completely in the output and the 8 MiB protocol limit.
* **Words** emits a separate helper for each constant JSON fragment. It writes short literals directly and longer literals in little-endian words. A final overlapping word rewrites identical in-range bytes. The result has no spill beyond the requested fragment.
* **Both** combines these changes. The original append loop remains available at the capacity boundary. It preserves partial output and error state. The measured executable grew from 145,975 to 176,739 bytes.

The compiler is the independently qualified [HIA compiler candidate](../hia_records_tight/README.md) with digest `4e2ab7cebb7e34e7b74d70f3e3ac4472dcad80772c22e0f2dc002cfe08efc73d`. The reader changes are experimental. They do not change the shipping frontend, verifier, compiler or Worker.

## Complete workload

[compare_reader.py](compare_reader.py) reuses the [preceding workspace comparison](../hia_records_flow/README.md), including the producer, executable identities, independent graph and record oracles, original workspace inventory and complete input and output checks. The 62 real assembly sources contain 2,112 functions. Every pass checks all 71 reader frames with 20,418,048 reply bytes, all 71 record frames, 62 graph plans and 256 workspace writer replies. The final workspace bytes total 20,580,952 per pass. Each command starts a fresh process. Elapsed time includes process startup, pipes, framing, transport checks and assembly of the final workspace. The outer timer excludes initial source loading, compilation and the final comparison to the retained reference. CPU time sums child user and system time.

The six routes ran in balanced order for 12 passes on all 32 logical CPUs and 12 passes on CPUs 3 and 6 on separate physical cores. This covers 8,928 complete workspace builds and 66,240 measured command invocations. All observations are retained in [block zero](flow-0.csv) and [block one](flow-1.csv).

| Route | Reader ms | Planner ms | Records ms | Writer ms | Total elapsed ms | Child CPU ms |
|---|---:|---:|---:|---:|---:|---:|
| Previous fused HIA | 641.428 | 27.267 | 68.341 | 105.068 | 942.916 | 765.904 |
| Ranges | 609.247 | 25.784 | 68.225 | 105.203 | 914.238 | 733.669 |
| Words | 427.724 | 26.784 | 65.901 | 105.217 | 722.650 | 553.480 |
| Both | 402.870 | 26.229 | 66.647 | 104.224 | 699.384 | 526.952 |
| Rust planner and records | 398.864 | 26.408 | 72.529 | 102.313 | 698.579 | 532.116 |
| C++ planner and records | 401.235 | 22.943 | 67.633 | 102.674 | 696.365 | 525.357 |

Each cell is a separate median over 24 passes. The [paired analysis](summary.json) instead compares matching block and pass before taking the median. The combined change saved 247.689 ms in total and 239.917 ms in the reader. Words alone saved 219.828 ms in total. Adding range copies to words saved another 23.320 ms. The combined improvement was 26.59% in the first block and 25.70% in the second.

The combined HIA route finished 0.92% ahead of the Rust combination in the paired comparison and won 16 of 24 passes. It finished 0.18% behind C++ and won 12 of 24. The C++ planner saved a median 3.196 ms compared with HIA. Block order matters for these small differences. The shared AMD Ryzen AI MAX+ 395 host had one-minute load averages between 52.0 and 58.9 at the block boundaries. The first Rust block recorded two major page faults. These figures apply to the measured mixed routes on that host.

## Correctness and reproduction

[check_reader.py](check_reader.py) rebuilt all four readers with the original compiler, its Agent assembly command and the candidate compiler. The original compiler and Agent images were byte-identical for each reader. Eight executable configurations agreed on all 71 full frames and 1,272 differential controls including 324 accepted inputs and 948 refusals. The [control report](validation.json) includes the transcript digests. For each of 97 interpreter cases, all four programs preserved the same input, return code, complete output and dirty scratch contents. These cases include 84 capacity refusals, 3 short workspaces and 10 complete outputs. Tests exercise source-position tracking and output lengths near literal and copy boundaries. The [measurement](reader.json) also verifies the earlier planner, packer and writer controls.

Run the offline checks in this directory with the previous comparison beside it.

```bash
python3 -I -S -B test_reader.py
python3 -I -S -B analyze_reader.py | cmp - summary.json
```

For a fresh run on Linux x86-64, first follow the [workspace build instructions](../hia_records_flow/README.md#controls-and-replay). Retain the absolute paths `ROOT`, `COMPARE`, `OUT`, `FLOW`, `T` and `SEED` from that build. The original Agent must be next to the original compiler. The clean source revision, tool versions, native optimization flags and all original executable identities must match.

```bash
set -eu
umask 077
WORK="$OUT/reader"
mkdir -m 700 "$WORK"
cp ../hia_records_flow/flow.py ../hia_records_flow/build.py "$FLOW/"
python3 -I -B compare_reader.py --root "$ROOT" --compare "$COMPARE" --flow "$FLOW" \
  --originals "$FLOW/bin" --driver "$T/runs/build-0/lanes-2" --cpus 3 6 --output "$WORK/results"
python3 -I -B check_reader.py --root "$ROOT" --flow "$FLOW" --results "$WORK/results" \
  --compiler "$SEED" --driver "$T/runs/build-0/lanes-2" --agent "$(dirname "$SEED")/exec" \
  --output "$WORK/validation"
python3 -I -S -B analyze_reader.py --records "$WORK/results" \
  --controls "$WORK/validation/validation.json" > "$WORK/summary.json"
```

The analyzer checks the retained baseline inventory, executable bindings and exact schedule. New timing values and trial hashes vary.
