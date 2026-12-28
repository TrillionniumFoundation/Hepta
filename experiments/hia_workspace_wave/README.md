# One writer process for four HIA workspace modules

[The pinned workspace producer](../hia_workspace_frontend/producer.py)
submits the same graph, rank bounds, namespace and record bytes once
for each of four modules. Only the selected module number changes.
The [new writer](writer.hepta) consumes the first request in a range
and returns all four segments. Both Rust and C++ also execute this
protocol, with their original native planner, reader and record
stages. Every timed path still launches fresh static x86-64 Linux
processes. The historical producer and public command API are unchanged.

## Paired results

The workload covers 62 HIA sources containing 8,209,909 bytes and
2,112 functions. Each full pass produces 20,580,952 bytes of workspace
output. Each row compares the same producer with one or four modules
per writer process. Wall times are medians of complete passes. Ratios
are medians of paired pass ratios, so they can differ from ratios of
the displayed medians. A win means lower total wall time in that pair.

| CPU | Reader and tools | One module, ms | Four modules, ms | Total ratio | Writer ratio | Wins |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Core i5-3230M | HIA regular | 1908.405 | 1677.592 | 0.8566 | 0.3373 | 16/16 |
| Core i5-3230M | HIA direct | 1994.970 | 1724.149 | 0.8682 | 0.3312 | 16/16 |
| Core i5-3230M | Rust | 1667.682 | 1377.491 | 0.8251 | 0.3327 | 16/16 |
| Core i5-3230M | C++ | 1632.285 | 1334.878 | 0.8328 | 0.3400 | 16/16 |
| Xeon E5-2673 v3 | HIA regular | 1964.138 | 1663.250 | 0.8539 | 0.3406 | 16/16 |
| Xeon E5-2673 v3 | HIA direct | 2035.970 | 1720.741 | 0.8539 | 0.3397 | 16/16 |
| Xeon E5-2673 v3 | Rust | 1791.037 | 1467.522 | 0.8140 | 0.3334 | 16/16 |
| Xeon E5-2673 v3 | C++ | 1745.987 | 1425.774 | 0.8153 | 0.3442 | 16/16 |

Grouping reduced total HIA regular time by 14.34% on the Core i5 and
14.61% on the Xeon. It won in all 32 paired passes. Per-source
medians improved for every one of the 62 sources on both hosts.
Regular also beat direct in all 32 grouped passes.

Rust and C++ benefited more from the same protocol change. Grouped
regular took 1.191 times Rust and 1.232 times C++ on the Core i5,
and 1.140 and 1.168 times on the Xeon. It lost all 32 matched passes
to each. The reader remains the largest measured stage gap. Its
grouped median was 477.786 ms on the Core i5 against 227.966 ms for
Rust and 219.884 ms for C++. On the Xeon those times were 429.313,
248.003 and 235.816 ms. The [Core i5](ivy-bridge/summary.json)
and [Xeon](haswell/summary.json) summaries retain all stage times.

The hosts had different background loads. The one-minute load
averages measured at block boundaries ranged from 0.66 to 1.16 on
the four-logical-CPU Core i5 and 36.42 to 36.79 on the 48-logical-CPU
Xeon. The results support paired comparisons within each host.
They do not establish a CPU ranking.

Per complete pass, the writer phase now starts 64 commands instead
of 256. The other stages still start 62 planners, 71 readers and 71
record encoders. Total process count drops from 460 to 268.
Writer input sent through pipes falls from 82,725,848 to 20,681,462
bytes. Output increases from 20,581,208 to 20,583,256 bytes due to the
64 length headers. The largest grouped response is 882,614 bytes.

## Protocol and safeguards

* The [generator](generate.py) verifies and regenerates the historical
  writer before deriving the new HIA program. It checks the native
  source digests before generating the matching Rust and C++ writers.
  All three require four modules and selector zero. Each response
  starts with four little-endian 64-bit lengths followed by the four
  original replies in module order, including each success byte. A
  rejection in any module fails the request with status 2 and no
  partial reply.
* The HIA implementation also uses checked `buffer.copy_range` transfers
  for admitted slices and skips groups of eight zero edges within a
  single graph row. The HIA measurements include both changes.
  The additional writer study below varies them independently.
* Input remains capped at 900,000 bytes. Across four modules each
  body appears just once. A conservative additional bound allows 256
  separators, 512 imports of at most 128 bytes, 256 exports of at most
  eight bytes and 4,096 framing and fixed text bytes. With the input
  cap the total stays below 1 MiB. Existing bounds on identifiers,
  graph size and each module's interface remain in force.
* The [transport](frames.py) stores replies for only one source at a
  time. It checks all 256 logical requests against the stock bytes,
  including later selectors and split rank ranges. The original
  producer still constructs and hashes all 256 logical requests,
  rejoins the segments and enforces the workspace cap. An unchanged
  stage observer compares all physical inputs and outputs and the
  complete producer result to the original. No outputs from warmup
  or earlier calls are reused between workspaces.
* The [build](build.py) compares 111 grouped cases on HIA from the
  original and optimized compilers, Rust and C++. The 80 accepted
  inputs must match the original four successful replies exactly.
  The 31 refusals include a case where part zero succeeds but the
  fourth module exceeds the 128-entry interface cap. All four
  commands must also reproduce every real grouped reply before
  timing. Repeated Rust and C++ builds must match byte for byte.

