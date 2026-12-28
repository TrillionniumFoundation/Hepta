# AArch64 Android token counter acceptance package

Only the isolated measurements described here are intended. Building and
packing use Python 3.9+ and the Android NDK on a workstation. None of
the Python tools talks to an Android device. The probe reads one fixed
input stream, sets its own CPU affinity and writes a single JSON record.
It never installs an app or changes a device setting.

## Workstation

Run from the directory containing these files. On macOS the builder
looks for NDK 28.2.13676358 under `~/Library/Android/sdk/ndk`. Override
the path with `--ndk /path/to/ndk`. The default target is
`aarch64-linux-android26`. Use a new temporary directory for outputs.

```sh
work=$(mktemp -d)
python3 -I -B build.py --output "$work/probe" > "$work/build.json"
python3 -I -B pack.py --fetch-pinned --output "$work/corpus.gz" --gzip > "$work/inputs.json"
```

The only download requested by `--fetch-pinned` is the Hepta source
archive at `8476a26e6890ff57d5525af0154adc89d94c57b6` from GitHub's
codeload service. The packer streams archive members without extraction
and runs no code from that archive. The runtime repository is unnecessary.
To use an existing local Git history replace `--fetch-pinned` with
`--hepta /path/to/Hepta`. No checkout of a different branch is needed.
File names, byte lengths, SHA-256 values and corrected lexical counts
must match for every source. The final plaintext stream hash is
`ecd4d60b107958aeac0466a2753b3acacc83cb2a470e05f62251a736c7b1c041`.
The gzip stream is approximately 11 MB. The original payload contains
411 files, 50,109,325 bytes and 16,664,705 tokens.

The builder requires the original direct HIA and Rust IR objects in
`objects.json`, verifies the symbols and instructions after linking,
and tests four altered executable regions. The linked image must have
the Android 64-bit interpreter, non-executable stack and 16 KiB load
alignment. Clang compiles both C++ controls at `-O3 -march=armv8-a`.
The supplied Rust controls use portable scalar and eight-byte Rust
source, optimized Rust 1.95.0 LLVM IR and that toolchain's AArch64 LLVM
22.1 code generator. The IR front end targeted generic little-endian
x86-64 because this workstation lacked Rust's Android target libraries.
Both objects contain freestanding AArch64 code. These results do not
establish performance for a native Rust Android frontend build.

## One authorized temporary run

Use a previously authorized physical arm64-v8a device. Set `serial`
to the chosen ADB serial and retain the shell's current `work` value.
This example requires the device shell's gzip utility. Only the created
files and directory are removed.

```sh
(
  set -eu
  : "${serial:?select the authorized Android serial}"
  dev=$(adb -s "$serial" shell 'mktemp -d /data/local/tmp/hia-scan.XXXXXXXX' | tr -d '\r')
  case "$dev" in /data/local/tmp/hia-scan.????????) ;; *) exit 2 ;; esac
  trap 'adb -s "$serial" shell "rm -f $dev/probe $dev/corpus.gz && rmdir $dev"' EXIT
  adb -s "$serial" push "$work/probe" "$dev/probe"
  adb -s "$serial" push "$work/corpus.gz" "$dev/corpus.gz"
  adb -s "$serial" shell "chmod 700 $dev/probe"
  adb -s "$serial" exec-out "gzip -dc $dev/corpus.gz | $dev/probe auto 0" > "$work/run-0.json"
  python3 -I -B analyze.py --image "$work/probe" --stdout "$work/run-0.json" > "$work/report.json"
)
```

The probe selects the highest allowed CPU when passed `auto`, or takes
an allowed logical CPU number in its place. A single launch gives one
first pass and six balanced warmed blocks of all six counters. For six
process rotations, replace the single launch inside the temporary scope
with the following loop and analyze all six records together.

```sh
for r in 0 1 2 3 4 5; do
  adb -s "$serial" exec-out "gzip -dc $dev/corpus.gz | $dev/probe auto $r" > "$work/run-$r.json"
done
python3 -I -B analyze.py --image "$work/probe" --stdout "$work"/run-*.json > "$work/report.json"
```

Each process verifies the exact expected count for every file, six ABI
guard cases and 92,160 combinations of suffix length, byte and position
per implementation. FNV-1a detects accidental stream changes on the
device. Host SHA-256 checks bind the complete packed stream. Timings
exclude decompression and loading. The first pass follows argument
checks, before the per-record and boundary suites. Warm comparisons
divide times within each block, then take process medians and their
median. `hia_time_over` below 1 favors direct HIA NEON. Keep the raw
records, build report, stream report and host/device information with
any conclusions. One rotation is a smoke result. These checks carry no
independent attestation of the execution environment.
