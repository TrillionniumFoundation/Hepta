# Explicit SIMD lowering through the direct Linux x86-64 build API

The direct compiler can now recognize and emit two closed forms of
128-byte source scans when the caller supplies `scan_simd`. The optional
argument defaults to `None`. The ordinary scalar route and machine-plan
selection are unchanged. Passing an unsupported request fails before
publication. The profile makes no change to MCP's scalar checked-release
authority or its independent native proof requirement.

## Admission and verification

`hepta.hia_scan_shape` matches verified v9 Core structurally. There is no
fixed source or Core digest allowlist. The admitted module has one to
sixteen six-block functions, each with exactly one read-only buffer input
and one u32 result. Every function must have its own explicit borrowed
export and a limit from 1 through 1,048,576 bytes. The classifier checks
operations, types, attributes, SSA dependencies, every jump argument,
both branch directions, loop bounds, the sixteen consecutive loads and
the scalar tail. It accepts different symbol and value names, equality
with any byte from 0 to 255, or the UTF-8 non-continuation predicate.

The arithmetic check covers all 256 bytes with both possible incoming
carries for the doubling expression. At most 16 matches enter each Core
byte lane, so all partial horizontal sums are at most 128. Each complete
batch advances by 128 and every tail step advances by one. The remaining
length check and extent bound keep the checked address additions in range.
For the equality predicate, the low-seven-bit addition cannot carry into
a neighbor. For the UTF-8 predicate, the high bit of a doubled byte is
its original bit six, independent of an incoming carry. AVX2 counts
continuations and subtracts them from the original length. SSE2 and
AVX-512BW count starts directly. The caller provides live immutable data
for the duration of every nonempty call.

The direct encoder has no external assembler or LLVM dependency. The
separate verifier checks extent and equality operands including signed
immediate selection above 127. It normalizes only these checked fields
and compares every other instruction byte, all branches and all ABI
status paths with the six [previously exercised templates](../../benchmarks/hia_source_scan_x86_simd/README.md).
The linked ELF must expose the exact functions and a single, complete,
nonwritable executable mapping. Imported code and dynamic relocations
are excluded. Machine templates, host, GNU ld and runtime remain trusted.
This is a finite shape and byte check. General backend refinement and
self-hosting remain unproved.

## Public API and release checks

An example from the repository root follows. The destination directories
are private and temporary. Use the same explicit ISA at every step.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import build_program_machine
from hepta.hia_scan_simd import install_scan_library, verify_scan_library

core = assemble_program(Path("benchmarks/hia_source_scan_plan/scan128.hepta").read_text(),
                        source_name="scan.hepta")
options = dict(scan_simd="sse2", foreign_buffer_exports=(
    ("count_lf", 1 << 20), ("count_starts", 1 << 20)))
with TemporaryDirectory() as tmp:
    release, installed = Path(tmp) / "release.so", Path(tmp) / "installed.so"
    receipt = build_program_machine(core, release, kind="shared", linker="ld", **options)
    local = install_scan_library(core, library=release, receipt=receipt,
                                 destination=installed, **options)
    verified = verify_scan_library(core, library=installed, receipt=local, **options)
