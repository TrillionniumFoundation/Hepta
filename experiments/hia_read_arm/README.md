# Direct AArch64 token counting on the Hepta corpus

**On one Android API 36 arm64-v8a phone the directly encoded HIA NEON
profile took 31.98 ms for 411 files. The C++ NEON control took 38.63
ms.** The paired ratio of elapsed times was 0.8279, a 17.2% reduction.
The scalar HIA profile lost all 36 warm blocks to scalar C++, with a
paired ratio of 1.2733. This comparison covers one HIA token counter,
one pinned corpus and one device.

## Physical measurement

The [first series](results/arm-411-1/) covers six distinct processes on
logical CPU 7 with a rotation from 0 through 5. Each process read the
same 50,109,325 bytes, ran six ABI guard cases per implementation,
timed a first sweep, checked 92,160 suffixes per implementation and
every file separately, and timed six more balanced blocks. All 252
measurements returned 16,664,705 tokens. A first sweep follows argument
checks and loading. It does not include the loader, transfer or gzip
costs.

| Implementation | Linked bytes | First wall ms | Warm wall ms | Warm thread ms | HIA NEON / peer, warm wall |
| --- | ---: | ---: | ---: | ---: | ---: |
| HIA NEON | 4,068 | 31.97 | 31.98 | 31.83 | 1.0000 |
| C++ NEON | 1,112 | 38.69 | 38.63 | 38.46 | 0.8279 |
| Rust SWAR | 1,652 | 40.51 | 40.50 | 40.29 | 0.7894 |
| C++ scalar | 516 | 77.00 | 76.98 | 76.56 | 0.4154 |
| Rust scalar | 552 | 95.25 | 95.25 | 94.71 | 0.3358 |
| HIA scalar | 6,492 | 98.12 | 98.00 | 97.45 | 0.3262 |

Times are medians of process medians. Ratios use paired times from
within each block before taking those medians. The [paired
analysis](results/paired.json) resamples the six processes with
replacement, enumerating all 46,656 draws. The central 95% bootstrap
interval for HIA NEON / C++ NEON was 0.8272–0.8283. HIA scalar / C++
scalar was 1.2729–1.2747. HIA scalar / Rust scalar was 1.0289 with HIA
losing 34 of 36 warm blocks. Each implementation's byte count is its
single linked symbol extent. Hardware, optimizer and workload variation
are outside those intervals. This experiment did not monitor thermal
state, clocks or power. The very first process took 39.94 ms for its
first HIA NEON sweep and 48.20 ms for C++ NEON. All six first sweeps
are retained.

The [build report](results/arm-411-1/build.json) records NDK r28b
28.1.13356709 from source.properties, Clang 19.0.0 and the Android 26
minimum target. The builder's default SDK path refers to a different NDK
revision. Use the recorded NDK via `--ndk` to reproduce that toolchain.
The builder ran off-device. The operator reported an ADB-connected
arm64-v8a phone on API 36, pre- and post-run SHA-256 checks of the image
and compressed corpus, and cleanup of the temporary device directory.
No serial number or SDK path appears in the saved reports. The phone
and transfer checks lack independent attestation.

[replay.py](replay.py) recomputes the summary from the six raw files,
checks their hashes and rotations, matches the input report and linked
image report, and reconciles the original four object bodies and the
C/C++ and Rust source hashes. The linked PIE itself is omitted. The
original off-device build checked that PIE, including four instruction
mutations. A new build can be checked directly using
[the Android instructions](android/README.md).

## What is being compared

The same [HIA source](../hia_read_leaf_length/masked.hepta) used for
the x86 length experiment assembles to Core v9 with SHA-256
`5186de13e14d4b2739cfd76e5e43c46281edfb2062926bd0c8488f865c26a79a`.
This run uses a fixed profile for every input length. It includes the
corrected `*` token and the overlapping last window. Counting tokens
does not check whether a program assembles, type-checks or verifies.

[generate.py](generate.py) extracts Hepta
`8476a26e6890ff57d5525af0154adc89d94c57b6` from local Git history and
assembles the source. [lower.py](lower.py) reruns the verifier, accepts
just that Core and ABI, allocates block-local registers and emits
directly through [A64 register encodings](isa.py) and the existing
Hepta ELF writer. The two standalone HIA objects have no code
relocations, imports, calls or stack frames. This opt-in experiment is
separate from the standard AArch64 program emitter, which lacks the
paired v9 read path at that revision.

