# Matched NEON table controls for the HIA token counter

The [earlier Android comparison](../hia_read_arm/README.md) used
an arithmetic NEON classifier for C++ and eight-byte SWAR for Rust.
This follow-up gives both controls the two-lookup classifier and the
overlapping suffix strategy used by the HIA table profile. The code,
inputs and interfaces of the two direct HIA entries are unchanged.

## Compared algorithms

Each table implementation classifies 16 unsigned input bytes with
TBL and TBX. The low and high tables cover ASCII bytes 0–63 and
64–127. A byte outside that range receives the stop class. Three
bits distinguish a token head, an identifier character and a blank.
The previous identifier bit crosses window boundaries. Clean windows
use pairwise population counts and a running four-lane sum. A stopped
window packs nibbles, counts the prefix and resumes at the first slow
byte. The overlapping final load ends at the end of the loan and
ignores consumed lanes. Each implementation keeps its own scalar path.

* The HIA inputs are the frozen direct `hia_table` and `hia_neon`
  symbols, checked against the earlier HIA source, Core and objects.
* [cpp_table.cc](cpp_table.cc) implements the new classifier with
  Arm intrinsics. Clang compiles this translation unit and the earlier
  C++ NEON control separately at `-O3 -march=armv8-a`. An additional
  untimed `cpp_scalar` checks the 92,160 suffix controls. The first NDK
  build attempt rejected statement-expression intrinsics in C++ member
  initializers. Moving the two loads into the constructor body resolved
  that compatibility issue.
* [rust_table.rs](rust_table.rs) implements the tables, scanner,
  cursor, reductions, overlap policy, scalar fallback and ABI. Host
  tests use portable Rust lane operations. The AArch64 control uses
  [LLVM adapters](adapters.ll) for 12 primitive vector operations.
  They have no control flow and are inlined. The retained Rust SWAR
  control uses its original object.

The Rust comparison has a specific toolchain limitation. Rust 1.95
on this Linux workstation has the x86-64 standard library only.
The frontend uses a transparent vector storage type so LLVM sees
`<2 x i64>` carriers. The [cross-build](a64rust.py) rejects x86
intrinsics, inline assembly and host-specific target features in the
generated IR. It sets the AArch64 Android target and data layout,
links the intrinsic adapters, verifies and runs LLVM 22's O3 pipeline
and emits position-independent code with x18 reserved. The first
experimental scalar `u128` carrier caused repeated transfers between
vector and integer registers. The measured vector carrier removes
those transfers in the classifier.

The compiler-generated Rust table body has 279 instructions, including
TBL, TBX, EXT, SHRN, UADDLP, UADALP, ADDV, CNT, RBIT and CLZ. Rust's LLD
resolves six PC-relative constant references using [counter.ld](counter.ld).
The single ELF symbol includes the code, four bytes of alignment and
96 bytes of constants, totaling 1,216 bytes. The Hepta ELF writer
packages those already linked bytes without rewriting instructions.
This is a Rust plus LLVM-intrinsic control. A native Android Rust
frontend and standard Arm Rust intrinsics remain unmeasured.

## Local checks

[controls.py](controls.py) verifies the Rust table AArch64 image under
Unicorn alongside native x86-64 builds of the C++ and Rust table
implementations. The [control record](results/controls.json) checks
all 411 historical Hepta sources, 787 runtime sources and 212,807
synthetic records against the independent scanner. It reuses the
previous inventory, invalid-byte suite, input/output digests, extent
checks, ABI canaries and left/right placements. All 162,112 invalid
synthetic inputs were rejected. Repeated and related inputs are
retained. These are correctness replays.

[exercise.py](exercise.py) checks the six-slot C runner, host
implementations, message order, three malformed streams and a changed
result. Its HIA slots use separate x86-64 test entries. The
[host record](results/host.json) contains no device timings.
The real table instructions execute in the Android package.

## Reproduction

