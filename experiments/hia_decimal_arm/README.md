# AArch64 unsigned decimal conversion from HIA Core

This is a closed experiment. It changes no production ABI, optimizer,
verifier, tool service or installation. It measures a conversion stage
downstream of lexical analysis. It does not time parsing an entire
assembly program, resolving a constant's type or assembling the result.

## Work performed

The 411 tracked .hepta sources at
8476a26e6890ff57d5525af0154adc89d94c57b6 contain 50,109,325 bytes and
16,664,705 tokens under the corrected bootstrap lexer. The independent
Python oracle takes **every** kind-2 token, exhausting the full grammar
including quoted strings, escapes, identifiers containing digits and
punctuation. A second scalar C scanner constructs those same ranges once
on the phone before conversion. Neither precomputes numeric answers
for a measured entry.

There are 389,270 spans covering 1,488,384 digit bytes, across 404
nonempty files with at most 3,992 spans per file. Seven files still
enter the ABI with zero rows. In 389,259 cases the two preceding
tokens were the quoted key "value" and a colon. Nine other tokens
immediately followed a minus sign. Signs are separate tokens and the
helper is unsigned. These are lexical candidates, with no assertion
that every one represents a well-typed immediate. All 389,270 digit
sequences converted successfully. The inventory includes 8,158
twenty-digit sequences and 241,539 sequences of one or two digits.
The workload is strongly shaped by generated HIA text.

manifest.py extracts the exact ascii_digit, write_u32, write_u64 and
unsigned_decimal definitions from examples/hia_bootstrap/components.hepta
at 93bea8ccc50e7114404e6299920811e754cd39bd. It appends the new
batch.hepta.inc and submits this complete v8 source to the stock assembler
and verifier from the original inventory revision. The resulting Core
SHA-256 is fd24e29bca2bc8adacd27831b52f2cd0c0e6382c873136a266ce7e40931396a6.
The isolated batch interface is new. The scalar conversion algorithm
and original four helper bodies remain intact.

Three pairs of pointer and u64 byte-length arguments are passed in
AAPCS64 x0 through x5. Source and packed little-endian u32 begin/end
pairs are read loans. The output is a mutable loan of little-endian
12-byte records, each a u32 success flag followed by a u64 value.
The same 1 MiB maximum applies separately to each loan. Empty,
reversed and out-of-range spans, nondigits, multi-byte leading zeros
and u64 overflow yield a zeroed record. Valid zero yields (1,0).
Numeric extent, null, address-overflow and conflicting mutable overlap
errors return ABI codes 1 to 4 in the upper 32 bits of x0. The lower
u32 holds the count on success, UINT32_MAX for malformed index size
or UINT32_MAX-1 for a short output. Both admission errors leave the
output untouched. Live allocations of the advertised sizes remain a
caller precondition. Unsigned arithmetic and the little-endian
64-bit platform assumptions apply to every implementation.

## Six paths in one PIE

* hia_stock uses the official direct A64 byte ABI, original helper
  calls, checks and full 9,260-byte linked body. The isolated packaging
  supplies a single branch to the original wrapper and a local terminal
  BRK for abort. Dynamic tests never take the trap.
* hia_decimal is an explicit new direct encoder limited to the verified
  digest and ABI above. It classifies all 256 possible bytes against the
  Core VM. It folds the helper calls into a stackless 480-byte leaf,
  reads two offsets with LDP and stores exactly 4+8 bytes per row.
  It rejects lengths outside 1 through 20. From a nonzero first digit
  a 21-digit integer would be at least 10^20. Up to 19 decimal digits
  cannot overflow u64. On the twentieth digit the original cutoff
  1844674407370955161 with final digit at most 5 is required.
