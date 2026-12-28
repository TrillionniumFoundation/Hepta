# Apple Silicon scans of 62 HIA MCP source files

On an Apple M5, the HIA NEON functions took 2.27% to 3.58% longer than
the faster of two explicit NEON controls. Each cell gives the median
time in **milliseconds per pass** over 8,209,909 bytes. The last column
uses the ratio of the medians. Lower times are better.

| Build | Function | HIA | C++17 | Rust | HIA vs faster control |
| --- | --- | ---: | ---: | ---: | ---: |
| [1](run1.json) | count_lf | 0.078441 | 0.076870 | 0.076098 | +3.08% |
| 1 | count_starts | 0.076837 | 0.075611 | 0.074723 | +2.83% |
| [2](run2.json) | count_lf | 0.077958 | 0.075949 | 0.075266 | +3.58% |
| 2 | count_starts | 0.077382 | 0.075665 | 0.076212 | +2.27% |

Both builds ran on the same machine using macOS 26.6.2, Apple clang
21.0.0, Rust 1.95.0 and Python 3.14.3. Their object files and final
executable matched by SHA-256. These measurements cover two hot
in-memory scans on one machine. They exclude file loading, code
generation, parsing, service execution and transport. This small
difference does not establish an ordering across machines or workloads.

## Method

[run.py](run.py) checks the pinned role inventory, file lengths and
digests, then concatenates files by path for read-only mapping.
[scan.c](scan.c) passes each file separately to the same indirect
function interface. A Python byte count provides the expected answer
for every call. One pass finds 208,753 LF bytes or 8,209,909 bytes
outside the UTF-8 continuation range. The second count equals the
corpus length. This input has limited coverage of that predicate.
The function does not validate UTF-8.

The [existing mobile emitter](../hia_scan_mobile/suite.py) produces
the HIA objects and the expected function bytes. The runner compares
the object records to the retained Apple build and checks the loaded
HIA bytes before and after timing. The controls use [C++](../../benchmarks/hia_source_scan_arm64/simd.cpp)
and [Rust](../../benchmarks/hia_source_scan_arm64/simd.rs) at optimization
level 3. The Rust adapter switches to core and renames the exports.
Each build passes 6,894 guard checks across the six functions and
14,992 more on 16 HIA variants. These checks exercise varied bytes,
lengths, pointer bounds and protected pages outside the timed region.

After warming every pair, each build runs 24 rounds with all six
implementation orders represented four times. The first function
alternates after each six-round block. A sample covers 16 passes,
including answer checks, on CLOCK_MONOTONIC_RAW. The two builds total
285,696 timed calls and 37,831,260,672 input bytes with repeated reads.
The receipts preserve all samples in nanoseconds in HIA, C++, Rust order.

## Reproduction

From a checkout containing this experiment, verify the two records
on any host with Python 3. This checks the receipt digests, sources,
object identities, sample counts and medians.

```sh
D=experiments/hia_macos_role_scan
python3 -IB "$D/verify.py"
```

For another measurement use native Apple Silicon, clang, rustc and a
read-only checkout `FROZEN` at `c462f377d6c8da77b61e2f1ede73a70ddd1b59a4`
for the role corpus. The runner uses the current checkout for the
emitter and controls. Supply an output location outside the repository.

```sh
D=experiments/hia_macos_role_scan
OUT=$(mktemp -d)
python3 -IB "$D/run.py" "$FROZEN" > "$OUT/observed.json"
python3 -IB "$D/verify.py" --compare "$OUT/observed.json"
```

The companion [Android observation](../../docs/evidence/hia-service-846f109/README.md)
covers end-to-end behavior of a bounded in-memory service fixture.