Use the Linux prerequisites and pinned Git histories from
[the AArch64 baseline](../hia_read_arm/README.md#local-replay).
The shared libraries from Rust 1.95.0, rust-lld and libLLVM-19.so
are required. Set `PY`, `RUSTC` and `RUNTIME` to the Python interpreter,
Rust compiler and hepta-runtime history respectively. Run from this
directory. The original Android fixture directory must be present.

```bash
set -eo pipefail
work=$(mktemp -d)
"$PY" -I -B controls.py --rustc "$RUSTC" --runtime "$RUNTIME" --output "$work/objects.json" | cmp - results/controls.json
"$PY" -I -B kit.py --objects "$work/objects.json" --output "$work/matched.zip" | cmp - results/kit.json
"$PY" -I -B exercise.py --objects "$work/objects.json" --rustc "$RUSTC" | cmp - results/host.json
```

[kit.py](kit.py) derives the six-entry Android package from the
frozen baseline scripts and the regenerated four-object manifest.
The [file inventory](results/kit.json) records each uncompressed
part. The ZIP digest can vary with the compression library. The
measured second build package was 54,106 bytes with SHA-256
`2cc10efb28e373ea78510c2a0dba759f9d345464692fffd20a59a00c6e5da2c7`.

The generated package contains its own Android instructions. Building
and packing use the same commands as in the earlier series. Run all
six rotations on a single authorized phone and retain the JSON outputs
before comparing times. The analyzer now uses **hia_table** as the
numerator. The elapsed-time ratio is computed inside each block, then
aggregated by the median within each process and the median of the six
processes. Resampling with replacement over the six processes gives
46,656 possible medians. The central 95% of these describe variation
within this device series. They do not estimate between-device variation.

## Measured phone comparisons

The [fourth series](results/arm-411-4/) used the original physical
Android API 36 arm64-v8a phone, logical CPU 7 and NDK r28b. The
[paired results](results/paired-4.json) cover six processes with
rotations 0–5, each with a first sweep and six warmed blocks. Every
sweep counts 16,664,705 tokens in 411 checksummed files occupying
50,109,325 bytes. Loading the stream, per-file checks and suffix
controls are outside measured time.

| Implementation | First wall ms | Warm wall ms | Warm thread ms | HIA table / peer, warm wall | Bootstrap 95% |
| --- | ---: | ---: | ---: | ---: | ---: |
| HIA table | 35.01 | 35.00 | 34.84 | 1.0000 | — |
| HIA NEON | 39.87 | 39.80 | 39.62 | 0.8794 | 0.8783–0.8799 |
| C++ table | 42.65 | 42.57 | 42.39 | 0.8222 | 0.8216–0.8229 |
| Rust table | 43.65 | 43.58 | 43.39 | 0.8029 | 0.8019–0.8036 |
| C++ NEON | 48.12 | 48.07 | 47.84 | 0.7279 | 0.7272–0.7287 |
| Rust SWAR | 51.04 | 50.99 | 50.60 | 0.6865 | 0.6861–0.6891 |

HIA table finished ahead of the two matched controls in every warm
block. Its paired elapsed time was 17.8% lower than C++ table and
19.7% lower than Rust table. The stronger comparisons matter. Relative
to the co-measured previous control in each language, C++ table saved
11.4% and Rust table saved 14.5%. All four retained symbols have the
same code hashes as the second series. The historical corpus has been
used for prior profiling. These local results cannot establish general
language performance.

[inspect_neon.py](inspect_neon.py) read the linked PIE as data and
checked its SHA-256 and symbol addresses. [All three decoded
implementations](results/neon.json) contained TBL, TBX, EXT, SHRN,
UADDLP, UADALP, ADDV, CNT, RBIT and CLZ. The 128 entries reconstructed
from the actual table load operands were identical in all three.
The HIA symbol occupies 4,064 bytes including its table. The Rust
symbol occupies 1,216 bytes including its constants. The C++ symbol
occupies 1,016 bytes with a separate 128-byte read-only table.
Code size and differences in scalar fallback, branching and vector
register allocation remain relevant.

[replay.py](replay.py) checks all six raw files, recomputes the
analyzer output, checks fixture hashes and sources against the build
report, rejects four altered observations or metadata and derives
the paired comparisons. Run after the local build steps.

```bash
"$PY" -I -B replay.py --root results/arm-411-4 --objects "$work/objects.json" | cmp - results/paired-4.json
```

Recreating the disassembly check requires a byte-identical off-device
build of the Android image. Only the reports are retained here. Set
`IMAGE` to the rebuilt PIE from NDK 28.1.13356709 targeting API 26.

```bash
"$PY" -I -B inspect_neon.py --image "$IMAGE" --build results/arm-411-4/build.json | cmp - results/neon.json
```

### Reverse-order confirmation

The operator launched [series 5](results/arm-411-5/) in reverse order
5, 4, 3, 2, 1, 0. Files and the summary are sorted by rotation. The
image and input reports are byte-identical to series 4. On the same
phone and CPU the warm wall medians were 34.99 ms for HIA table,
42.58 ms for C++ table and 43.60 ms for Rust table. The [paired
ratios](results/paired-5.json) were 0.8217 (95% range 0.8206–0.8226)
and 0.8027 (0.8018–0.8036). HIA table again finished first in every
warm block. The reversed order tests sensitivity to launch order on
the same hardware and input. It supplies no new independent corpus.

```bash
"$PY" -I -B replay.py --root results/arm-411-5 --objects "$work/objects.json" | cmp - results/paired-5.json
```
