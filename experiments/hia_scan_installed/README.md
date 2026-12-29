# Source scans with installed x86 libraries and a published macOS object

On the same two inputs, the direct HIA SIMD implementations were much
faster than their same-Core scalar controls. Against the fastest explicit
Rust or C++ SIMD control, differences in median time went both ways.
The largest observed deficit was 6.14% on the Xeon for LF counting over
Python, Markdown and JSON. Individual samples and tail measurements vary.

The [fixed source](https://github.com/TrillionniumFoundation/Hepta/commit/d3d94b3341bc342575154e42235e939b37a4210c)
has 6,719 tracked files. The HIA stream contains 507 files and 61,921,575
bytes. The other stream contains 5,220 files and 73,895,263 bytes.
The 60 and 71 chunks respectively gave 1,527,746 and 1,311,754 line feeds,
and 61,921,575 and 73,759,861 UTF-8 starts. Both counts per stream agree
with the [earlier scalar experiment](../../benchmarks/hia_source_scan_plan/d3d94b3/).
UTF-8 validation takes place outside timing.

## Results

Each row gives median milliseconds per complete in-memory scan, followed
by percentage changes in elapsed time. Negative is faster. For each metric
the explicit control is the minimum of all the explicit C++ and Rust SIMD
arms on that host, including other available vector widths. The native
control is the faster of the two compiler-native builds from scalar source.
This is a descriptive comparison. No cross-machine throughput inference
or preset noninferiority margin is used.

| Record | Input | Count | HIA ms | vs explicit median | vs explicit p95 | vs native median | vs HIA scalar median |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| [c](c.json) | HIA | LF | 11.0353 | 4.18% | 1.18% | -25.45% | -80.99% |
| [c](c.json) | HIA | Starts | 14.0213 | -0.15% | -1.30% | -26.83% | -72.55% |
| [c](c.json) | Other | LF | 11.7686 | 6.14% | 6.08% | -25.86% | -80.22% |
| [c](c.json) | Other | Starts | 11.5925 | -1.05% | -0.85% | -30.03% | -77.78% |
| [m5](m5.json) | HIA | LF | 0.8683 | 0.80% | 1.84% | -74.32% | -64.17% |
| [m5](m5.json) | HIA | Starts | 0.8636 | -0.15% | 1.11% | -74.53% | -58.49% |
| [m5](m5.json) | Other | LF | 1.0379 | 0.02% | -0.40% | -74.28% | -63.98% |
| [m5](m5.json) | Other | Starts | 1.0679 | 0.05% | -0.41% | -73.60% | -57.21% |
| [a](a.json) | HIA | LF | 1.4688 | 1.58% | 2.32% | -9.43% | -86.15% |
| [a](a.json) | HIA | Starts | 1.4643 | -1.68% | -2.31% | -8.17% | -84.51% |
| [a](a.json) | Other | LF | 1.7826 | 1.65% | 0.92% | -10.54% | -85.86% |
| [a](a.json) | Other | Starts | 1.7489 | -2.82% | -2.14% | -11.79% | -84.57% |
| [b](b.json) | HIA | LF | 1.4443 | 2.02% | 1.72% | -10.23% | -86.67% |
| [b](b.json) | HIA | Starts | 1.3746 | -0.47% | 5.04% | -14.73% | -85.84% |
| [b](b.json) | Other | LF | 1.7906 | -0.20% | 3.09% | -10.51% | -86.30% |
| [b](b.json) | Other | Starts | 1.9097 | 1.31% | 2.01% | -9.90% | -84.08% |

The Linux treatment is AVX2 across both Ryzen AI Max+ 395 systems
(a and b, Clang 20, rustc 1.99.1 and 1.100.0) and the Xeon E5-2673 v3
(c, Clang 18, rustc 1.95.0). The raw files include SSE2 everywhere and
AVX-512BW where supported. The driver builds each HIA library with the
public build API and GNU ld, installs the release at a distinct path and
reverifies before and after use. The loaded function bytes match the
separately built benchmark variant. The five shared control artifacts
on each AMD host match the earlier scalar builds. Each Linux run fixed a
single CPU, independently chosen for this study. The comparisons above
use only controls from the same run.

The Apple M5 treatment is the published Mach-O NEON object, linked by
Apple Clang 21. Rust used 1.95.0. The retained `builds.neon128` is the
historical reference. The timed library is specified by `published`.
A preliminary byte-equality check against the historical object stopped
before timing. Its 364- and 372-byte functions differ from the current
300- and 308-byte functions. The final driver checks the current templates
and both sets of loaded bytes separately. Scheduling was left to macOS.

## Checks and reproduction

The 22,184 timed scans include two sets of 14 arms over 112 rounds, one
set of 11 arms over 110 rounds and ten arms over 120 rounds, each for
four input and kernel combinations. Each design balances position and
ordered adjacent pairs. Every arm had one warmup per task, 16 basic
controls and 98,945 additional buffers. The boundary tests exercised
guard pages and pointer wrap. Compilation, linking, file reads and
verification were outside timing. The observations cover these two
read-only kernels on the recorded hosts. General workloads, compiler
execution authority and a fully self-hosted build require separate checks.

Run `python3 -ISB experiments/hia_scan_installed/audit.py` from this
repository. This checks the input and driver pins, flags, schedules,
output counts and all sample summaries without loading the libraries.
Use a separate clean checkout of d3d94b3 as SOURCE for a fresh run.
Choose a new external output directory each time. Linux requires an
available CPU and Clang C++ compiler. The interpreter needs the project's
build dependencies. Each run records the compiler versions and machine.

```sh
python3 -IB experiments/hia_scan_installed/run.py --source "$SOURCE" \
    --cpu "$CPU" --cpp "$CXX" --out "$NEW_LINUX"
python3 -IB experiments/hia_scan_installed/arm64.py --source "$SOURCE" \
    --out "$NEW_MAC"
```
