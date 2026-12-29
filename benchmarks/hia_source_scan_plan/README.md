# Explicit machine plans on real source scans

On the same 64-byte HIA program, selecting a verified v5 register layout
and compact immediates reduced median elapsed time by **34.6–35.6%**.
A 128-byte batch with its own checked plan took **41.3–41.9%** less time
than the default 64-byte program. It was faster in all 448 paired rounds
across the two corpora and both operations. These are repeated measurements
on one machine. They do not establish an advantage on other workloads.

## Data and comparison

The input checkout was [f94386a](https://github.com/TrillionniumFoundation/Hepta/commit/f94386a753e5812a18f73afab68d749010ac271d).
The driver checked 4,538 files against the Git tree before and after timing.
It measured all 403 HIA files (49,970,403 bytes) and all 3,429 files ending
in .py, .md or .json (56,003,186 bytes). The two operations count LF bytes
and UTF-8 leading bytes on prevalidated text. The UTF-8 count includes every
ASCII byte. The original benchmark driver and Rust and C++ sources came
from that exact checkout.

Median elapsed milliseconds for one complete scan are shown below. Each row
uses one input stream and the same checked 1 MiB borrowed-buffer interface
for all eight arms. The CPU was an AMD Ryzen AI Max+ 395 with the process
pinned to logical CPU 30 on Linux x86-64.

| Input | Count | HIA 64 | HIA 64 v5 | HIA 128 | HIA 128 v5 | Rust | C++ | Rust native | C++ native |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| HIA | LF | 15.208 | 9.924 | 13.907 | 8.911 | 3.545 | 3.549 | 1.420 | 1.407 |
| HIA | UTF-8 starts | 13.775 | 8.866 | 12.330 | 8.015 | 3.554 | 3.558 | 1.437 | 1.418 |
| Other | LF | 16.910 | 11.051 | 15.436 | 9.926 | 3.967 | 3.966 | 1.578 | 1.559 |
| Other | UTF-8 starts | 15.195 | 9.786 | 13.602 | 8.823 | 3.932 | 3.936 | 1.510 | 1.504 |

The fastest HIA variant took **2.24–2.51×** the time of the generic
Rust/C++ builds and **5.58–6.37×** the time of the CPU-specific builds.
All four controls used level 3 optimization. Native adds
`-Ctarget-cpu=native` for rustc 1.99.1 or `-march=native` for Clang++ 20.1.8.
Static disassembly found XMM references in the generic scans and XMM, YMM
and ZMM references in the native scans. HIA's direct scalar code used none
of these register classes. These static observations motivate testing
vector lowering. They cannot isolate the cause of the full speed gap.

## What changed

The plan places the running offset in RBX, alternates the accumulating
byte lanes between R12 and R13, and reuses temporary registers only after
their previous values expire. HIA checks the complete inclusive lifetimes
and validates the compact frame. The experiment also requires rejection
of an interfering assignment for each batch width. Both 64-byte frames
shrank to 400 bytes from 1,184 and 1,120 bytes. For 128-byte batches the
frames shrank to 400 bytes from 1,888 and 1,760 bytes.

The 128-byte source repeats the eight-word body at the next eight offsets.
Each of eight independent byte lanes accumulates at most 16 flags. The final
sum is at most 128, so the horizontal reduction still cannot carry past an
eight-bit lane. The tail uses the existing byte loop. Loads retain Core
bounds checks. Within a width the planned and default objects have identical
source and Core digests.

## Evidence and reproduction

Each corpus and kernel used one warmup per arm and 112 rounds. Each arm
occupied each position 14 times. Each ordered pair of distinct arms was
adjacent 14 times within rounds. The same order was used for all four cells.
The timer includes Python iteration, ABI calls, execution and return-value
collection. Builds, disk reads and comparisons with the oracle are outside
the timed region. All chunk results were checked for every scan. In addition
to 128 ABI and value controls the driver verified 98,945 buffers per arm,
including every byte in each position, every adjacent byte pair, unaligned
starts and lengths up to 1 MiB.

The raw samples, quantiles, command flags and hashes are in `results.json`.
The two plan files bind the exact Core programs. The 128-byte program is
retained as `scan128.hepta`. The driver regenerates it from the pinned source.
The historical `audit.py` binds the retained result to the exact historical
driver bytes. Run `python3 -IB audit.py` from a clean checkout of
`59f7aaf19325b1abb0c481e0cf22e9cc4bdcc185` to check those retained samples,
quantiles, digests and order balance. Its result and driver pins have not been
changed to accept this later command-line extension. To repeat the experiment with a clean
input checkout and a CPU allowed by your host, run the following commands.

```sh
set -eu
root=/absolute/path/to/Hepta-at-f94386a
work=$(mktemp -d)
export TMPDIR="$work"
python3 -IB run_plan.py --source "$root" --cpu 30 --out "$work/results"
python3 -IB vectors.py "$work/results" > "$work/vectors.json"
```

The experiment uses Python 3.14, Clang++ 20, Rust and the system C linker.
Disassembly uses GNU objdump. Timing and binary identities can depend on the
host and toolchain. No release acceptance threshold is changed.

## Explicit current-source qualification

`run_plan.py --commit` accepts one full lowercase commit ID. Omitting it keeps
the historical `f94386a753e5812a18f73afab68d749010ac271d` profile above; it never
substitutes HEAD for the frozen default. A different explicit commit must use
the driver from that checkout's own `benchmarks/hia_source_scan_plan` directory.
The checkout must be its actual Git root and remain clean, including ignored
and untracked files, with no assume-unchanged or skip-worktree index flags.
Ambient Git source overrides and selected HIA helper paths are refused.

The driver checks admission before selecting the CPU or creating output. It
still verifies every tracked source byte and executable mode against Git before
building and after measurement. The result records the exact commit, tree,
checkout identity, driver hashes, actual library hashes and compiler versions.
The new clean-checkout observation is repeated before writing the final result.
The full original build, schedule and extra-control function source is unchanged:
all eight arms, the CPU-native Rust/C++ flags, 112 Williams-balanced rounds,
128 ABI/value controls, and 98,945 extra buffers per arm remain required.

On an already qualified, frozen current source checkout, with the same required
tools and an explicitly coordinated CPU window, use a new external output:

```sh
set -eu
root=/absolute/path/to/current-clean-Hepta
head=$(git -C "$root" rev-parse HEAD)
work=$(mktemp -d)
export TMPDIR="$work"
python3 -IB "$root/benchmarks/hia_source_scan_plan/run_plan.py" \
  --source "$root" --commit "$head" --cpu 30 --out "$work/results"
python3 -IB "$root/benchmarks/hia_source_scan_plan/vectors.py" \
  "$work/results" > "$work/vectors.json"
```

Use `python3 -B -m unittest -v tests.test_hia_source_scan_plan_current` for
nonexecuting source/protocol controls. They verify real temporary Git
checkouts, source refusals, the original arm/order coverage, and the preserved
function-source hashes. They do not qualify native timing. A current result
does not inherit the historical audit, source IDs or reported speed ratios;
all fresh measurements and failures must be retained under their own identity.

## Two-host scan at d3d94b3

[Host A](d3d94b3/a.json) and [host B](d3d94b3/b.json) independently ran the
explicit driver on [d3d94b3](https://github.com/TrillionniumFoundation/Hepta/commit/d3d94b3341bc342575154e42235e939b37a4210c).
Each used a Ryzen AI Max+ 395 running Linux x86-64 with Clang 20.1.8.
Host A used CPU 29 and rustc 1.99.1. Host B used CPU 19 and rustc 1.100.0.
The inputs were 507 HIA files (61,921,575 bytes) and 5,220 Python, Markdown
and JSON files (73,895,263 bytes). All eight arms passed the ABI and
buffer controls on each host. All 7,168 timed scans matched the oracle.

The table gives median milliseconds for one full scan, including calls
through the common 1 MiB interface. The native columns enable CPU-specific
code generation. Each median covers 112 rounds.

| Host | Stream | Operation | HIA 64 | HIA 128 v5 | Rust | C++ | Rust native | C++ native |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | HIA | LF | 18.548 | 10.941 | 4.245 | 4.239 | 1.621 | 1.631 |
| A | HIA | UTF-8 starts | 16.771 | 9.778 | 4.251 | 4.224 | 1.568 | 1.558 |
| A | Other | LF | 21.923 | 12.888 | 5.010 | 5.013 | 1.992 | 2.002 |
| A | Other | UTF-8 starts | 19.795 | 11.502 | 4.995 | 4.986 | 1.850 | 1.856 |
| B | HIA | LF | 18.278 | 10.721 | 4.237 | 4.245 | 1.736 | 1.738 |
| B | HIA | UTF-8 starts | 16.475 | 9.500 | 4.189 | 4.195 | 1.725 | 1.719 |
| B | Other | LF | 21.889 | 12.794 | 5.045 | 5.052 | 2.103 | 2.089 |
| B | Other | UTF-8 starts | 19.734 | 11.455 | 5.031 | 5.038 | 2.040 | 2.040 |

The 128-byte plan reduced median time by 41.0–42.3% relative to the
64-byte HIA default. It still took 2.26–2.58× the generic Rust or C++ time
and 5.51–6.75× the CPU-specific time. The machine plans emit scalar code.
Both competitors use vector registers in these scans. The measurements
cover memory scans on one CPU family. They exclude file loading, compilation
and network transport.

Run `python3 -ISB benchmarks/hia_source_scan_plan/audit.py` from the repository
root to check the historical record and both current records. The original
driver matches the bytes in `11e0cdbf258942262a89cbeaa56a1cd01bb57729`.
To also check those bytes pass `--historical-driver FILE` with that revision's
run_plan.py. The two new files retain every sample, library digest and
the original vector records. Only the local root was removed from the
timing reports. Use `--private HOST_A HOST_B` with the two original results.json
files to verify the redaction and original result digests.
