# Direct AArch64 source scans on Apple silicon and Android

A benchmark-only producer ran the same HIA v9 128-byte Core used in the
[x86-64 study](../hia_source_scan_plan/README.md). On an Apple M5, its
NEON specialization reduced median elapsed time **58.9–65.5%** relative
to direct scalar code for the **same Core**. Across two runs, it finished
within **1%** of the faster median of two matched Rust and C++ NEON
implementations in each workload. Individual rounds varied. There is no
consistent winner among the three explicit NEON implementations.

An Android arm64 device at API 36 produced all **816** expected results
over the same 102 chunks with identical function bytes. The Android run
checked correctness only.

## Scope and admission

The historical [input tree](https://github.com/TrillionniumFoundation/Hepta/commit/f94386a753e5812a18f73afab68d749010ac271d)
has a direct Linux AArch64 profile through v8 and narrower hosted macOS
and Android scalar profiles. The [original refusals](../hia_source_scan_plan/ivy_bridge/arm_profiles.json)
remain valid. No installed path, production emitter, machine-plan schema or
platform acceptance rule changes. There is no ordinary Linux arm64 machine
measurement here.

`a64.py` calls the repository assembler, serializes the checked Core again
and accepts only three exact Core SHA-256 identities. The admitted programs
are the published 8-byte and 64-byte word scans and the 128-byte expansion
from the x86-64 experiment. Every program contains both counters. The
producer has no fallback for another program. A change to either predicate,
control flow, load, bound or type requires fresh review. This is a fixed
workload specialization, with a Python host. General v9 AArch64 lowering
and self-hosting remain outside this experiment.

The scalar path translates the word block's operations to AArch64 register
instructions. It folds constant shifts and relative addresses, hoists
masks and reuses scratch registers after last use. The producer checks that
the loads cover every aligned offset within the chosen batch exactly once.
A remaining-byte test precedes every batch, and the tail reads only remaining
bytes. The caller must provide immutable readable memory for the duration
of a nonempty call. The 1 MiB extent, zero-length, null and pointer-wrap
checks use the original status codes. Every symbol starts with
`hia_<profile>_` to separate it from ordinary exports.

For the pinned 128-byte Core, the NEON path replaces the entire word
reduction with eight 16-byte comparisons. The reduction is justified by
the following properties of this exact program.

- For LF, XOR with ten makes a matching byte zero. Adding 127 to the
  low seven bits gives at most 254, so no carry enters a neighboring
  byte. The high bit of that sum OR the original XOR result is clear
  exactly for a zero byte. This gives the same predicate as CMEQ with ten.
- For UTF-8 starts, the high bit of the doubled word at each byte is
  that byte's bit six. The continuation predicate selects high bits
  `10`. Its complement is a signed byte greater than −65. CMGT therefore
  counts ASCII bytes and non-continuation high bytes. The corpus is
  validated UTF-8 before timing. This kernel does no UTF-8 validation.
- In Core, each of eight byte lanes adds at most sixteen ones per batch.
  Multiplication by repeated ones reduces them to at most 128. In NEON,
  subtracting a match mask of 255 from an unsigned byte increments it by
  one modulo 256. Eight independent accumulators flush at or before 255
  batches. A widened horizontal sum is at most 4,080 per accumulator. The
  entire 1 MiB call fits in u32.

Both paths emit instruction words directly into the existing Mach-O and
ELF object writers. There is no external assembler or C translation of
the HIA counters. The linker and observer are hosted. The compared text
covers all eight functions before and after the calls. This check does
not establish a general ABI or mapping-permissions proof.

## Measurements

The two inputs are all 403 HIA files (49,970,403 bytes) and all 3,429
Python, Markdown and JSON files (56,003,186 bytes). Streams, chunk sizes
and expected counts match the x86-64 study. Each time covers a complete
in-memory stream including the Python call loop and result collection.
Reading files, compiling, validating and comparing outputs are outside
the timed interval.

The M5 used macOS 26.6.2, Python 3.14.3, Apple Clang 21 and rustc 1.95.
Scheduling was left to macOS. Each fresh build had the same ten library
digests. Each task used a warmup per arm followed by 120 rounds in a
Williams design. Each arm occupied each position twelve times and each
ordered pair was adjacent twelve times. The two runs used the same order.
An initial eight-arm pilot prompted the addition of explicit C++ and Rust
NEON controls. The tables and receipts cover only the two final ten-arm
runs. All six controls used level 3 optimization. Both native and explicit
NEON variants also targeted the host CPU.

Median milliseconds per complete stream are shown below. HIA 8, 64 and
128 refer to scalar batch widths in bytes. The last three columns all
use eight NEON accumulators and a 255-batch limit.

| Run | Input | Count | HIA 8 | HIA 64 | HIA 128 | HIA NEON | C++ NEON | Rust NEON |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | HIA | LF | 3.5144 | 2.1297 | 1.9983 | 0.7086 | 0.7162 | 0.7141 |
| 1 | HIA | Starts | 3.2350 | 1.8320 | 1.7183 | 0.7056 | 0.7086 | 0.7067 |
| 1 | Other | LF | 3.9878 | 2.3830 | 2.2460 | 0.7895 | 0.7859 | 0.7900 |
| 1 | Other | Starts | 3.7439 | 2.0851 | 1.9594 | 0.7869 | 0.7893 | 0.7798 |
| 2 | HIA | LF | 3.5733 | 2.1172 | 1.9894 | 0.6854 | 0.6814 | 0.6851 |
| 2 | HIA | Starts | 3.2558 | 1.8320 | 1.7185 | 0.6837 | 0.6844 | 0.6827 |
| 2 | Other | LF | 3.9877 | 2.3849 | 2.2362 | 0.7854 | 0.7893 | 0.7861 |
| 2 | Other | Starts | 3.7944 | 2.1134 | 1.9492 | 0.7722 | 0.7666 | 0.7715 |

| Run | Input | Count | C++ | Rust | C++ native | Rust native |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 1 | HIA | LF | 2.7902 | 2.7869 | 2.8013 | 2.8005 |
| 1 | HIA | Starts | 2.7780 | 2.7810 | 2.7807 | 2.7832 |
| 1 | Other | LF | 3.1217 | 3.1287 | 3.1379 | 3.1282 |
| 1 | Other | Starts | 3.1904 | 3.1684 | 3.1574 | 3.1750 |
| 2 | HIA | LF | 2.7750 | 2.7783 | 2.7756 | 2.7779 |
| 2 | HIA | Starts | 2.7803 | 2.7749 | 2.7786 | 2.7756 |
| 2 | Other | LF | 3.1136 | 3.1128 | 3.1119 | 3.1130 |
| 2 | Other | Starts | 3.1404 | 3.1318 | 3.1314 | 3.1527 |

Across the 960 paired rounds, HIA NEON was faster than HIA 128 in 960,
explicit C++ NEON in 505, and explicit Rust NEON in 478. Each run checked
160 basic ABI and value calls, 98,945 additional buffers per arm, and
11,140 guarded and pointer-wrap calls. The guarded windows placed readable
bytes next to inaccessible pages, including at the 255-batch flush boundary.

## Reproduction

Run the following commands here with this benchmark and its sibling
`hia_source_scan_plan` present. Use a separate clean input checkout.
The offline audit validates retained observations. With `--source` the
audit also rebuilds the eight objects, checks twelve refusal cases and
recomputes Android answers from the checkout without executing native code.

```sh
set -eu
root=/absolute/path/to/Hepta-at-f94386a
python3 -IB audit.py
python3 -IB audit.py --source "$root"
```

On Apple silicon with Rust and Apple Clang installed, repeat the full
measurements with two separate output directories.

```sh
work=$(mktemp -d)
export TMPDIR="$work"
python3 -IB measure.py --source "$root" --out "$work/mac1"
python3 -IB measure.py --source "$root" --out "$work/mac2"
```

For Android use an already authorized arm64 target and the private
tool/device manifest from the original Android scalar qualifier. The
operator host needs the bound Clang, LLD and adb executables. The script
checks the unique transport and the boot/build binding. It places only the
observer and public corpus in a new private temporary device directory,
compares both device hashes before and after execution, and removes its
files and directory. The observer runs once under shell-v2, checks 160
boundary calls, reads chunks at varied alignments and returns all eight
counter results per chunk. The retained report omits device identifiers.

```sh
work=$(mktemp -d)
export TMPDIR="$work"
python3 -IB mobile.py --source "$root" \
    --tool-device-manifest /absolute/path/to/private-tools.json --out "$work/android"
```

There was no app, JNI or mobile timing test. The macOS results are specific
to these two reductions, this host and these toolchains.
