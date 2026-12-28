# Cost of converting reader output to canonical Core records

Each pass covers 71 actual reader responses for all 2,112 functions in
the 62 MCP sources. The measured commands parse 20,418,048 input bytes,
validate the compact vocabulary, recursively sort object fields, reject
duplicate keys and write 20,427,125 bytes including little-endian
64-bit lengths. This stage is a bottleneck on the measured AMD host.

| Logical CPU eligibility | HIA wall ms | Rust wall ms | C++ wall ms | HIA child CPU ms | Rust CPU ms | C++ CPU ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All 32 | 910.08 | 70.58 | 69.02 | 893.04 | 58.74 | 56.39 |
| 3 and 6 | 872.78 | 59.71 | 55.94 | 861.18 | 50.75 | 46.98 |
| Both blocks | 903.57 | 69.06 | 67.32 | 890.08 | 57.37 | 53.65 |

The table gives medians of sums over a complete pass. The median paired
wall ratios were 13.15 times Rust and 13.52 times C++. HIA was slower
on all 71 batches by median wall time. The child CPU gap is also large.
The exercise measures this record writer and includes command startup,
pipe transfer and process exit. It excludes compilation, the assembly
reader and later workspace stages. Other jobs ran on the same machine.
These 24 repeated passes do not represent 24 independent corpora.

## What was held fixed

The [HIA command](../hia_workspace_frontend/batch.hepta) uses the original
third-generation compiler. The [Rust](records.rs) and [C++](records.cpp)
implementations use static native builds, optimization level 3 and LTO.
All three use the same restricted ASCII dialect and bounded sizes. They
take compact reader output with the schema, module and functions fields
in order. They are not general-purpose JSON libraries.

Each block starts in a separate directory and recompiles all five images.
The [receipt](receipt.json) records their identities, flags, system load
and every batch. Each command passed the same 31 valid and 44 invalid
controls and a complete untimed warm-up. Every timed stdout was checked
byte for byte against an independently serialized reference. Refusals
require exit 2, empty stdout and empty stderr. All six tool permutations
occur twice per batch in each 12-pass block. The [5,112 samples](samples.csv)
include resource counters. The [summary](summary.json) also reports tails
and paired ratios. An invalid response aborts the entire measurement.

## Reproduction

Use the Linux x86-64 checkout d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9
for ROOT and a matching [G3 compiler](../hia_m3_agent/README.md).
Start in this directory with absolute paths, an unused output directory
outside both trees and two available CPUs from different physical cores.

```sh
python3 -IB measure_records.py --root "$ROOT" --compiler "$G3" --output "$FRESH" --cpus 3 6
python3 -IB analyze.py | cmp - summary.json
python3 -IB test_records.py
```

The last two commands audit the checked-in measurement independently of
a new run. A new run has its own clock samples and receipt digest.
