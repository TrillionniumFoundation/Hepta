# Direct x86-64 SIMD for the two verified source scans

The AMD Ryzen AI Max+ 395 ran the verified 128-byte Core fastest with
AVX2 across all four tasks. Its median elapsed time fell **87.1–88.6%**
against the scalar v5 plan and **16.7–17.9%** against the faster of
the original CPU-specific Rust and C++ loops. With explicit Rust and C++
SIMD added, HIA AVX2 took **1.2–1.6% longer** than the fastest control for
LF and **2.5–2.9% less time** for UTF-8 starts. AVX-512BW with POPCNT
was slower than AVX2 on this CPU.

On the Intel Core i5-3230M, HIA SSE2 reduced median time **89.1–90.2%**
against the same scalar plan and **55.9–56.3%** against the faster original
CPU-specific control. It took **0.2–0.7% longer** than the faster explicit
SSE2 control. Both selected HIA paths beat their own scalar baseline
in all 448 paired rounds on each host. Differences of a few percent on
these two machines do not establish a general language ranking.

For context, compare the four AMD tasks with the two corresponding
[Apple M5 runs](../hia_source_scan_arm64/README.md) on the same inputs.
The AMD scalar v5 medians were 10.93–12.59 times the M5 NEON medians.
AMD AVX2 narrowed those ratios to 1.37–1.45. Both studies time a Python
chunk loop. Their hardware, operating system, scheduling and comparison
sets differ. The [Android study](../hia_source_scan_android/README.md)
uses a native C timing loop and is excluded from these ratios.

## What is admitted

The only admitted input is the 128-byte [v9 program](../hia_source_scan_plan/scan128.hepta)
with canonical Core SHA-256
`96e0730b59e2e723391375612c793130c2671fd7738dcdc77a37afe2e30a5dfd`.
This is also the Core used by the scalar v5, Apple silicon and Android
experiments. This benchmark-only emitter supplies three specialized
instruction selections. No ordinary compiler path, default choice,
production ABI or release rule changes. Other programs are rejected.

The repository's existing `hepta.hia_byte_sum.byte_sum_plans` recognizes
a pure forward wrapping byte-sum loop for the LLVM SSE2 path. Applied to
each of these two checked functions, it returns an empty plan. These
functions count predicates over checked 64-bit loads. The existing matcher
is unchanged.

