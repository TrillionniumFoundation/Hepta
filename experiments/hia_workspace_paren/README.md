# List parsing in grouped HIA workspace builds

[The new HIA reader](listed.hepta) starts from the
[parenthesis scanner](../hia_records_pairs/paren.hepta) at
`e1c140d986f5e87e96db9566a2c074895e6aa5ec`. It only changes the
compact list routine. It uses the [four-module writer](../hia_workspace_wave/README.md)
to preserve the previous workload of 62 programs, 2,112 functions,
71 reader slices and 20,580,952 workspace bytes. The HIA routes share
planning and record encoding. Rust and C++ each have independent
commands for all four stages.
The shared host still checks every logical request and final result.

## What changed

The [generator](generate.py) specializes two common token classes.

1. For a lowercase `v`, a bounded eight-byte load supplies up to
   seven decimal suffix bytes. After the shift, the highest byte
   is zero. In each lane, the input's high bit or the sign bit of
   either unsigned byte difference flags a non-digit. Every earlier
   digit is in range and cannot borrow from the next lane, so the
   first flag has an exact position. The zero top byte guarantees a
   flag even after seven digits. The fast path commits only at the
   list boundary, a comma or a colon. It falls back to the ordinary
   identifier recognizer for `v123x`, longer numbers and other names.
2. For a typed entry the reader matches `u64`, `mutbuf`, `readbuf`
   and `bool` after the colon. It requires a full word in the input,
   a complete token within the list, and either end of list or a
   comma. Tokens such as `u64_t` take the original path.

Neither shortcut writes to the output or scratch buffer during token
recognition. The existing list routine handles punctuation, capacity,
position tracking, fallback and emission. The executable grew from
209,625 to 216,763 bytes. The `digits` and `types` variants isolate the
two changes. The previous [direct reader](../hia_reader_direct/README.md)
and [indexed names](../hia_records_pairs/paired.hepta) are independent
comparisons.

## Measurements

The parenthesis reader plus grouped writer cut complete pass time by
**14.22%** relative to the same reader and original single-module
writer. It won 16 of 16 paired passes, saved a median 284.924 ms per
pass and reduced writer wall time by 66.78%. Median time improved on
all 62 sources. With both writers already grouped, the parenthesis
reader took 0.83% less total time than regular (11 of 16 wins) and
6.11% less than direct (16 of 16).

The new list shortcuts did not produce a stable additional gain.
`listed_four` took 1.000145 times `paren_four` on paired wall time,
with eight wins and eight losses. Its reader phase alone took
1.010358 times as long in the full route. The independent isolated
reader ratio was 1.000230 with ten wins and ten losses. The larger
image therefore remains experimental.

| Workspace route | Median wall, ms | Median child CPU, ms | Reader, ms | Writer, ms |
| --- | ---: | ---: | ---: | ---: |
| `cpp_four` | 1374.090 | 520.332 | 227.856 | 130.846 |
| `direct_four` | 1779.094 | 882.569 | 561.675 | 132.758 |
| `listed_four` | 1674.644 | 798.029 | 478.153 | 131.703 |
| `paired_four` | 1679.288 | 790.039 | 468.489 | 132.136 |
| `paren` | 1945.734 | 966.156 | 468.969 | 396.594 |
| `paren_four` | 1665.536 | 786.299 | 466.279 | 132.082 |
| `regular_four` | 1704.200 | 807.045 | 486.575 | 131.003 |
| `rust_four` | 1414.500 | 552.912 | 234.177 | 145.111 |

| Isolated reader | Median wall, ms | Median child CPU, ms | Paired wall vs paren | Wins vs paren |
| --- | ---: | ---: | ---: | ---: |
| `digits` | 481.917 | 425.074 | 0.9920 | 14/20 |
| `direct` | 583.494 | 525.349 | 1.1990 | 0/20 |
| `listed` | 492.336 | 435.075 | 1.0002 | 10/20 |
| `listed_seed` | 883.133 | 824.548 | 1.7957 | 0/20 |
| `paired` | 482.982 | 425.927 | 0.9955 | 11/20 |
| `paren` | 492.216 | 436.375 | 1.0000 | — |
| `reader_cpp` | 235.772 | 189.479 | 0.4841 | 20/20 |
| `reader_rust` | 252.832 | 204.675 | 0.5064 | 20/20 |
| `regular` | 504.285 | 446.821 | 1.0328 | 3/20 |
| `types` | 493.348 | 435.154 | 1.0067 | 6/20 |

Against grouped Rust and C++, the grouped parenthesis route needed
18.29% and 22.30% more total time, respectively. The HIA reader
took 1.99 times the Rust reader and 2.07 times the C++ reader in
those same routes. Its writer time was 0.91 times Rust and 1.01
times C++. These comparisons identify the reader as the largest
remaining measured gap.

The isolated `digits` reader looked promising, so a separate
[follow-up](result/followup/summary.json) ran all four grouped HIA
variants with the same binaries, masks and corpus. It added 3,968
workspaces and 17,152 commands. Each block had eight rounds. Every
variant occupied every slot twice per input and each ordered pair
occurred twice in adjacent slots. The following ratios use
`paren_four` as denominator. Even the fastest reader variant failed
to improve total time in a majority of passes.

| Grouped variant | Reader ratio | Reader wins | Total ratio | Total wins |
| --- | ---: | ---: | ---: | ---: |
| `digits_four` | 0.987415 | 9/16 | 1.002434 | 7/16 |
| `types_four` | 1.009090 | 6/16 | 1.005998 | 5/16 |
| `listed_four` | 1.002052 | 8/16 | 1.004188 | 5/16 |