* The scalar profile lowers the same two-word HIA Core operation by
  operation, including its SWAR expressions. The scalar C++ and Rust
  controls implement a simpler byte-at-a-time algorithm.
* [The NEON profile](neon.py) lowers two regions of that Core. It
  loads 16 bytes under an unsigned extent check, carries the previous
  word's identifier state, and accumulates clean windows using UADDLP,
  UADALP and ADDV. SHRN packs a stopped window into 16 nibbles. CNT
  counts the prefix and RBIT / CLZ locate the first stopped byte.
  The last window reloads bytes ending exactly at the loan boundary
  and masks previously consumed positions. Scalar code handles other
  cases.
* [C++](android/controls.cc) uses the same 16-byte predicates, NEON
  reductions, prefix count and overlap scheme, with its own scalar
  slow path. Clang used `-O3 -march=armv8-a` without LTO.
* The two Rust controls are scalar and eight-byte SWAR. Rust 1.95.0
  emitted optimized portable IR for generic little-endian x86-64.
  [rust_control.py](rust_control.py) reset target and data layout and
  used the same toolchain's LLVM 22 AArch64 backend to generate
  freestanding Android-targeted objects. It rejected x86 intrinsics,
  target features and inline assembly. This comparison leaves open how
  Rust's native Android frontend or a matched Rust NEON implementation
  would perform.

All counters use the same C ABI. x0 is a data pointer and x1 an unsigned
64-bit length. Length above 1 MiB returns `1 << 32`, empty returns
zero, null with nonempty length returns `2 << 32`, and unsigned address
wrap returns `3 << 32`, in that order. A malformed token yields
`0xffffffff`. The caller must supply an immutable readable contiguous
loan for every other nonempty input. Pointer arithmetic alone cannot
establish that premise.

## Correctness and scope

[verify.py](verify.py) freshly emits both HIA profiles and runs those
and the two compiler-generated AArch64 controls in Unicorn. It checks
unmapped guard pages at both ends of the read-only input region,
preserved x18–x29, d8–d15, SP and LR, and compares against a Python
regular-expression scanner and GCC x86-64 builds of both C++ controls.
Every real file ran at both ends of the region. Synthetic controls
alternate ends. The native NEON C++ reductions are covered by the phone
measurements.

| Replayed set | Inputs | Bytes | Invalid inputs | Tokens on valid inputs |
| --- | ---: | ---: | ---: | ---: |
| [Hepta](results/verified.json) | 411 | 50,109,325 | 0 | 16,664,705 |
| Prior controls | 120,562 | 25,113,551 | 98,617 | 1,670,822 |
| Suffix controls | 92,245 | 9,555,120 | 63,495 | 2,025,455 |
| [hepta-runtime](results/runtime.json) | 787 | 121,086,400 | 0 | 40,289,738 |

[cross_runtime.py](cross_runtime.py) checks revision
`307a80fbe5daf7090cdd1d656255973f863c90c6` against the earlier runtime
manifest. These files include duplicates and related historical
material. Three lexically valid files were outside the pinned Core
admission set. The runtime cohort supplies additional correctness
checks. All device timing uses the 411 historical Hepta files.

[evidence.py](evidence.py) decodes HIA text using LLVM 19, checks scalar
read-guard patterns and vector control-flow shapes, interprets decoded
NEON classifier operands over symbolic bytes, and compares against the
HIA Core expressions. All [19 local bit-vector queries](results/lemmas.json)
had a satisfiable premise and unsatisfiable disagreement. Combining
the entire accumulator into a single query initially timed out. The
final checks separate bounded lane arithmetic from the SWAR population
count. The reducer checks use explicit fixed instruction sequences and
mathematical models. They assume bounded subtotals and the stated
input invariant. These obligations leave the complete scalar CFG,
global reachability, A64 model, loader and hardware outside the proof.

[exercise.py](exercise.py) runs the command protocol using x86-64 test
entries with six separate symbols, three corrupt streams and one altered
measurement. Its [report](results/host.json) contains no phone timings.

## Local replay

Run from this directory on x86-64 Linux with Git, Python 3.12+, Unicorn
2.1.4, z3-solver 4.15.4, libLLVM-19.so, GCC and binutils. Set `PY` to
the selected Python executable, `RUSTC` to the Linux Rust 1.95.0
compiler with its shared LLVM and rust-lld, and `RUNTIME` to a local Git
repository containing the pinned hepta-runtime commit. The surrounding
Hepta checkout must include the earlier experiment directories and
historical revision. The commands below need no network access.