The Python host uses the repository assembler and x86-64 ELF writer
from [f94386a](https://github.com/TrillionniumFoundation/Hepta/commit/f94386a753e5812a18f73afab68d749010ac271d).
It emits instruction bytes and resolves the local branches directly.
The C linker links the resulting object. The driver calls the two
namespaced symbols of each supported object and checks the complete
loaded function bytes before and after the run.

The pinned Core counts LF bytes and non-continuation bytes in prevalidated
UTF-8. The same [byte identities](../hia_source_scan_arm64/README.md)
justify these replacements. Each full batch covers sixteen consecutive
eight-byte word loads. All factored vector loads stay inside that extent.
A byte loop handles the remainder. Every call uses the original 1 MiB
borrowed-buffer limit, null and address-wrap checks and packed status
values. The caller owns an immutable readable input for the entire call.

- SSE2 uses eight unaligned 16-byte loads. Four byte accumulators each
  receive two comparisons per iteration. Flushing after at most 127
  iterations keeps the maximum lane total at 254.
- AVX2 combines a comparison and memory operand for each 32-byte slice.
  Each of four accumulators receives one comparison per iteration, with
  a 255-iteration maximum. A signed byte below −64 is a continuation,
  so the second kernel starts with the length and subtracts matching
  continuations in both its full batches and its tail.
- Both packed variants subtract comparison masks to increment byte
  counts. PSADBW against zero and packed additions reduce them without
  byte overflow. AVX-512BW instead creates two masks from 64-byte
  comparisons and counts their bits with POPCNT. The entire sum fits
  in u32. Both wider profiles clear the upper vector state on exit
  from the vector loop.

The benchmark pins itself to one allowed logical CPU before probing the
intersection of Linux CPU flags and the baseline C compiler's runtime
feature checks. It runs SSE2 on both machines. AVX2 needs its own check.
The widest profile additionally requires AVX-512F, AVX-512BW and POPCNT.
This selection is local to the runner. An externally copied object has
no automatic fallback. The Intel host did not execute AVX2 or AVX-512.

## Measurements

Each cell below is the median milliseconds for one complete in-memory
stream. The two streams contain exactly 403 HIA files (49,970,403 bytes)
and 3,429 Python, Markdown and JSON files (56,003,186 bytes). The timing
includes iteration, native calls and result collection. Builds, input
reads and oracle comparisons occur outside the timed region. Every
chunk was checked on every scan. Both machines used the same input
digests, the same two operations and identical SSE2 object bytes.

### AMD Ryzen AI Max+ 395

| Input | Count | v5 | SSE2 | AVX2 | AVX-512BW | Rust native | C++ native | Rust AVX2 | C++ AVX2 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| HIA | LF | 8.6268 | 1.1330 | 0.9871 | 1.0947 | 1.1941 | 1.1971 | 0.9720 | 0.9747 |
| HIA | Starts | 7.7140 | 1.1212 | 0.9675 | 1.0841 | 1.1832 | 1.1787 | 0.9969 | 0.9977 |
| Other | LF | 9.6513 | 1.2885 | 1.1206 | 1.2379 | 1.3500 | 1.3487 | 1.1073 | 1.1179 |
| Other | Starts | 8.6338 | 1.2795 | 1.1165 | 1.2335 | 1.3451 | 1.3407 | 1.1452 | 1.1477 |

### Intel Core i5-3230M

| Input | Count | v5 | SSE2 | Rust native | C++ native | Rust SSE2 | C++ SSE2 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| HIA | LF | 32.9434 | 3.2163 | 7.3020 | 7.2979 | 3.1999 | 3.1941 |
| HIA | Starts | 29.8729 | 3.2023 | 7.3073 | 12.1185 | 3.1962 | 3.1932 |
| Other | LF | 36.8894 | 3.6267 | 8.2949 | 8.2989 | 3.6156 | 3.6170 |
| Other | Starts | 33.4407 | 3.6289 | 8.2914 | 13.6511 | 3.6258 | 3.6211 |

### Controls and scope

Both studies retained the original generic and host-specific level 3
Rust and C++ controls. Their library hashes and the scalar v5 library
hash matched the earlier studies on each respective machine. Additional
Rust and C++ intrinsic implementations target the same individual ISA
profiles, batch widths and accumulator limits as HIA. The AVX2 controls
count starts directly. HIA uses the equivalent complement predicate.
Each arm received one warmup and 112 measured rounds per task. Within
a task, all positions and ordered adjacent pairs occurred equally often.
The AMD schedule had 14 arms and the Intel schedule had eight.

Each arm passed the original 16 ABI and value calls, 98,945 additional
buffers and 1,226 guard and pointer-wrap calls. Guarded buffers used
read-only pages with inaccessible neighbors and lengths on both sides
of the flush thresholds. The tests observe finite cases. They do not
constitute an ISA proof. A pilot with separate AVX2 loads and compares
informed the final memory-operand selection. The table and retained
timings cover the final emitter.

## Reproduction

The retained receipts bind the historical `hia_source_scan_plan/run_plan.py`
bytes from commit `59f7aaf19325b1abb0c481e0cf22e9cc4bdcc185` (SHA-256
`5b8522f5ef153fc3bae8c333e9ceb613b939ecce154a806ff989ff2c97eb38bf`).
The later current-source command-line extension changes that driver, so running
this audit directly beside the newer driver correctly refuses with
`producer and controls`. Keep the original receipt and source pins unchanged.

From this directory, export both committed studies into an isolated directory
and restore only that exact historical driver. The sibling plan study and its
`ivy_bridge` replication must stay together. These commands recompute the
retained sample summaries, command and binary matches, CPU selections and
schedules without compiling or executing native objects:

```sh
set -eu
repo=$(git rev-parse --show-toplevel)
audit_dir=$(mktemp -d)
git -C "$repo" archive HEAD -- benchmarks/hia_source_scan_plan \
  benchmarks/hia_source_scan_x86_simd > "$audit_dir/studies.tar"
tar -xf "$audit_dir/studies.tar" -C "$audit_dir"
git -C "$repo" show \
  59f7aaf19325b1abb0c481e0cf22e9cc4bdcc185:benchmarks/hia_source_scan_plan/run_plan.py \
  > "$audit_dir/benchmarks/hia_source_scan_plan/run_plan.py"
python3 -IB "$audit_dir/benchmarks/hia_source_scan_x86_simd/audit.py"
```

This verifies historical observations, not the performance of the current
checkout. With a separate clean input checkout at the original `f94386a` source,
the same isolated audit can also rebuild the three ELF objects and check
altered-Core refusals without executing those objects:

```sh
root=/absolute/path/to/Hepta-at-f94386a
python3 -IB "$audit_dir/benchmarks/hia_source_scan_x86_simd/audit.py" --source "$root"
```

For a fresh Linux x86-64 run select an available CPU and compiler. The
AMD Ryzen AI Max+ 395 run used CPU 30, Python 3.14.4, Clang++ 20.1.8 and
rustc 1.99.1. The Intel Core i5-3230M used CPU 2, Python 3.12.3, Clang++
18.1.3 and rustc 1.98.0. Each uses its system C compiler for the probe and
link step. Host scheduling and compiler versions can affect the results.

```sh
set -eu
work=$(mktemp -d)
export TMPDIR="$work"
python3 -IB "$audit_dir/benchmarks/hia_source_scan_x86_simd/run.py" \
  --source "$root" --cpu 30 --cpp clang++-20 --out "$work/run"
```
