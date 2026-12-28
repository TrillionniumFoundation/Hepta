# Decimal conversion on 74 additional Hepta sources

All six Android Arm64 functions from [the cursor comparison](../hia_decimal_bounds/README.md)
were frozen before the change of inputs. The linked instructions match byte
for byte, including both C++ and Rust controls. The runner and input metadata
changed. The first series used rotations 0 through 5, the second 5 through 0
on the same physical API 36 phone, CPU 7. Both used PIE SHA-256
`f06575aa36fb309bf4ed2d43fe340a6b466d0ca79694b03c4d94fe8b6fac95b7`.

## Scope

This is the existing [lexer inventory](../hia_lex_arm_new/inventory.json).
It contains every new .hepta path between commits 8476a26 and ad61c55.
The one edited old path is excluded. All 74 source hashes are distinct
from each other and from the preceding 411. The same bootstrap family
accounts for 69 files and a previous lexer test used this corpus. The
comparison tests transfer to other inputs without blind sampling.

Each sweep has 74 calls including four empty batches. All 11,357 decimal
tokens in the 399,563 token stream follow a "value" field and colon. Every
conversion succeeded. The sweep reads 61,094 digits and emits 136,284
bytes. The distribution includes 4,306 one- or two-digit tokens, 716
nineteen-digit tokens and 316 twenty-digit tokens. The largest batch has
813 rows. Loading, decompressing and extracting spans from the 1,324,003
source bytes are outside these times. Span preparation alone took median
6.279 and 3.320 ms. This benchmark measures the conversion stage only.

Each process verifies all six implementations against a 128-bit reference,
including every output byte, 20 ABI controls, 16,904 edge cases and short
outputs. See the prior experiment for source rewrites, solver limits and
compiler settings. The C++ control uses the NDK Clang 19 Arm64 frontend.
The Rust control uses Rust 1.95 optimized generic x86-64 IR lowered to
freestanding Arm by the same toolchain's LLVM 22.1.

## Results

Median wall time per sweep in microseconds. Each pair gives the ascending
and descending series. Within each process the first block makes one
sweep per symbol. Six position-balanced warm blocks use single sweeps.
Six further blocks use 32 consecutive sweeps per symbol per timed window,
dividing elapsed time by 32. A window counts as a single observation.

| Entry | First | Warm | Repeated |
|---|---:|---:|---:|
| hia_stream | 193.776 / 133.464 | 122.773 / 122.891 | 104.625 / 104.098 |
| hia_bound | 174.844 / 122.396 | 112.904 / 113.164 | 92.144 / 91.946 |
| hia_cursor | 151.094 / 105.078 | 94.440 / 94.206 | 72.324 / 71.949 |
| hia_decimal | 133.672 / 91.485 | 77.344 / 77.669 | 58.829 / 58.853 |
| cpp_decimal | 153.646 / 108.829 | 98.243 / 99.948 | 78.350 / 78.218 |
| rust_decimal | 164.922 / 108.724 | 99.427 / 99.336 | 77.322 / 77.589 |

Each ratio divides hia_cursor time by the named control within the same
block. We take within-process then across-process medians. The 95%
intervals resample six process medians over all 46,656 ordered draws.

| Phase and denominator | Ascending [95%] | Descending [95%] | Slower cursor blocks |
|---|---:|---:|---:|
| First C++ | 0.988 [0.940, 1.013] | 0.972 [0.949, 0.996] | 2/6 and 0/6 |
| Warm C++ | 0.961 [0.915, 0.983] | 0.945 [0.927, 0.976] | 6/36 and 3/36 |
| Warm Rust | 0.947 [0.935, 0.962] | 0.934 [0.928, 0.957] | 8/36 and 9/36 |
| Warm hia_decimal | 1.210 [1.196, 1.223] | 1.208 [1.199, 1.217] | 36/36 and 35/36 |
| Repeated C++ | 0.920 [0.915, 0.928] | 0.918 [0.915, 0.930] | 0/36 and 0/36 |
| Repeated Rust | 0.934 [0.930, 0.945] | 0.926 [0.918, 0.940] | 0/36 and 0/36 |

The cursor retained a warm advantage over both compiler controls. The
cursor still took about 21% more time than the dedicated encoder
hia_decimal. The first ascending C++ interval crosses parity.
Repeated windows reuse hot data. Frequency, thermal state, scheduling,
device selection and selection of the source family limit the inference.

## Reproduction

Use the Git history for both revisions, the same tools as hia_decimal_bounds
and its reconstructed android.zip as KIT. The recorded gzip identity uses
Python 3.12.16 and zlib 1.4. The output folder must be new.

```sh
work=$(mktemp -d)
python3 -I -B fixture.py --kit "$KIT" --output "$work/out" > "$work/kit.json"
cmp "$work/kit.json" results/kit.json
python3 -I -B host_protocol.py --rustc "$(command -v rustc)" --kit "$KIT" > "$work/host.json"
cmp "$work/host.json" results/host.json
for i in 1 2; do
  python3 -I -B audit.py --kit "$KIT" --root "results/hold-74-$i" > "$work/audit-$i.json"
done
```

The fixture replays the four HIA objects and Rust object under Unicorn,
checks all source and token hashes, then writes the Android kit and the
exact original 230,305-byte lexer gzip. The host test runs the input
protocol with x86 stand-ins and discards timings. It also rejects altered,
truncated and extended input. The audit independently checks the schedule,
summaries and paired results and rejects eight record mutations. Supplying
`--image /path/to/probe` additionally reads all six original linked bodies as
data and sets inspected_as_data to true as in the archived audits. Follow
the generated kit's README for an authorized temporary phone run.