## Isolating the writer changes

[The independent writer study](ablate.py) replays the 64 rank ranges on
the Core i5 with five versions of the command. Each round times the
original four launches per range and one launch for each of four
grouped implementations. Its [6,400 samples](ivy-bridge/ablation.json)
cover 10,240 launches across 20 rounds. The controls and one complete
warmup are excluded. The original four requests travel consecutively
within a range for this study. Each route occupies each position and
precedes each other route four times per range. This measures process
and pipe time for prebuilt requests. It excludes the Python producer
and uses a separate run, so these times must not be subtracted from
the full-pass measurements.

| HIA writer | Median wall, ms | Median child CPU, ms | Paired wall versus plain grouping |
| --- | ---: | ---: | ---: |
| Original single-module commands | 331.456 | 215.120 | 2.6047 |
| Plain grouping | 127.422 | 90.156 | 1.0000 |
| Grouping and bulk copies | 108.853 | 72.329 | 0.8497 |
| Grouping and skipping zero edges | 123.996 | 86.640 | 0.9718 |
| Grouping and both changes | 104.756 | 68.565 | 0.8250 |

Grouping alone cut paired writer wall time by 61.61%. With grouping
already active, bulk copies saved 15.03%, skipping absent edges saved
2.82%, and the combination saved 17.50%. These are separate paired
comparisons. An exploratory run with only the four grouped writers
was excluded before adding the single-module control.

## Measurement

The [schedule](measure.py) covers eight routes. Four start from
[regular](../hia_records_thread/regular.hepta), [direct](../hia_reader_direct/generate.py),
Rust or C++. Four use exactly the same first three stages and the
new corresponding writer. Within an affinity block each route
occupies each of eight positions once per source. Every ordered
adjacent pair also occurs once per source. Source order changes
each round. A complete warmup precedes each block and is excluded.

Each host contributes 7,936 measured workspace constructions and
46,592 subprocess launches across eight rounds with its inherited
affinity and eight rounds on CPUs 0 and 2, on distinct physical cores.
Affinity limits allowed scheduling and does not reserve the cores.
Stage wall times include process launch, pipes and exit. Total wall
time includes producer assembly, framing and checks. CPU figures
measure user and system time of children. The two HIA routes use
the same pinned static driver. Both native routes use optimized
static builds with native CPU targeting, link-time optimization
and flags from the [original build](../hia_records_flow/build.json).
This is a workspace construction benchmark. It does not time final
machine-code generation, remote RPC or a production installation.

The 15 HIA executables were byte-identical between hosts. All ten
CPU-targeted native executables differed. The Xeon used a sparse
historical checkout with the same Git commit and tree as the full
checkout. Several setup attempts stopped on omitted inputs before
any timing. The final checkout restored those exact blobs, including
the ABI files, project marker, role inventory and word64 protocol.
The generator also received the matching `lanes.s` assembler input.
Both complete controls and the original frame transcript passed
before measurement.

## Replay

Run these commands from this directory in a complete experiment
checkout. Each host folder contains build and schedule manifests,
the original two CSV streams compressed with XZ and encoded in
base64, and a recomputable summary. The [analyzer](analyze.py) checks
the original producer inventory, grouped transcript, code and raw data
digests, slot and adjacency balance, physical command counts and CPU
affinity. The [offline tests](test_wave.py) also reject altered source
pins, duplicate binary identities, malformed frames, stale requests,
substituted group digests and missing, extra or reordered samples.

```sh
python3 -ISB test_wave.py
python3 -ISB ablate.py ivy-bridge
for host in ivy-bridge haswell; do
    python3 -ISB analyze.py "$host" | cmp - "$host/summary.json"
done
```

For fresh measurements provide a clean checkout at
`d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9` as `BASE`, distinct
physical cores `CPU1` and `CPU2` from a larger affinity set, and
an executable temporary filesystem. Use Linux x86-64 with Python
3.12 or later, Git, GNU binutils and static Rust and C++ toolchains.
The recorded builds used rustc 1.95.0 and g++ 13.3.0.

```bash
set -euo pipefail
umask 077
OUT=$(mktemp -d)
mkdir "$OUT/tmp"
export TMPDIR="$OUT/tmp"
bash ../hia_reader_fast/build.sh "$BASE" "$OUT/bootstrap"
python3 -IB ../hia_reader_native/build.py "$BASE" "$OUT/bootstrap" "$OUT/current"
python3 -IB build.py "$BASE" "$OUT/bootstrap" "$OUT/current" "$OUT/tools"
cmp writer.hepta "$OUT/tools/writer.hepta"
python3 -IB measure.py "$BASE" "$OUT/tools" "$OUT/run" --cpus "$CPU1" "$CPU2"
python3 -ISB analyze.py "$OUT/run" > "$OUT/summary.json"
python3 -IB ablate.py "$OUT/run" --run "$BASE" "$OUT/bootstrap/tight/build-0/lanes-2" \
    "$OUT/tools/bin" "$OUT/ablation"
cp "$OUT/ablation/ablation.json" "$OUT/run/"
python3 -ISB ablate.py "$OUT/run"
```
