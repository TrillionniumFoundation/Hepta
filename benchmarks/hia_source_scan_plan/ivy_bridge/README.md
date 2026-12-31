# Replication on an Intel Core i5-3230M

This run repeats the parent eight-arm study on a second physical processor.
The [frozen checkout](https://github.com/TrillionniumFoundation/Hepta/commit/f94386a753e5812a18f73afab68d749010ac271d),
two input streams, HIA Core programs and machine choices, four
emitted HIA object hashes, buffer guards, output checks and order of 112
rounds per task match the parent study. The 64-byte variants share one
Core program and the 128-byte variants share a second one.

The Intel host exposed AVX without AVX2 or AVX-512F. The process ran on
logical CPU 2. This Linux environment used Python 3.12.3, Clang++ 18.1.3
and rustc 1.98.0. The single source adaptation selected the installed
Clang++ executable. The standard and CPU-specific controls kept level 3
optimization. CPU-specific C++ and Rust retained `-march=native` and
`-Ctarget-cpu=native`, respectively. The two hosts also differ in compiler
and system versions, so inter-host differences cannot be attributed to
hardware alone.

The macOS and Android hosted scalar profiles in this checkout accept
single-block v8 programs without borrowed buffers. The Linux AArch64
reference emitter admits Core through v8 and has a different layout
contract. None can execute this same v9 word-load program with its
x86-64 v5 register assignments. The `arm_profiles.py` probe submitted
the identical 128-byte program without an x86 plan, once with borrowed
exports and once without them. All six attempts failed at emission.
`arm_profiles.json` records the profile errors. No ARM64 timing was taken.

## Measurements

The table gives median milliseconds per complete in-memory scan. Each
arm also passed the original controls and 98,945 extra buffers. The two
corpora contain 3,832 files and 105,973,589 bytes in total. All chunk
results and the aggregate counts were checked against the original oracle.

| Input | Count | HIA 64 | HIA 64 v5 | HIA 128 | HIA 128 v5 | Rust | C++ | Rust native | C++ native |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| HIA | LF | 72.375 | 35.521 | 62.996 | 32.897 | 9.855 | 9.869 | 7.382 | 7.393 |
| HIA | UTF-8 starts | 63.672 | 32.944 | 55.157 | 29.816 | 9.867 | 10.917 | 7.387 | 12.177 |
| Other | LF | 81.207 | 39.862 | 70.661 | 36.961 | 11.013 | 11.025 | 8.213 | 8.218 |
| Other | UTF-8 starts | 71.397 | 36.977 | 61.813 | 33.456 | 11.023 | 12.214 | 8.213 | 13.637 |

On the same 64-byte program, v5 reduced median elapsed time by **48.2–50.9%**.
The 128-byte v5 version reduced it by **53.1–54.5%** against default HIA 64
and won **446 of 448** comparisons within paired rounds. In both exceptions
the task was counting UTF-8 starts on other text. Its p99 across the four
tasks ranged from 47.801 to 72.713 ms, compared with 98.990 to 119.612 ms
for default HIA 64.

HIA 128 v5 took **2.73–3.36×** as long as the generic controls and
**2.45–4.50×** as long as the CPU-specific controls. The fastest control
on every task was native Rust. HIA took **4.04–4.50×** as long as that
control. CPU-specific C++ was slower than generic C++ on both UTF-8
start counts. All four control builds reference XMM registers in the
measured functions. The native C++ start counter also references YMM.
None of the four HIA objects used XMM, YMM or ZMM registers.

## Repeat and verify

The retained data bind the historical parent `run_plan.py` from commit
`59f7aaf19325b1abb0c481e0cf22e9cc4bdcc185` (SHA-256
`5b8522f5ef153fc3bae8c333e9ceb613b939ecce154a806ff989ff2c97eb38bf`).
Its later current-source command-line extension is not covered by those pins.
Running the parent audit and this checker beside the newer driver correctly
refuses with `driver source` and `baseline driver`, respectively.

From this directory, first export the committed study and restore that exact
driver in an isolated directory. Keep all receipts and audit pins unchanged:

```sh
set -eu
repo=$(git rev-parse --show-toplevel)
audit_dir=$(mktemp -d)
git -C "$repo" archive HEAD -- benchmarks/hia_source_scan_plan > "$audit_dir/study.tar"
tar -xf "$audit_dir/study.tar" -C "$audit_dir"
git -C "$repo" show \
  59f7aaf19325b1abb0c481e0cf22e9cc4bdcc185:benchmarks/hia_source_scan_plan/run_plan.py \
  > "$audit_dir/benchmarks/hia_source_scan_plan/run_plan.py"
plan="$audit_dir/benchmarks/hia_source_scan_plan"
python3 -IB "$plan/audit.py"
python3 -IB "$plan/ivy_bridge/check.py"
```

These commands validate retained historical data without compiling or running
native binaries. They do not qualify the current source or measure its speed.
The checker compares recorded commands, source, HIA Core and object hashes,
register plans, schedules and inputs with the parent run and recomputes median,
p95 and p99 for the Intel data. `vectors.json` counts static register references
in the timed libraries; it cannot count dynamically executed vector instructions.

To repeat the historical experiment, keep the isolated `plan` above and use a
separate frozen input checkout, GNU objdump and the installed compilers. Select
an allowed CPU on the host:

```sh
set -eu
root=/absolute/path/to/Hepta-at-f94386a
scratch=$(mktemp -d)
export TMPDIR="$scratch"
cp "$plan/choices.py" "$scratch/"
sed 's/clang++-20/clang++-18/g' "$plan/run_plan.py" > "$scratch/run_plan.py"
python3 -IB "$scratch/run_plan.py" --source "$root" --cpu 2 --out "$scratch/measured"
python3 -IB "$plan/vectors.py" "$scratch/measured" > "$scratch/vectors.json"
python3 -IB "$plan/ivy_bridge/arm_profiles.py" "$root" "$plan/scan128.hepta" \
  > "$scratch/arm_profiles.json"
cmp "$plan/ivy_bridge/arm_profiles.json" "$scratch/arm_profiles.json"
```