* cpp_decimal and rust_decimal use this same length strategy with
  ordinary optimized source. cpp_checked and rust_checked keep a
  per-digit threshold guard. Each version handles bounds and invalid
  input before relying on the loaded bytes. C++ uses Android NDK
  Clang 19 with -O3 -march=armv8-a. The initial Rust 1.95.0 frontend
  targets generic little-endian x86-64 with portable scalar IR. The
  matching Rust LLVM 22.1 emits freestanding Arm code with reserved
  x18. This is a Rust IR control. Native Android rustc frontend
  performance remains unmeasured.

The linked image from both runs has SHA-256
0b1d5bffaaeb909bb8ac40c424d58965f2290ded20d441d1a43cc722f4a39b88
and 34,080 bytes. Its build metadata reports r28b (28.1.13356709).
linked.py reads the recorded image only as data, checks its symbols
and executable mappings, and verifies all direct branch targets and
the original body. Both matched compiler bodies have 21 static byte
loads and an unrolled 20-digit path. There are distinct input-dependent
conversion and result store instructions in all six symbols. No
executable is retained with the experiment.

## Observation on one physical Android arm64-v8a API 36 device

Both series used the same PIE and stream, one process per rotation on
CPU 7. The first series ran in ascending order and the second descending.
Each process recorded a first pass for each symbol, then checked
all per-file output bytes with a separate 128-bit reference, 20 ABI
and admission cases, 16,904 conversion controls and short targets for
all 404 nonempty batches. Six balanced warmed blocks followed. Every
pass executes 411 calls and writes 4,671,240 bytes to reused workspace.
The measurements include each conversion call and stores. They exclude
the subsequent consumer of those rows, the outer lexer and the input
stream. The first observation is process-local and shares page and
cache state with previous operations.

| Path | First series first ms | Reverse first ms | First series warm ms | Reverse warm ms |
|---|---:|---:|---:|---:|
| hia_decimal | 3.628 | 3.606 | 3.464 | 3.445 |
| cpp_decimal | 4.126 | 4.099 | 3.929 | 3.882 |
| rust_decimal | 4.282 | 4.195 | 4.057 | 4.021 |
| hia_stock | 157.454 | 157.271 | 157.030 | 156.992 |
| cpp_checked | 4.580 | 4.604 | 4.443 | 4.424 |
| rust_checked | 4.849 | 4.764 | 4.452 | 4.422 |

Medians of within-process block medians use monotonic wall time.
Paired ratios divide within a block before either median. The intervals
below resample the six process medians with replacement over all
46,656 ordered draws. They are descriptive, conditional on these
processes, the device, scheduler and frequency conditions. They do
not model between-device variance or provide a universal speed ranking.

| hia_decimal divided by | Ascending warm ratio [95%] | Reverse warm ratio [95%] | Blocks slower in each series |
|---|---:|---:|---:|
| cpp_decimal | 0.883 [0.873, 0.890] | 0.883 [0.874, 0.896] | 7/36 |
| rust_decimal | 0.860 [0.851, 0.878] | 0.861 [0.833, 0.878] | 7/36 |
| cpp_checked | 0.778 [0.770, 0.801] | 0.775 [0.769, 0.786] | 6/36 |
| rust_checked | 0.761 [0.756, 0.770] | 0.766 [0.754, 0.786] | 7/36 |
| hia_stock | 0.02207 [0.02174, 0.02262] | 0.02195 [0.02163, 0.02248] | 0/36 |

The same phone spent median 331.34 / 324.57 ms reading and checking
the streamed input including pipe waits. Independent span preparation
cost 121.17 / 120.74 ms. A sub-millisecond advantage over the matched
compiler controls has limited end-to-end impact if extraction must be
repeated. The optimized profile is a manually selected specialization.
The official backend took around 35 times the duration of the two
ordinary checked compiler controls and 45.33 / 45.57 times that of the
specialized path. The distribution by block, process, wall and thread
time remains in results. No CPU-frequency claim follows from affinity.

## Accounting for the difference