The primary [workspace](result/pairs.json) and [isolated](result/isolated/pairs.json)
trials ran on the same Core i5-3230M under Linux x86-64. They use
the inherited four-CPU mask, then CPUs 0 and 2 on different cores.
Each block begins with a complete untimed warmup. Within a block each
route runs once in every position per input. Each ordered pair occurs
once per input as adjacent routes. No child process persists between
requests. The eight workspace routes ran eight rounds per block.
The ten isolated readers ran ten rounds per block on the exact 71
real slices. Every child receives the recorded request or the real
output of the preceding stage, and its status and full reply must
match the original.

The primary study timed 7,936 workspaces with 37,376 child commands
and 14,200 isolated reader commands. With the follow-up, the total
is 11,904 workspaces and 68,728 timed commands. The `paren` workspace
route starts 460 commands per pass, including 256 original writers.
Each grouped route starts 268, including 64 writers. The paired
statistics in [summary.json](result/summary.json) use the median
of the within-round ratios of 62-source or 71-slice totals. Ratios
can differ from those of the displayed medians. Each timed pass
includes child startup, pipes and exit. Workspace totals also
include the Python producer, per-call checks, framing and reassembly. Child CPU
excludes the parent. Command compilation, source file reads and
final verification are outside the timers.

All three languages use optimized static commands. The original and
experimental HIA compilers are content-pinned. The isolated reader
study includes the seed compilation of `listed`. The optimized driver
builds all timed HIA workspace routes. The [manifest](result/build.json)
records rustc 1.95.0 and g++ 13.3.0 with level 3 optimization, native
CPU selection and LTO. The two native readers use the prior scan
algorithm. Both native writers use grouping. This experiment covers
one CPU and one corpus. It does not measure final machine-code
emission, remote Worker latency, or an installed production service.

## Controls

[The build](build.py) requires a regenerated baseline, the exact prior
writer and reader sources, and 31 distinct static executable identities.
Ten readers returned identical bytes on all 71 real slices. The
[differential suite](check.py) additionally exercised the original
reader, paren, paired, digits, types, listed and listed built by the
seed. Every case requires identical return status, identical stdout
and empty stderr across the seven commands.

| Cases | Accepted | Syntax refusal | Resource refusal |
| --- | ---: | ---: | ---: |
| Existing syntax | 1,051 | 5,299 | 0 |
| Resource boundaries | 18 | 18 | 44 |
| Existing compact lists | 76 | 35 | 0 |
| Prior token and delimiter probes | 2,708 | 7,459 | 0 |
| New list boundaries | 452 | 1,030 | 2 |
| Total | 4,305 | 13,841 | 46 |

The new probes include all 256 possible suffix bytes for each common
type, embedded punctuation, long identifiers and lists of 255, 256
and 257 items. Another 627 original and 352 new interpreter checks
compared the entire output and dirty scratch buffers, preserved input
and return status for parenthesis and listed readers. The tests
include short buffers, short scratch and position tracking. These
checks are bounded evidence, without a universal equivalence claim.

The first remote analysis stopped before summarizing because the
temporary experiment export was missing the retained `listed.hepta`
file. The proposed source matched the source in the verified build
byte for byte. Copying that file into the temporary export allowed
the same raw observations to pass the analyzer without retiming.
The primary comparison uses those original observations.

## Reproduction

Run from this directory with the earlier experiments alongside it.
The [offline tests](test_lists.py) also run the generated token logic
with wrapping arithmetic against an independent identifier classifier.
The [analyzer](analyze.py) verifies the retained CSV streams, physical
command order, load and affinity observations, controls and source
digests before calculating the comparisons.

```sh
python3 -ISB test_lists.py
python3 -ISB analyze.py result | cmp - result/summary.json
python3 -ISB confirm.py result | cmp - result/followup/summary.json
```

For a fresh run use an executable private temporary filesystem,
a clean historical checkout at
`d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9` as `ROOT` and the
build dependencies from [the grouped writer](../hia_workspace_wave/README.md).
Choose `CPU1` and `CPU2` on different physical cores from a larger
available mask. The sample names designate independent commands.

```bash
set -euo pipefail
umask 077
OUT=$(mktemp -d)
mkdir "$OUT/tmp" "$OUT/sources"
export TMPDIR="$OUT/tmp"
bash ../hia_reader_fast/build.sh "$ROOT" "$OUT/bootstrap"
python3 -IB ../hia_reader_native/build.py "$ROOT" "$OUT/bootstrap" "$OUT/native"
python3 -IB ../hia_workspace_wave/build.py "$ROOT" "$OUT/bootstrap" "$OUT/native" "$OUT/wave"
for mode in paren digits types listed; do
    python3 -IB generate.py "$ROOT" "$mode" > "$OUT/sources/$mode.hepta"
done
cmp ../hia_records_pairs/paren.hepta "$OUT/sources/paren.hepta"
cmp listed.hepta "$OUT/sources/listed.hepta"
python3 -IB build.py "$ROOT" "$OUT/bootstrap" "$OUT/wave" "$OUT/sources" "$OUT/tools"
python3 -IB measure.py "$ROOT" "$OUT/tools" "$OUT/trials" --cpus "$CPU1" "$CPU2"
python3 -ISB analyze.py "$OUT/trials" > "$OUT/summary.json"
python3 -IB confirm.py "$OUT/trials" --run "$ROOT" "$OUT/tools" > "$OUT/followup.log"
python3 -ISB confirm.py "$OUT/trials" > "$OUT/followup.json"
```