```

`emit_program_machine` and `compile_program_machine` also accept the
keyword for separate emission and publication. Valid selections are
`sse2`, `avx2`, and `avx512` (AVX-512F, AVX-512BW and POPCNT).
The host must be Linux x86-64 LP64. CPU features are required across the
complete reported online inventory, including every allowed CPU. Linux
must expose AVX with XSAVE for the wider selections. Shared builds require
explicit GNU ld. Scalar plans and separately selected native encoder,
lowering, core-emitter or byte-wrapper owners are incompatible with this
specialization. The host feature check repeats on re-emission, publication
and verification. There is no per-call feature dispatch. Recheck after
transfer and keep compatible CPUs available throughout use.

Verification re-derives a new local image and links it in a private
directory. It compares the full file and all receipt fields apart from
the transport path. Installation checks the source, stages verified bytes
and uses the repository's no-replace publication primitive. A failed
post-installation check withdraws only the installer's own link. The
verification result applies to that observation. The user must retain
control of the files after verification.

## Measurements on installed libraries

The qualification used the direct producer overlay on [f94386a](https://github.com/TrillionniumFoundation/Hepta/commit/f94386a753e5812a18f73afab68d749010ac271d)
and a separate clean input checkout of that commit. The optional API's
base file also has Git blob `67cb639eb41d309898cbcda7a1db42042cb4f4b2`
at `15953e5`. Receipts identify the actual four modified producer sources.
Rebuild on any subsequent merged compiler before making a release claim.

Each installed library passed a fresh interpreter recheck before loading
and a post-timing recheck. The benchmark's experimental SIMD libraries
provided reference instruction bytes only. Their callable entries were
replaced with the installed functions before controls and timing.
The original scalar v5 plan and all Rust and C++ control libraries matched
the preceding experiment byte for byte. The streams have 105,973,589
bytes across 3,832 files. Each of four tasks used 112 balanced rounds,
14 arms on AMD and eight on Intel, for 9,856 complete in-memory scans.
A separate source check ran during part of the AMD experiment. Treat
absolute timings as observations on a shared host.

Median milliseconds per complete stream appear below. The selected
column is AVX2 on AMD and SSE2 on Intel. The two comparison columns
use the matching explicit vector intrinsics at level 3 optimization.

| CPU | Input | Count | v5 | Installed SIMD | C++ | Rust |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Ryzen AI Max+ 395 | HIA | LF | 8.9596 | 1.1207 | 1.1069 | 1.1092 |
| Ryzen AI Max+ 395 | HIA | Starts | 8.0034 | 1.1034 | 1.1341 | 1.1347 |
| Ryzen AI Max+ 395 | Other | LF | 10.1031 | 1.3321 | 1.3201 | 1.3190 |
| Ryzen AI Max+ 395 | Other | Starts | 9.0594 | 1.3557 | 1.3739 | 1.3749 |
| Core i5-3230M | HIA | LF | 32.9264 | 3.2429 | 3.2304 | 3.2354 |
| Core i5-3230M | HIA | Starts | 29.8200 | 3.2417 | 3.2190 | 3.2241 |
| Core i5-3230M | Other | LF | 36.8706 | 3.6298 | 3.6107 | 3.6161 |
| Core i5-3230M | Other | Starts | 33.4455 | 3.6351 | 3.6174 | 3.6120 |

The AMD AVX2 path reduced median time by **85.0–87.5%** against scalar
v5. Relative to the fastest explicit control it took 1.0–1.2% longer
for LF and 1.3–2.7% less time for starts. Intel SSE2 reduced median time
by **89.1–90.2%** and took 0.4–0.7% longer than the fastest explicit
control. Intel rejected AVX2 and AVX-512 requests. Its first staging
attempt lacked the checkout marker needed to locate the ABI resources.
The corrected run restored the pinned checkout's `pyproject.toml` and
performed the full build and measurement.

## Reproduction

The build needs a clean, separate corpus checkout and an output directory
outside either checkout. From the repository root, run the following
commands with a local CPU available to the operator. The Intel run used
CPU 2 and `clang++-18`.

```sh
set -eu
python3 -B -m unittest tests.test_hia_scan_simd
python3 -IB experiments/hia_scan_release/audit.py
work=$(mktemp -d)
python3 -IB experiments/hia_scan_release/qualify.py \
    --source /absolute/path/to/Hepta-at-f94386a --cpu 30 --cpp clang++-20 --out "$work/run"
python3 -IB experiments/hia_scan_release/qualify.py --recheck "$work/run" --isa sse2
```

All qualification artifacts stay under the requested output directory,
apart from ordinary temporary build files. No system-wide installation
or service change is required.

## Current-source qualification

`current.py` measures this existing installed SIMD profile against the
scalar v5 and the original generic, CPU-native and explicit SIMD Rust/C++
controls using one clean current checkout for both producer and corpus.
The historical `qualify.py`, `audit.py` and retained results above remain
unchanged. A current run requires its own exact full commit ID; it does
not inherit the historical result or audit.

```sh
root=/absolute/path/to/current-clean-Hepta
head=$(git -C "$root" rev-parse HEAD)
python3 -IB "$root/experiments/hia_scan_release/current.py" \
    --source "$root" --commit "$head" --cpu 30 --cpp clang++-20 \
    --out /absolute/path/to/new-external-output
```

The entry point rejects a different producer checkout, source overrides,
selected HIA helper paths, tracked modifications, untracked or ignored
files, and hidden Git index flags before creating outputs or selecting a
CPU. Every tracked file and executable mode is checked against Git before
building and after measurement. The report binds the actual source tree,
driver bytes, producer sources, linked libraries and original protocol.

The original ISA probes, build flags, balanced schedule, ABI controls,
guard pages, pointer-wrap checks, 98,945 extra buffers per arm, per-chunk
oracles and pre/post loaded-text checks are reused. On a host supporting
all three ISA choices the original protocol has 14 arms and 112 measured
rounds per task. Every timed HIA SIMD pointer must equal the symbol from
the corresponding installed library handle. The original production
builder, installer, fresh-interpreter recheck and post-timing recheck run
for every selected ISA. The result applies only to the two admitted
closed scan forms, the recorded host, and the observed libraries; it does
not establish general vector lowering, universal backend refinement, or
whole-toolchain self-hosting.

Run `python3 -B -m unittest -v tests.test_hia_scan_release_current` for
source admission, installed-pointer routing and original-protocol source
controls. These non-timing tests complement the existing
`tests.test_hia_scan_simd` native correctness and publication controls.