trace.py uses Unicorn 2.1.4 hooks on the locally reproduced HIA fixtures
only. It checks exact byte multiplicities at every address of all three
mapped regions independently for each of the 411 calls. Both entries
read each of 3,114,160 index bytes and write each output byte exactly
once. The official helper reads each first digit again after its leading
zero check. All remaining digits are read once by both. The optimized
body accesses every digit once, with no reads of neighboring nondigits.
Every output byte and return count is checked against the Python oracle.
There are no early rejections on the measured corpus.

| Whole-corpus guest events | hia_stock | hia_decimal |
|---|---:|---:|
| Instructions from executed blocks | 1,051,570,620 | 16,260,743 |
| BL calls | 3,435,145 | 0 |
| Source bytes read | 1,877,654 | 1,488,384 |
| Stack bytes read | 1,905,208,800 | 0 |
| Stack bytes written | 1,500,132,600 | 0 |
| Output bytes written | 4,671,240 | 4,671,240 |

The BL count includes one call per wrapper, five helper calls per
conversion, and a nested digit test for each input digit. The stock
path stages block arguments through stack slots, keeps SSA values
in memory, recomputes frame addresses, and writes the result one byte
at a time. These dynamic guest counts explain substantial work that
a specialization can omit. Stack traffic denotes architectural
accesses, with no inference about DRAM traffic, cache misses or phone
hardware performance counters. A 64.67-fold instruction-count ratio
is not an estimate of a cycle ratio.

## Checks, limits and reproduction

validate.py compares five native x86-64 host entries and four A64
Unicorn fixtures against the oracle, with 26 ABI controls per peer,
16,982 generated numbers, nonordered indices, invalid pointers for
rejection paths, canaries, unaligned targets and maximal batches.
The A64 guests see read-only input mappings, guard pages and preserved
register sentinels. The x86 host protocol test substitutes official
x86 code for both HIA entries and retains no comparative timing.

obligations.py interprets the LLVM 19 disassembly of the actual
specialized body under a small independent integer and memory-event
model. Seven cutpoint obligations cover all 120 instruction positions.
Six more address arithmetic, the little-endian offset reconstruction,
the decimal prefix bounds, overflow and progress. Every local premise
is satisfiable and every modeled disagreement is unsatisfiable in
Z3 4.15.4. Five altered decoded operations yield satisfiable differences.
These are local lemmas against a hand-written specification. They do
not independently verify the decoder, prove the complete Core
transformation, certify the Android loader or protect against invalid
host allocations. Input hashes bind the measured records without
independently authenticating the phone.

Run inside this directory with a full local Git history including both
pinned revisions, Python 3.12, Unicorn 2.1.4 with C headers, Z3 4.15.4,
libLLVM-19, GCC and a Linux x86-64 Rust 1.95.0 toolchain including
rust-lld and its shared LLVM. Use an empty temporary directory.

```sh
work=$(mktemp -d)
rustc=$(command -v rustc)
python3 -I -B validate.py --rustc "$rustc" --write "$work/objects.json" > "$work/verified.json"
python3 -I -B host.py --rustc "$rustc" > "$work/host.json"
python3 -I -B kit.py --objects "$work/objects.json" --output "$work/android.zip" > "$work/kit.json"
python3 -I -B obligations.py --objects "$work/objects.json" > "$work/obligations.json"
python3 -I -B trace.py --objects "$work/objects.json" > "$work/trace.json"
for i in 1 2; do
  python3 -I -B replay.py --objects "$work/objects.json" --root "results/decimal-411-$i" > "$work/replay-$i.json"
done
for name in verified host kit obligations trace replay-1 replay-2; do
  cmp "$work/$name.json" "results/$name.json"
done
```

The generated archive contains Android build, input packing, analysis
and temporary execution instructions. Other zlib versions may compress
the archive differently, so compare per-file hashes separately when
necessary. For the optional external image check run
`python3 -I -B linked.py --image /path/to/probe` with the identical PIE.
