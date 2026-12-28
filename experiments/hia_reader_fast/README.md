# Faster HIA workspace reader for compact lists

The [combined HIA candidate](combined.hepta) reduced paired reader
time by **7.02%** over the [full scan reader](../hia_records_scan/README.md)
and reduced complete workspace time by **5.06%**. It won 24 of 24
reader passes and 22 complete passes. It improved 56 of 62 per-source
workspace medians. The original planner, record packer and writer
remained unchanged.

| Reader | Reader ms | Total wall ms | Child CPU ms |
| --- | ---: | ---: | ---: |
| Full scan baseline | 594.990 | 1289.878 | 852.553 |
| Compact lists | 586.940 | 1269.300 | 828.778 |
| ASCII whitespace and size checks | 576.592 | 1242.526 | 822.318 |
| Combined | 546.823 | 1224.401 | 796.864 |

Cells are separate medians over all 24 passes. Paired comparisons
match block and pass before taking the median ratio. Each block
contains 12 passes for every variant. One allowed all nine guest
CPUs, the other guest CPUs 3 and 6. The guest reported an Intel Xeon
Platinum 8573C. Only guest core IDs were available via /proc/cpuinfo.
Host scheduling and physical isolation were outside the experiment's
control. The paired reader improvement was 6.36% and 7.61% in the
two blocks. Full workspace improvement was 6.06% and 4.45%.

## What changed

[candidate.py](candidate.py) checks the previous author's identity and
regenerates the published full reader. It adds two independent source
changes to that reader.

* Empty lists, one or two plain identifiers and a single typed
  identifier can emit directly after checking the complete spelling
  and reserving the exact output extent. Each ten-byte literal uses
  two overlapping eight-byte stores. The overlap repeats the same
  bytes. The original name parser determines boundaries. Enabled
  source positions, whitespace outside the recognized forms, malformed
  lists and insufficient capacity retain the complete previous path.
  The fast path writes the same cursor and width fields.
* The spacing helper consumes runs of ASCII spaces and tabs directly.
  The original Unicode helper still receives the first non-ASCII byte.
  An already validated compact JSON region with no spaces, backslashes,
  minus signs, controls or non-ASCII bytes has its original byte
  length. Other regions retain the decoded-length calculation.
  JSON admission always precedes this size shortcut.

The command grows from 178,856 to 192,797 bytes. The number of reader
launches remains 71. The experiment changes no installed command or
default path.

## Evidence

[measure.py](measure.py) uses the original 62 real HIA MCP sources
at `d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9`. The tested sparse
checkout was bound to the original commit, tree and verified blobs.
The original producer, independent graph and JSON references and
stage observer from [the workspace study](../hia_records_flow/README.md)
check the bytes sent and received at all four stages. Each 8,209,909-byte
pass produces 20,580,952 workspace bytes from 2,112 functions.
All 5,952 timed workspace jobs and 44,160 measured commands are retained.
Each reader occupies every position three times per source and block.
Each ordered pair of distinct readers occurs three times in adjacent
positions per source and block. Startup, pipes and transport validation
are timed. Initial compilation, reference preparation, warm-up and
the final workspace comparison are excluded.

[controls.py](controls.py) applies 6,350 syntax cases, 80 line and
resource boundaries and 111 additional list, whitespace and JSON cases
to each reader. The 80 boundary witnesses include 18 successes,
18 syntax refusals and 44 resource refusals. Rejections require exact
exit status and empty output and diagnostics. The checked interpreter
compares status, partial writes and every byte of dirty scratch space
in 97 previous and 72 additional cases per reader, including source
marks, short writes and undersized scratch. These are differential
tests of the stated profile, without a claim of formal equivalence.

## Independent native check

The [four-command native reference](../hia_records_native/README.md)
contains the same inventory of 460 requests and replies per pass.
All four HIA baseline commands match its hashes. [cross.py](cross.py)
built its separate planner, reader, packer and writer in C++20 with
g++ 14.2.0 and the published optimization flags. The fresh C++ and HIA
candidate passes matched byte for byte on all commands and all 62
workspaces. The native reader shares the upstream parsing algorithm.
The machine used for this comparison had no Rust compiler. Rust
coverage is limited to the published inventory check.

[pair.py](pair.py) rebuilt all four C++ binaries and independently
repeated the full byte comparison before timing. The binaries matched
the first native build. Twelve paired passes on all nine guest CPUs
covered 1,488 workspace builds and 11,040 fresh commands. Each route
ran first six times per source. The [measurements](paired.json) give
the following medians in milliseconds per pass.

| Route | Planner | Reader | Records | Writer | Wall | Child CPU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Combined HIA | 55.237 | 519.361 | 147.753 | 267.944 | 1183.380 | 769.191 |
| Complete C++ | 65.345 | 158.219 | 160.655 | 328.210 | 901.002 | 534.728 |

C++ won all 12 passes. The candidate took 1.304 times as long
end-to-end and 3.167 times as long in the reader by median paired ratio.
The reader still accounts for the largest gap. These measurements are
specific to this host and compiler. Comparing their absolute times
with the original study on different hardware would confound the result.

## Replay

Python 3.11 or newer can verify the packed CSV observations and full
summaries in this directory. Each .csv.xz.b64 file is a lossless XZ
compression of an entire CSV, encoded as base64.

```sh
python3 -ISB test_compact_lists.py
python3 -ISB analyze.py | cmp - summary.json
python3 -ISB analyze_pair.py | cmp - paired.json
```

For a new Linux x86-64 run, set BASE to a clean checkout of the
historical input commit and choose CPU IDs on distinct reported cores.
Use an output location outside all checkouts. The build requires Bash,
Git, Python with the project's authoring dependencies and binutils.
The final native comparison also requires a compiler and static libraries.

```sh
set -eu
OUT=$(mktemp -d)
bash build.sh "$BASE" "$OUT/tools"
python3 -IB measure.py --root "$BASE" --originals "$OUT/tools/bin" \
  --driver "$OUT/tools/tight/build-0/lanes-2" --output "$OUT/readers" --cpus 3 6
cmp combined.hepta "$OUT/readers/combined.hepta"
python3 -ISB analyze.py --records "$OUT/readers" > "$OUT/summary.json"
python3 -IB cross.py "$BASE" "$OUT/readers" cpp > "$OUT/cpp.json"
python3 -IB pair.py "$BASE" "$OUT/readers" cpp "$OUT/native"
python3 -ISB analyze_pair.py --records "$OUT/native" --observation "$OUT/readers" > "$OUT/paired.json"
```

The native commands also accept `rust` when rustc and static libraries
are available. Timing, compiler and image identities can vary by host.
