# Direct HIA scans on the four-stage workspace route

The direct reader reduced paired reading time by **12.72%** against
the newer fused HIA reader and **48.65%** against the earlier
[compact-list reader](../hia_reader_fast/README.md). Paired total
workspace time fell by **5.33%** and **23.84%**, respectively.
Direct beat fused on reading in 24 of 24 passes, on total time in
22 of 24 passes and on median total time for 44 of the 62 sources.
The direct command occupies 218,601 bytes, up from 213,275 for fused.

Rust and C++ still won all 24 complete passes against direct. The
largest remaining difference is in reading, where direct took about
2.17 times as long as either native implementation. It took 14.57%
longer overall than Rust and 18.73% longer than C++.

| Comparison | Reader ratio | Complete ratio | Reader wins | Complete wins |
| --- | ---: | ---: | ---: | ---: |
| Lines / fused | 0.929 | 0.972 | 24 | 21 |
| Direct / lines | 0.929 | 0.978 | 23 | 18 |
| Direct / fused | 0.873 | 0.947 | 24 | 22 |
| Direct / compact lists | 0.513 | 0.762 | 24 | 24 |
| Direct / Rust | 2.169 | 1.146 | 0 | 0 |
| Direct / C++ | 2.172 | 1.187 | 0 | 0 |

Each ratio is the median of 24 time ratios from matched rounds within
each affinity block. Values below one favor the first route. The table
below gives independent median milliseconds per 62-source pass in
each block. Child CPU sums user and system time across commands.

| Route | 32 CPUs reader | 32 CPUs total | 32 CPUs child CPU | 2 CPUs reader | 2 CPUs total | 2 CPUs child CPU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Compact lists | 292.194 | 587.741 | 416.765 | 343.924 | 736.682 | 480.457 |
| Fused | 165.398 | 453.872 | 287.598 | 208.058 | 609.333 | 348.166 |
| Lines | 151.776 | 444.212 | 274.800 | 194.253 | 597.527 | 329.185 |
| Direct | 141.778 | 427.137 | 262.291 | 179.799 | 579.702 | 320.510 |
| Rust | 61.871 | 365.411 | 201.550 | 85.275 | 520.349 | 252.673 |
| C++ | 59.803 | 344.349 | 180.740 | 85.689 | 506.329 | 231.626 |

The AMD Ryzen AI MAX+ 395 was shared. The first block allowed all
32 logical CPUs. The second allowed CPUs 6 and 11 on separate cores.
One-minute load averages at block boundaries ranged from 19.09 to
21.11. Four major page faults occurred for Rust and two for C++ in
the first block. All observations are retained. Direct-to-fused total
ratios were 0.945 and 0.948. Direct-to-Rust ratios were 1.185 and
1.102. Direct-to-C++ ratios were 1.264 and 1.153. These measurements
apply to the observed compiler builds and host conditions.

## How the reader changed

The [new program](direct.hepta) extends the [fused reader](../hia_records_fast/README.md).
Its [generator](generate.py) verifies the previous author and assembly,
then creates two new programs. The fused source remains an independent
reference. Neither installed tools nor service settings change.

**Lines** checks eight bytes at a time. It finds the first flagged byte
by isolating the lowest high bit, counting the full bytes preceding it
and returning eight if the mask is zero. A borrow can mark a later byte
but cannot move the first hit. The newline helper returns the first LF
position and scans the last partial word one byte at a time. The text
validator consumes the plain ASCII prefix before an exceptional byte.
It preserves the width limit and the original scalar control and UTF-8
checks starting with that byte.

**Direct** adds scans for the first opening or closing parenthesis and
the numeric part of an identifier. The name probe checks the source
buffer limit and clamps any lookahead to the field boundary. A suffix
that could continue the identifier uses the original loop. Short keyword
checks mask off unused bytes of an in-bounds word. The three opcode
shortcuts require the adjacent opening parenthesis.

For a version-one instruction in an active block, a line of at least
eight bytes beginning with two spaces and v and ending above ASCII 32
can call the existing regular instruction emitter directly. A declined
shape still enters the original instruction parser. Other lines retain
the previous line handler. Of 208,762 lines in the 71 actual reader
frames, 148,119 contained an assignment separator and 142,840 also met
these lexical conditions. That count describes input shapes alone.
The three common opcodes const, call and int.cast occurred 61,961,
23,335 and 13,295 times. The number of reader launches remains 71.

## Verification

The [build record](build.json) binds the previous HIA, Rust and C++
commands, the three new builds from each HIA compiler and all control
digests. The full scan and compact-list readers, plus both compiled
forms of fused, lines and direct, each ran 10,150 command cases.
These comprise 6,350 syntax cases, 80 resource boundaries, 1,365 fused
reader cases and 2,355 additional cases for lane positions, identifier
lengths, parentheses, opcodes, indentation and trailing whitespace.
Each case requires equal status and output and empty stderr. The
interpreter also compared the fused, lines and direct programs in
781 cases including dirty output and scratch, partial writes, source
positions and unchanged input. These differential checks cover the
stated profile and carry no claim of formal equivalence.

The [measurement](measure.py) uses the [existing producer](../hia_records_flow/README.md)
on the 62 real sources at `d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9`.
Each pass covers 2,112 functions, 8,209,909 source bytes and 20,580,952
workspace bytes. It launches 62 planners, 71 readers, 71 record packers
and 256 writers. The HIA routes vary only the reader. Both native
routes have their own four commands. Their readers implement the prior
scan algorithm. The compilers were rustc 1.99.1 and g++ 15.2.0, using
the original static native flags.

Two affinity blocks contain 12 passes per route. Every route occupies
each order position twice per source and block. Each ordered pair
of distinct routes occurs in adjacent positions twice per source and
block. The observer compared every command request, reply and complete
workspace with its reference. Timers include startup, pipes and producer
transport checks. Compilation, controls, warm-up and final workspace
comparison are excluded. Both complete CSVs are retained as XZ in
base64. The [summary](summary.json) derives from 66,240 command and
8,928 complete job measurements.

## Replay

Check the observations offline from this directory with Python 3.11
or newer.

```sh
python3 -ISB test_direct_reader.py
python3 -ISB analyze.py | cmp - summary.json
```

For a fresh Linux x86-64 run use the clean historical checkout above as
BASE, two allowed CPU IDs on distinct cores as CPU1 and CPU2, and the
[previous native prerequisites](../hia_reader_native/README.md#replay).
The temporary directory must lie outside the input checkouts.

```sh
set -eu
OUT=$(mktemp -d)
mkdir "$OUT/tmp"
export TMPDIR="$OUT/tmp"
bash ../hia_reader_fast/build.sh "$BASE" "$OUT/bootstrap"
python3 -IB ../hia_reader_native/build.py "$BASE" "$OUT/bootstrap" "$OUT/current"
python3 -IB build.py "$BASE" "$OUT/bootstrap" "$OUT/current" "$OUT/direct"
cmp direct.hepta "$OUT/direct/direct.hepta"
python3 -IB measure.py "$BASE" "$OUT/direct" "$OUT/run" --cpus "$CPU1" "$CPU2"
python3 -ISB analyze.py --records "$OUT/run" > "$OUT/summary.json"
```

New runs record their own native binary hashes and timings. The offline
tests pin the retained run and verify the HIA source, images, controls,
coverage and schedule. The two HIA compilers reproduce the respective
reader hashes pinned by the builder.
