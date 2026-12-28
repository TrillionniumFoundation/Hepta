# Direct ARM64 scans with Android Rust, C++ and HIA controls

A physical Android 16 arm64-v8a device ran two complete trials of the
same binaries. Each trial started two checked ART processes and one
native process. The native process opened, closed, reopened and closed
the library. The Android operator checked the device binding, API,
transport, input files and cleanup for each trial. The same 18 HIA
functions also ran on an Apple M5. All function bytes were identical
across the Android ELF and macOS Mach-O objects.

This covers shell ART, JNI, direct Bionic loading, real input scans and
read-only guard pages. No package was installed. Android Activity,
app sandbox, service, permission and package lifecycle behavior remains
unmeasured. There is no iOS result. Hardware identification relies on
local observations and the operator's device binding.

## Android comparison

The six timed arms used the same batch of 102 chunks with a 1 MiB cap.
The two streams consist of 403 HIA files and 3,429 Python, Markdown and
JSON files from [f94386a](https://github.com/TrillionniumFoundation/Hepta/commit/f94386a753e5812a18f73afab68d749010ac271d),
totaling 105,973,589 bytes. Each stream was scanned separately for LF
bytes and for bytes outside the UTF-8 continuation range. Every chunk
result had to match a native reference and an independent host count.

The 128-byte scalar and NEON paths used the same verified Core
`96e0730b59e2e723391375612c793130c2671fd7738dcdc77a37afe2e30a5dfd`.
The scalar control comes from the earlier experimental emitter. The
NEON arm uses the new explicit object API. Rust and C++ each contributed
an ordinary optimized loop and a hand-written NEON implementation.
Each arm had one warmup plus 24 measured rounds in each of 32 groups
(two trials, four load phases, two streams, two counts). The six-arm
order balanced positions and adjacent pairs within each group. Native
monotonic time includes calls and result collection. It excludes JNI
entry, the loader, I/O, validation and printing.

The table shows the distribution of 32 differences between elapsed-time
medians, calculated as `100 * (HIA NEON / control - 1)`. Negative values
mean HIA had a lower median elapsed time. The final column counts
individual paired rounds in which HIA finished sooner.

| Control | Minimum | Median | Maximum | HIA lower / 768 |
| --- | ---: | ---: | ---: | ---: |
| HIA 128-byte scalar | −81.30% | −79.96% | −76.73% | 768 |
| C++ optimized loop | −88.01% | −86.39% | −83.65% | 768 |
| Rust optimized loop | −86.44% | −86.33% | −83.61% | 768 |
| C++ explicit NEON | −1.24% | −0.25% | +0.86% | 471 |
| Rust explicit NEON | −1.20% | −0.18% | +0.92% | 464 |

These are 4,608 measured complete scans. The first trial's first ART
phase was faster across all six arms than the next phase. Android
controlled scheduling and frequency. The comparisons are within each
phase. They cannot establish JNI overhead, a clock rate, or a general
performance ranking. An earlier development run with the old eight-load
loop motivated the paired-load schedule. The table includes both full
trials of the resulting binary. The development run is excluded.

## Production boundary and controls

The hosted `hepta.hia_scan_aarch64` API requires an explicit Android or
macOS target plus an immutable borrowed-buffer export tuple. It rechecks
standalone v9 Core and the six-block reduction classifier shared with
the x86 opt-in. It admits 1–16 `count_` functions, each comparing one
byte value or counting non-continuation bytes. It checks every load,
operation and edge before emitting. The existing general AArch64 v1–v8
and scalar platform paths keep their previous admission rules.

```python
from hepta.hia_scan_aarch64 import ANDROID, emit_scan_object, publish_scan_object

exports = (("count_lf", 1048576), ("count_starts", 1048576))
opts = dict(target=ANDROID, foreign_buffer_exports=exports)
image = emit_scan_object(program, **opts)
receipt = publish_scan_object(image, program=program, output=path, **opts)
```

The caller supplies a verified program and a fresh output path in an
ordinary directory. The AAPCS64 arguments are a live readable pointer
and a 64-bit length. The result packs the existing status and count.
The object publisher re-emits from Core, compares bytes and source
identity, then uses the no-replace publication helper with rollback.
Linking and execution are separate. Consumers must check ASIMD before
calling. The two native callers check the Android hardware capability
or macOS NEON flag, compare loaded code and use guarded read-only pages.

The producer takes the smaller of 255 and the number of full 128-byte
blocks before entering the loop. Four paired loads cover those 128 bytes.
At most 255 hits fit in each byte lane. Pairwise widening reductions
and a halfword horizontal sum can produce at most 32,640 per flush.
The tail covers at most 127 remaining bytes. The verifier decodes the
literal and extent fields, checks the normalized instruction templates
and evaluates the byte identity for both possible doubling carries.
These finite checks rely on the reviewed templates and verifiers.
They establish no universal backend proof or caller-pointer provenance.

The second Core program exercises 16 additional predicates with bounds
from one byte through 1 MiB. Boundary controls include pointer overflow,
extent precedence, nulls, lengths 0–259 up to the declared extent,
flush windows and declared maxima, both guard-page edges, all-hit
buffers and varied bytes. Android recorded 230,240 native control calls
across the timed functions and the extra predicates, plus 788 JNI
controls. The Mac recorded 17,290 native control calls. The historical
8- and 64-byte HIA variants remain in the JNI readback checks only.

## Offline audit and replay

From this directory, `python3 -IB audit.py` recomputes the two Core
programs, both object formats, target code hashes, test and comparator
inputs, guard totals, projected logs and all sample summaries. Keep the
other scan experiments in place. Original process IDs are replaced by
ordinal values within each trial. The public records retain the original
stdout digests. Those digests and the physical binding cannot be
independently reconstructed from the projection alone. The shared
`build.json` applies to both trials.

From the repository root, run
`python3 -B -m unittest discover -s tests -p test_hia_scan_aarch64.py -v`.
The optional test-only integrated assembler oracle checks both predicates
and extent encodings on hosts with a suitable Clang. The HIA object
producer uses neither an assembler nor an external compiler.

The Apple build used Python 3.14, NDK 28.2.13676358, javac 17.0.7,
D8 8.2.2-dev and Rust 1.95.0 with the installed matching rust-src.
The script builds `core` and `compiler_builtins` offline for
`aarch64-linux-android`. `RUSTC_BOOTSTRAP` is scoped to the names of
those two compiler crates. The two Rust controls compile as ordinary
optimized standalone objects with `no_std`, the core namespace and
renamed exports. The build checks their symbol inventories. C++ uses
NDK Clang++ 19 at `-O3`, with the same API 26 target for the Android
link. Commands and tool versions are in the receipt.

```sh
set -eu
root=/absolute/path/to/clean/Hepta-at-f94386a
work=$(mktemp -d)
export TMPDIR="$work"
python3 -IB build_mobile.py --source "$root" --out "$work/built" \
  --ndk "$HOME/Library/Android/sdk/ndk/28.2.13676358" \
  --d8 "$HOME/Library/Android/sdk/build-tools/34.0.0/d8"
```

On the Linux operator host use the same compiler and experiment sources,
the frozen input checkout, the four built files, the independently
recorded build digest and a previously authorized tool/device manifest
from the Android scalar qualifier. The operator reproduces both object
formats before any transfer to the device. The driver uses fresh private
directories and removes the temporary device files on exit.

```sh
set -eu
for trial in one two; do
  python3 -IB qualify.py --source "$root" --built "$work/built" \
    --build-sha256 "$verified_build_digest" \
    --tool-device-manifest "$private_manifest" --out "$work/$trial"
done
```
