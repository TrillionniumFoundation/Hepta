# HIA source scans against Rust and C++

Two streaming operations count LF bytes and UTF-8 leading bytes in a frozen
Hepta tree. The second count equals the Unicode scalar count for these
individually validated UTF-8 files. It does not validate arbitrary input.
The HIA implementation uses the direct x86-64 emitter and its checked
borrowed-byte ABI. All three libraries expose the same two pointer/length
calls and return the same packed status and 32-bit count. The C linker
only links HIA's emitted ELF object.

## ASCII blocks on 9874cb6

[scan_ascii.hepta](scan_ascii.hepta) tests the high bits of eight little-endian
words before counting UTF-8 starts. An OR reduction leaves every high bit
clear exactly when all 64 bytes are ASCII. This lets the loop count 64 starts
at once. Otherwise the original word code processes that same block. The
scalar tail and the line feed function are unchanged. The extra probe can
cost time on dense non-ASCII input. Neither path validates UTF-8.

On Linux x86-64 (Ryzen AI Max+ 395, CPU 28), both builds read the same
115,056,271 bytes at `9874cb6a039f133e9d097cf693174d933ec14c7b`.
The two independent three-way runs used the protocol below and the same
Rust and C++ images. Each library passed 83,010 differential buffers.
The table gives median milliseconds per complete scan. Controls are from
the [ASCII run](9874cb6/ascii.json). The [batch run](9874cb6/batch.json)
retains its own controls. The two HIA builds were measured sequentially
on a shared machine, so their difference is descriptive.

| Corpus | Operation | HIA batch | HIA ASCII | Rust | C++ |
| --- | --- | ---: | ---: | ---: | ---: |
| 438 HIA files | LF | 16.433 | 16.498 | 3.941 | 3.954 |
| 438 HIA files | UTF-8 starts | 14.786 | 8.227 | 3.780 | 3.780 |
| 4,069 other files | LF | 19.357 | 19.498 | 4.472 | 4.489 |
| 4,069 other files | UTF-8 starts | 17.696 | 9.820 | 4.449 | 4.446 |

The median UTF-8 count took 44.4% and 44.5% less time than batch, and
2.18–2.21 times as long as the controls. For replay, use the commands
below with this commit as the source tree and commit argument, CPU 28,
and variants `scan_ascii scan_batch`. Keep a writable temporary directory
on a filesystem with sufficient quota. Use the two HIA libraries and the
ASCII run's two controls as inputs to `verify.py`.

## Earlier measured run

The benchmark used commit `e8e4620c38ddad64a57a8fc54aed027fb85b82b7`
with 4,515 tracked files. Its two non-overlapping input sets contain
399 HIA files (49,928,910 bytes) and 3,414 Python, Markdown and JSON files
(55,887,470 bytes). The source tree is checked against Git before and after
each run. The external benchmark files and loaded library files have
separate hashes. Inputs concatenate original bytes in path order without
padding, then split at 1 MiB to respect the ABI limit.

On one AMD Ryzen AI Max+ 395 host the process was pinned to logical CPU 30
under Linux x86-64. The comparison used rustc 1.99.1 at opt-level 3 and
Clang++ 20.1.8 at -O3. For each corpus and operation the driver warmed
each implementation once, then used 102 measured rounds with each of
the six possible orders appearing 17 times. Every measured scan checks
every chunk against a Python oracle outside the timer. The full-stream
counts are also checked against bytes.count and Python UTF-8 decoding.
Times include iteration, ctypes calls, native execution and return-value
collection. They exclude disk I/O, build, validation and process startup.

Median elapsed milliseconds per complete scan follow. The Rust and C++
columns are the interleaved controls in the batch run. Each HIA variant
was measured in its own three-way run. The baseline library hashes remained
identical between runs. Times can vary with scheduling and clock frequency.

| Corpus | Count | HIA byte | HIA word | HIA batch | Rust | C++ |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| HIA | LF | 153.086 | 30.647 | 14.906 | 3.425 | 3.427 |
| HIA | UTF-8 starts | 151.862 | 28.464 | 13.429 | 3.390 | 3.384 |
| Other | LF | 165.782 | 34.279 | 16.642 | 3.806 | 3.812 |
| Other | UTF-8 starts | 170.248 | 31.912 | 15.005 | 3.795 | 3.793 |

The byte-to-batch median speedup ranged from 9.96× to 11.35×.
The batch version still took 3.95× to 4.37× the Rust or C++ median.
These measurements cover two in-memory source scans on one host.
Compiler throughput, application startup, server latency, and broader
release parity remain unmeasured here. Each JSON file preserves every
sample in nanoseconds, order, p95 and p99 (nearest rank), versions, input
identities and emitted library hashes.

## HIA implementations

`scan.hepta` checks one byte per iteration. The v9 program
`scan_word.hepta` uses little-endian checked loads. For LF it XORs each
byte with 10 and detects zero lanes. Adding 127 to seven masked bits
cannot overflow a byte. OR with the original byte detects a nonzero
eighth bit too. For UTF-8 starts it rejects the binary prefix 10. Doubling
the word moves bit 6 to bit 7 in each lane, and carries from lower lanes
only affect bit 0. The resulting flags shift to the low bit of each byte.
Multiplication by repeated 0x01 reduces all eight flags to the high byte.

`scan_batch.hepta` reduces eight words together. Each byte lane accumulates
at most eight flags and the entire sum is at most 64, so reduction cannot
carry between bytes. Each batch requires 64 remaining bytes. Both v9
versions process the tail with byte loads. The extra differential run
checked 83,010 buffers per library for all three HIA variants and both
controls. It covers every byte value at every position in a batch, all
ordered byte pairs, short lengths and lengths near the ABI limit.

## Reproduce

Run from this directory with Python 3.14, Rust, Clang++ 20 and a separate
clean checkout of the recorded commit. Choose a logical CPU in the
machine's allowed set. The driver accepts an absolute output directory
that does not yet exist. Use a new directory for every variant.

```sh
set -eu
source_tree=/absolute/path/to/Hepta-at-e8e4620
cpu=30
scratch=$(mktemp -d)
for variant in scan scan_word scan_batch
do
  mkdir "$scratch/$variant"
  cp run.py scan.rs scan.cpp "$scratch/$variant/"
  cp "$variant.hepta" "$scratch/$variant/scan.hepta"
  python3 -IB "$scratch/$variant/run.py" --source "$source_tree" \
    --commit e8e4620c38ddad64a57a8fc54aed027fb85b82b7 \
    --out "$scratch/$variant/results" --cpp clang++-20 --cpu "$cpu"
done
python3 -IB verify.py "$scratch"/*/results/hia.so \
  "$scratch/scan_batch/results/cpp.so" "$scratch/scan_batch/results/rust.so"
```

Run `python3 -IB audit.py` here to check source identities, recorded digests,
all sample counts, balanced permutations, matched controls and recomputed
quantiles without executing any shared library. The audit verifies internal
consistency. It cannot authenticate the original host or reproduce timing.
