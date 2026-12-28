# Compact-list HIA, Rust and C++ on the same workspace jobs

The [compact-list reader](../hia_reader_fast/README.md) reduced paired
reader time by **13.59%** and total time by **7.32%** against the
[full scan reader](../hia_records_scan/README.md) on this AMD host.
It finished first among the two HIA routes in all 24 passes, both for
reading and for the complete job. Its median total time improved for
61 of the 62 sources. Child CPU time fell by 13.88% in the reader and
9.80% overall by median paired ratio.

Rust and C++ won **all 24** complete passes against the candidate.
The HIA candidate took 1.479 times as long as Rust and 1.527 times as
long as C++ by paired ratio. The largest gap remains in the reader.

| Route | Planner | Reader | Records | Writer | Wall | Child CPU | Four executables in bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full HIA | 25.505 | 294.076 | 57.972 | 93.357 | 560.835 | 402.760 | 352,896 |
| Compact-list HIA | 23.635 | 253.585 | 57.846 | 93.259 | 520.604 | 362.640 | 366,837 |
| Rust | 22.700 | 58.611 | 63.089 | 113.936 | 355.787 | 186.523 | 4,702,272 |
| C++ | 20.095 | 57.126 | 64.313 | 106.113 | 343.527 | 168.821 | 3,167,664 |

Times in milliseconds are separate medians over 24 full passes per
route. Wall time includes the producer, process startup, pipes and
transport checks. The four stage columns cover timed command calls.
Child CPU sums user and system time for the launched commands.
The last column sums static file sizes and does not measure memory use.

## Paired results

The table gives the median of the candidate time divided by the
comparison time in the same block and pass. Values below one favor
the candidate. The [complete summary](summary.json) also includes
per-stage wins, child CPU ratios and paired differences.

| Comparison | Planner | Reader | Records | Writer | Complete |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full HIA | 0.997 | 0.864 | 1.001 | 0.999 | 0.927 |
| Rust | 1.041 | 4.354 | 0.927 | 0.832 | 1.479 |
| C++ | 1.192 | 4.448 | 0.938 | 0.899 | 1.527 |

The first block allowed all 32 logical CPUs of an AMD Ryzen AI MAX+ 395.
The second allowed CPUs 6 and 11 with disjoint thread sibling sets.
The one-minute system load averages at block boundaries ranged from
17.69 to 21.86. Other work was running. Affinity did not reserve CPUs.
In these two blocks the complete paired candidate ratios against Rust
were 1.611 and 1.351. Against C++ they were 1.691 and 1.379. Against
full HIA they were 0.920 and 0.936. Conclusions concern these four
pipelines, compiler builds and observed conditions.

## What ran

The [native study](../hia_records_native/README.md) supplies separate
planner, reader, record packer and writer commands for each language.
The native readers share the upstream parsing algorithm. The two HIA
routes share their other three binaries. The [builder](build.py)
reconstructed the HIA commands and compiled all four Rust and all
four C++ commands with the [original flags](../hia_records_flow/build.json).
The compilers were rustc 1.99.1 and g++ 15.2.0. The four C++ images
matched the earlier native study. The four Rust image hashes differed.
The [build record](build.json) binds the actual images used here.
A second build in a separate output directory under the same source
paths reproduced the build record and all 19 executables byte for byte,
including the control commands.

Each route consumed the same 62 HIA MCP sources at
`d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9`. A pass read 8,209,909
source bytes and produced 20,580,952 workspace bytes for 2,112 functions.
Each pass launched 62 planners, 71 readers, 71 record packers and
256 writers. Before measurement each native route and the candidate
agreed byte for byte on all 460 requests and replies and all 62 results.
The stock producer independently checked the graph, record and
workspace fixtures. The original planner, packer and writer controls
passed. Every measured reader also matched the previous reader
transcripts on 6,350 syntax cases, 80 resource boundaries and 111
compact-list and fallback cases, including exit codes 2 and 3,
empty diagnostics and exact output bytes.

[Measurement](measure.py) used the existing producer and stage observer.
Both blocks ran 12 passes per route. Every route occupied each of the
four order positions three times per source and block. Each ordered
pair of distinct routes appeared in adjacent positions three times per
source and block. All 44,160 timed calls and 5,952 complete workspace
builds passed byte checks. Compilation, controls, reference creation,
warm-up and the final workspace comparison were outside timed regions.

## Replay

For offline verification, run these commands here with Python 3.11 or
newer. The packed files retain both full CSVs as base64-encoded XZ.

```sh
python3 -ISB test_native_readers.py
python3 -ISB analyze.py | cmp - summary.json
```

For a new Linux x86-64 measurement, set BASE to a clean checkout of the
historical source commit above. Set CPU1 and CPU2 to two allowed logical
CPUs on distinct physical cores. Use a host with sysfs topology, Bash,
Git, binutils, Python with the authoring dependencies, g++, rustc and
static libraries. Keep the temporary directory outside both checkouts.

```sh
set -eu
OUT=$(mktemp -d)
mkdir "$OUT/tmp"
export TMPDIR="$OUT/tmp"
bash ../hia_reader_fast/build.sh "$BASE" "$OUT/bootstrap"
python3 -IB build.py "$BASE" "$OUT/bootstrap" "$OUT/tools"
python3 -IB measure.py "$BASE" "$OUT/tools" "$OUT/run" --cpus "$CPU1" "$CPU2"
python3 -ISB analyze.py --records "$OUT/run" > "$OUT/summary.json"

bash ../hia_reader_fast/build.sh "$BASE" "$OUT/rebuild"
python3 -IB build.py "$BASE" "$OUT/rebuild" "$OUT/repeat"
cmp "$OUT/tools/build.json" "$OUT/repeat/build.json"
for image in "$OUT/tools/bin/"*; do
    cmp "$image" "$OUT/repeat/bin/${image##*/}"
done
```

The offline tests pin the retained measurements. New runs verify the
same inputs, HIA commands, native sources and control transcripts while
recording their own native binary identities and timings.
