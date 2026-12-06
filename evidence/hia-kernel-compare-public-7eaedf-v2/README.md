# Public source 7eaedf: complete finite kernel comparison

Executed source: `7eaedf009edb171847f859cd57a4a247e9fd2661`, tree `f196cf96a59ce126c989aae0b9f382cc07d0bc19`, sole parent `8d722678bec9c7d55c5b30b2e94015191ef65204`.
This evidence-only delivery does not change the executed source.

The original, unchanged v7 runner completed all 2,281 cells / 47,901 samples.
The added v8 completed all 1,800 cells / 37,800 samples: 4,081 / 85,701 total.
The frozen independent current-host reader then checked the complete records,
raw output files, proof queries, compiler identities, final ELFs, loaded RX
sections, imported implementations and reconstructed reachable CFGs. All 556
predeclared primary pairs met the x86-64-v4 common ceiling; all 1,800 added cells
qualified. No cell was selected for retry or removed from these files.

## Method and scope

The named host was pocket4, AMD Ryzen AI 9 HX 370, Linux x86_64, CPU affinity 0.
Affinity is not exclusive CPU ownership. The new comparisons reuse the exact
same allocated source/destination addresses within each scenario for HIA, C,
Rust, GCC C++ and Clang C++. Input reset, prefault and controls are outside the
timed kernel interval. Three warmup batches precede 21 measured batches;
scenario and per-batch arm order use frozen shuffle seeds. The original v7
domain remains independently visible and is not relabelled as this new arena.

Both C++ implementations use actual standard algorithms and `-O3 -march=native
-std=c++20 -fopenmp-simd -fPIC -shared -fno-exceptions -fno-rtti`.
GCC is 15.2.0; Clang is 21.1.8. Final binary, compiler, assembler and linker hashes
are in SUMMARY.json. The source and proof budgets remain 120 seconds per ordinary
command and 60,000 ms per proof. All original query and command files are retained.

The ISA claim is a verified common ceiling for the declared reachable CFG with
explicit fatal-error tails excluded and measured input behavior checked. Actual
memcpy/memmove IFUNC and fatal-import GOT targets were bound to same-process
dlsym and loaded images. Whole language semantics are not proved. A common
x86-64-v4 ceiling does not mean that each HIA SSE2/AVX2/AVX512 arm and every native
compiler use identical instruction subsets.

The historical ai395-specific reader is not qualified on pocket4. Its source,
protocol and runner were preserved; the separately frozen current-host reader
checks all applicable original source, query, object, input and result bindings.
This is component evidence. It does not qualify Agent/NDU behavior, a common
installed package, production deployment or all programs in any language.

## Fixed comparison results

Each number is the geometric mean of HIA median time divided by the named
reference median time across that mode's fixed scenarios. Lower is faster.
Scalar has 1 scenario, sum 23, zero 23 and copy 92. All 556 individual pairs,
including losses, are in FIXED-PRIMARY-PAIRS.json.gz. Near-one differences are
not statistical significance claims.

| Mode | C | Rust | GCC C++ | Clang C++ |
| --- | ---: | ---: | ---: | ---: |
| scalar | 1.001327 | 1.192241 | 1.000232 | 0.999847 |
| sum | 0.324025 | 0.519266 | 0.165591 | 0.517748 |
| zero | 0.947210 | 0.908077 | 0.668782 | 0.703983 |
| copy | 0.785911 | 0.820024 | 0.803835 | 0.842717 |

HIA has higher medians than Clang C++ in 6/23 sum, 5/23 zero and 10/92 copy
scenarios; against GCC C++ it has higher medians in 4/23 zero and 11/92 copy
scenarios. The scalar median is about 19.2% higher than Rust. These outcomes
remain in the complete sample files.

## Cost and retained failures

Successful full measurement: 675.399893585 seconds. Final independent readback:
24.985940076 seconds. Their sum is 700.385833661 seconds. Nested command and
worker times are components of those parent intervals and must not be added a
second time. The 26 recorded setup/control/source/measurement/readback/analysis
owner intervals sum to 765.516 seconds; they span 4,528.198 seconds from first
start to last terminal. These are wall-clock observations, not CPU or model cost.
Authoring, orchestration model cost, publication idle time and production
deployment cost remain unmeasured. Zero deterministic campaign model requests
does not imply zero authoring or orchestration cost.

The ledger retains both component failures (an unclassified multibyte NOP,
then a Rust fatal thunk followed into padding), their fixes and the final 17
passing component controls. Public checkout first missed a sparse docs path;
an attempted sparse-add option was rejected; the first actual full campaign
then failed before any native sample because a tracked ABI file was absent.
Standard sparse-checkout disable and byte/blob/mode verification of all 9,000
physical files preceded the separate complete v2. No failed report was changed.
A readonly progress launch also remained launch_unknown; it is not a measured
campaign or a proven execution and is recorded separately in ATTEMPTS.json.

## Files and reproducibility

ORIGINAL-V7-SAMPLES.json.gz and ADDED-V8-SAMPLES.json.gz contain every sample in
recorded order. Public live addresses are projected to modulo-4096 alignment
and source/destination displacement; the original exact addresses and byte
captures remain in the private archive. READER.json holds the independent
reader outcome; ATTEMPTS.json holds sanitized owner receipts and failures;
SUMMARY.json contains costs, fixed groups, source and final-image pins.

The private archive is 5,025,404 bytes, SHA256 `eb73436bd13cfa55567df4a74ea324202f442b2f0a729c663dca062e1beb973c`, with 8,076 members.
project_public.py checks its full hash and every manifest member before emitting
this whitelist. Reproduction consumes private evidence and makes no native call:

```text
python3 project_public.py --raw-archive PRIVATE.tar.xz --output fresh-public-dir
```