```bash
set -eo pipefail
"$PY" -I -B generate.py --rustc "$RUSTC"
"$PY" -I -B verify.py | cmp - results/verified.json
"$PY" -I -B evidence.py | cmp - results/lemmas.json
"$PY" -I -B cross_runtime.py --runtime "$RUNTIME" | cmp - results/runtime.json
"$PY" -I -B exercise.py --rustc "$RUSTC" | cmp - results/host.json
"$PY" -I -B replay.py | cmp - results/paired.json
"$PY" -I -B replay.py --root results/arm-411-2 | cmp - results/paired-table.json
work=$(mktemp -d)
"$PY" -I -B bundle.py --output "$work/android.zip"
"$PY" -I -B table_probe.py --runtime "$RUNTIME" --output "$work/table.zip" | cmp - results/table.json
```

The ZIP digest may depend on the local compression implementation.
The [object manifest](android/objects.json) has SHA-256
`00fe8d23e58ea1b27078698de769bdb538b913b598cb3b2e6c57e55a7a8cdde9`.
The Android folder is self-contained for NDK linking and corpus packing.

## Optional table classifier

[tables.py](tables.py) emits an alternate TBL / TBX classifier. Two
64-entry lookups use a 128-byte literal pool within the readable RX
symbol. The new profile requires readable executable text. The
classifier drops from 31 decoded instructions through the stop
predicate to 13. The symbol occupies 4,064 bytes including literals.
[table_probe.py](table_probe.py) checks all 512 combinations of byte
and previous identifier state, rejects a changed literal, and replays
the same 411 files, 787 runtime files and 212,807 controls in Unicorn.
[The separate kit](results/table.json) replaces the HIA scalar slot
with `hia_table` and keeps all five other symbols and the protocol.
The bundled analyzer still uses `hia_neon` in the numerator.

### Second phone series

The [second six-process series](results/arm-411-2/) used the same CPU,
inputs and NDK. The five retained implementations have identical
linked code hashes across the two builds. The candidate ran faster
than each of them in all 36 warm blocks. [Recomputed paired
ratios](results/paired-table.json) use **HIA table time in the
numerator** and each same-block peer in the denominator.

| Implementation | First wall ms | Warm wall ms | Warm thread ms | HIA table / peer | 95% bootstrap interval |
| --- | ---: | ---: | ---: | ---: | ---: |
| HIA table | 31.61 | 31.57 | 31.43 | 1.0000 | — |
| HIA NEON | 35.89 | 35.87 | 35.71 | 0.8802 | 0.8792–0.8805 |
| C++ NEON | 43.36 | 43.35 | 43.16 | 0.7282 | 0.7267–0.7287 |
| Rust SWAR | 45.47 | 45.47 | 45.24 | 0.6940 | 0.6925–0.6945 |
| C++ scalar | 86.49 | 86.38 | 85.96 | 0.3651 | 0.3645–0.3657 |
| Rust scalar | 107.19 | 107.36 | 106.71 | 0.2941 | 0.2934–0.2945 |

The table classifier reduced paired elapsed time by 12.0% versus HIA
NEON and 27.2% versus the earlier C++ NEON control. The C++ and Rust
controls retain their original classifiers. Equivalent table-based
implementations in those languages are unmeasured. Absolute timings
shifted across runs. The unchanged HIA NEON code moved from 31.98 ms
to 35.87 ms while its paired ratio to the unchanged C++ NEON code
moved from 0.8279 to 0.8271. Frequency and thermal changes are
plausible contributors. No cross-run speedup is inferred.

### Third phone series

The [third series](results/arm-411-3/) used the same checked 26,928-byte
test executable as the second. The six fresh processes started in reverse
rotation order, from 5 down to 0. The analyzer receives the six records
sorted by rotation. The host checked both file digests before and after
execution and confirmed removal of the temporary files and directory.

The [paired analysis](results/paired-reverse.json) puts HIA table time at
0.8793 of the HIA NEON control, 0.7281 of C++ NEON and 0.6937 of Rust SWAR.
The table version won all 36 warmed blocks against those peers. The
respective process-median wall times were 35.03, 39.85, 48.14 and 50.54 ms.
This replication still compares different classification algorithms.
Use the same script and frozen environment for the final series.

```sh
python -IB replay.py --root results/arm-411-3 | cmp - results/paired-reverse.json
```
