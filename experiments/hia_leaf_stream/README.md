# Direct x86-64 lowering for counted loops and finite state transitions

The `flow` and `tables` profiles are opt-in extensions to
[compact leaf lowering](../hia_leaf_opt/README.md). Both use the same
verified Core as the [ordinary workload](../hia_state_workloads/README.md).
Each build first generates the ordinary approved object. The profile then
requires the bounded, unsigned, call-free leaf subset, explicit borrowed
exports, checked allocations and range certificates. The default compiler,
release path, installed binaries and public ABI are unchanged.

## Same-run comparison

The historical compiler and corpus come from
[0833b58](https://github.com/TrillionniumFoundation/Hepta/commit/0833b58fbced0cbeac2c45b3349ad9474f9aa81d).
The same binary hashes were required for the ordinary HIA, compact HIA,
Rust 1.98, Clang++ 18.1 and observer controls. Both other languages used
level 3 optimization with native CPU targeting. We retained their original
source implementations throughout, including their state-machine logic.
The comparison measures elapsed time for equivalent outputs. It does not
test hand-written lookup tables in Rust or C++.

* **Histogram** covers 135,051,864 bytes in all 4,644 tracked files. Each
  run verifies all 256 little-endian u64 counts and the packed return for
  each of 129 separate chunks.
* **JSON files** covers all 979 tracked JSON files, totaling 24,884,893
  bytes. It checks one structural label per byte and 3,039 returns.
* **CI record** applies the same JSON indexer once to a complete historical
  qualification report. The source archive is
  `review-evidence/hia-native-rewrite-20261111/first-ci-f174-qualification.json.xz`.
  Decompression produced 53,015,541 bytes and independent JSON decoding
  succeeded. The oracle found 1,022,336 quote pairs. Of 6,473 chunk
  boundaries, 2,989 fell outside strings, 3,419 inside and 65 immediately
  after a pending escape. Each invocation compares 53,067,325 bytes,
  including the packed state and status of each chunk. This adds one
  distinct real input to the same two kernels.

The structural indexer identifies quoted spans and punctuation outside
strings. Grammar validation, decompression, allocation, loading, page
prefaulting and reference comparison are outside timing. The native
observer times the full call loop including output writes and state
transport. It checks every output byte and a trailing canary. Peak KiB
is the highest process VmHWM among measured invocations, sampled before
mapping the oracle. It includes all input mappings and prefaulted outputs.

Each cell below gives median milliseconds, P95 milliseconds and peak KiB.

| Arm | Histogram | JSON files | CI record |
| --- | ---: | ---: | ---: |
| Ordinary HIA | 2,227.524 / 2,350.306 / 133,912 | 729.858 / 862.461 / 50,460 | 1,574.475 / 1,696.247 / 105,428 |
| Compact HIA | 219.745 / 228.744 / 133,908 | 144.666 / 154.497 / 50,456 | 307.137 / 323.899 / 105,424 |
| Flow HIA | 89.984 / 100.765 / 133,908 | 95.622 / 148.200 / 50,456 | 206.698 / 328.826 / 105,424 |
| Tables HIA | 89.953 / 94.521 / 133,912 | 49.074 / 50.364 / 50,460 | 104.548 / 113.789 / 105,428 |
| Clang++ | 97.048 / 117.021 / 135,892 | 55.564 / 64.839 / 52,376 | 123.803 / 130.983 / 107,344 |
| Rust | 90.914 / 101.942 / 134,212 | 49.940 / 52.978 / 50,760 | 114.020 / 117.696 / 105,728 |

Relative to compact HIA in this trial, tables achieved median speedups
of **2.443×**, **2.948×** and **2.938×**, respectively. Ratios of tables
elapsed time to Rust were 0.989, 0.983 and 0.917. Against C++ they were
0.927, 0.883 and 0.844. Flow alone still took 1.915× and 1.813× Rust's
time on the two JSON inputs. The larger reduction there depends on the
guarded transition transformation.

For the histogram and the repository JSON workload the differences
between the tables and Rust medians were under 2%. Tables had lower
elapsed times than Rust in 22, 21 and 23 of the 24 respective rounds.
Individual rounds varied. One histogram observation took 1.481× the
Rust time for that round. These measurements support approximate
parity on the first two workloads within this experiment.

The system was a physical Intel Core i5-3230M running Linux x86-64.
The observer ran at niceness 15 on logical CPU 2. Frequency and other
system activity were uncontrolled. Each of the six arms ran in its own
process once per task per round. The 24 measured rounds followed one
warmup. Every arm occupied every position four times and each ordered
pair occurred consecutively four times. Task order rotated. P95 is the
23rd sorted time out of 24. All 432 measurements and 18 warmups were
retained. Both optimized libraries were rebuilt and compared byte for
byte after timing. The driver also rechecked loaded files, compiler inputs,
corpus files and all oracle hashes.

## What the compiler checked

Neither pass selects by name, workload hash or input contents.

* **Flow.** Branches can consume a final comparison directly when it has
  only that use. A backward edge can repeat a small pure comparison
  header, preserving incoming and outgoing parallel copies. Effective
  addresses fold scales 2, 4 and 8 only when every use is as a proved
  memory index. A single wrapping u64 update can become a memory ADD for
  an exact positive imm8 if the load and store use identical addresses,
  both ranges are established and no intervening effect or trap exists.
* **Counted loops in both profiles.** The header must compare an index
  against a buffer length. The body has one backedge carrying identical
  arguments except for a proved unit increment. Each other use of the
  index must be a proved byte access. The selected loop requires a free
  scratch register and no edge copies. The eight-copy path first checks
  `length >= 8` and `index < length - 7`. These predicates imply
  `index + 8 <= length` without wrapping. Eight iterations retain their
  original effect and trap order, with offsets 0 through 7. The scalar
  loop handles any remainder and short inputs. This trades code size
  for fewer loop branches. The entire histogram function has 88 static
  instructions compared with 81 in compact mode.
* **Tables.** A proved input-byte load and one u32 state can drive a
  small pure two-way branch whose paths rejoin. Other live arguments
  must pass through in their exact allocated locations. Both outputs
  must fit one byte each. Evaluation rejects unsupported operations,
  unknown dependencies, possible traps and effects. For each byte and
  state 0 through 3 the compiler evaluates the actual unsigned SSA
  operations with their original widths. A guarded lookup uses the
  row at `table + 8 * byte + 2 * state`. The row address depends only
  on the input byte until the final 16-bit load. States outside the
  enumerated set execute the original branch. Each table occupies
  2,048 bytes, with at most four per function. The offline audit derives
  the full transition digest independently. The histogram emits no
  table in either mode.

All four HIA arms retain the same borrowed-buffer contract. The caller
must supply live allocations and exclusive mutable access. The optimized
profiles reuse the ordinary ELF checks and no-replace publication. They
make no assertion of a general backend refinement proof or production
qualification. Timings describe this CPU and these inputs only.

## Correctness and replay

Each arm passed the same 1,068 semantic and ABI controls. For every arm
and kernel, corrupting a single payload byte and then the last return
byte produced the expected failure location, values and exit 71.
All 24 diagnostics are retained as negative controls.

The tests compare 6,860 instruction encodings with the GNU assembler,
including all supported indexed forms across 14 address registers,
scales and nonzero lane offsets. They change the transition constants
and compare the ordinary emitter against both profiles on 8,192
state and byte combinations. These include four states outside the
fast path. A different state machine exercises bitwise operations,
wrapping arithmetic and repeated transitions in and out of the guarded
state set against a separate Python model. The tests also check
overlapping bin updates within an unaligned
destination, wrapping arithmetic, skipped optimizations, rejected modes,
unsupported ABI requests and late publication failure. A separate
byte-transform program tests arbitrary starting positions and tails.
Deliberate checked-add traps at each of 19 positions must preserve exactly
the prefix written before the trap.

Run from the project root with the previous two experiments and their
pinned results present.

```sh
python3 -IB experiments/hia_leaf_stream/audit.py
python3 -IB experiments/hia_leaf_stream/test_evidence.py
python3 -B -m unittest discover -s tests -p test_hia_leaf_stream.py -v
```

For a native replay, use the recorded compiler tree with the three prior
leaf modules, the four new leaf modules and the three experiment
directories added. Supply a separate clean checkout at the pinned
commit as the input root. The driver requires the original machine
configuration, Python and native compiler versions, and binary identities.
Use a new external output directory. A fresh run has its own timing digest.

```sh
set -eu
root=/absolute/path/to/clean/Hepta-at-0833b58
work=$(mktemp -d)
export TMPDIR="$work"
nice -n 15 taskset -c 2 python3 -IB experiments/hia_leaf_stream/measure.py \
    --source "$root" --out "$work/results"
```

The explicit API accepts a verified primitive program and a new output
path. The mode must be `flow` or `tables`.

```python
from hepta.hia_leaf_stream import build_stream

receipt = build_stream(program, output, mode="tables",
                       foreign_buffer_exports=(("histogram", 1048576),
                                               ("json_marks", 1048576)))
```
