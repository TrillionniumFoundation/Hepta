# Length-based selection for the HIA token counter

**The length policy reduced repeated elapsed time by 12.5% on 16 new
generated HIA programs and by 23.5% on 29 held-out source files** against
the frozen HIA profile. The new Rust and C++ ports still finished first
on both cohorts. The measured HIA costs on the new programs were 9.8%
above Rust and 7.2% above C++. Across the 29 files they were 5.1% and
3.0% higher, with the adjusted intervals crossing parity.

The selector uses only input length. The 64–1,023 byte range was fixed
from training bins. Its endpoints remain open optimization questions.
The same machine and short corpus sizes limit transfer to other workloads.

## What runs

[The HIA source](masked.hepta) is assembled to verified Core. The
[generator](model.py) derives it from the earlier two-word HIA program,
preserving the corrected grammar including `*`. Three changes affect
real execution.

1. After a clean 16-byte word with 1–15 bytes left, read the last 16
   bytes within the original loan and mask positions below the advanced
   cursor. The first live lane has an in-word predecessor, including
   when a name crosses the boundary. The source masks both possible
   stops and token starts. On a stop the scalar path resumes at that
   exact byte. Shorter inputs still have a scalar path.
2. The HIA punctuation predicate uses mask 123 and equality to 58 for
   both `:` and `>`. The [opt-in lowering](overlap.py) uses a local
   vector constant pool, an explicit high-bit stop for non-ASCII input
   and two running half-word population counts. Clean windows use SSE2
   PSADBW and PADDQ. A stopped word still uses the bounded prefix count.
   The final partially active window retains the seven-bit projection.
3. A [single entry](entry.py) emits extent, zero length, null and
   unsigned pointer overflow checks ahead of the body. It preserves
   stack probes, save slots and the u32 result. It is compared with the
   standard foreign wrapper around the same vector profile.

The [agent](agent.py) derives [plan.json](plan.json) from the locked
[training observations](selection.json). It accepts a candidate only if
all bins have lower paired median time than the old HIA object and the
pooled savings reach 5%. It minimizes the pooled ratio. The chosen
`entry_sum` had ratios of 0.6736, 0.7126 and 0.8658 in ascending bins and
0.7193 across the pooled training stream. This rule summarizes local
engineering choices after exploration. It has no independent timestamp.

A 38-byte dispatcher uses the direct x86-64 encoder and ELF writer.
Unsigned `length - 64 <= 959` selects the new object. All other values,
including wrapped large lengths, select the exact earlier object. The
dispatcher issues one of two direct calls without reading input bytes
or modifying its arguments. The [build checks](native_trials.py)
validate the original matched runner, bind both image hashes to the plan,
check callee identities in the linked dispatcher and preserve the earlier
object as a separately timed control. The dispatcher's two dependencies
are experimental HIA objects. No production ABI or default emitter is
changed.

| Implementation | Text bytes | Frame bytes |
|---|---:|---:|
| Frozen HIA | 4,284 | 2,464 |
| New HIA single entry | 4,689 | 3,840 |
| Same profile with standard wrapper | 4,811 | 3,840 |
| Plain register-based read leaf | 12,610 | 3,840 |
| Ordinary direct emitter | 22,647 | 3,840 |

The dual-image policy uses 9,011 text bytes before linker padding.
One collection spent 0.090 s on ordinary emission and 0.279 s building
the selected image, including its additional validation. These times are
nested in the 6.17 s build of the complete comparison suite. Full
collection took 97.45 s, including 0.94 s for snapshot creation, 28.35 s
for corpus regeneration and 4.13 s for the differential checks. This
excludes offline training, replay, proof runs and result file writing.

## Evaluation sets

Only the 47 original text programs from the
[previous short-input experiment](../hia_read_leaf_holdout/README.md)
entered profile selection. The [training driver](training.py) groups
them into 64–255, 256–511 and 512–1,023 bytes with 20, 23 and 4 programs
respectively. The observed range is 114–968 bytes. The bins extrapolate
slightly beyond that range. The final schedule rotates the eleven
implementations in both directions, using thread time from 22 paired
rotations. The [development observations](development/) retain the
earlier training-only trials. Their candidates and compiler ports
evolved during exploration. Only the final selection is consumed.

[Three additional pinned self-hosting tools](cohort_extra.py) supplied
30 parameter, chain and flow fixtures after candidate selection. All
assembled. Three matched a prior abstract shape and eleven shared a
normalized eight-line window. [Sixteen survived](additional.jsonl),
totaling 10,519 bytes and 3,357 tokens, ranging from 319 to 1,426 bytes.
These are new generated texts in the tokenizer experiments. Their
construction depends on the existing Hepta project. The generator
records, previous populations and complete short counter code were
[locked](freeze.json) before the completed timing run.

| Cohort | Inputs | Bytes | Calls to short profile per sweep | Bytes routed short |
|---|---:|---:|---:|---:|
| Additional generators | 16 | 10,519 | 13 | 6,780 |
| Held-out source files | 29 | 12,743 | 28 | 11,562 |
| Rendered Core | 12 | 21,355 | 5 | 1,832 |
| Earlier fixtures | 20 | 40,753 | 17 | 9,351 |
| Historical Hepta | 411 | 50,109,325 | 9 | 3,893 |
| Training stream | 47 | 14,805 | 47 | 14,805 |

The 29 files, rendered Core and earlier fixtures had prior measurements
with other profiles. Their timings did not enter this selection.
The historical set protects the established workload. Its 402 longer
files use the frozen object. Previous work tuned that object on historical
data. The remaining gap includes a lack of new large, independent raw
sources. Initial harness checks caught a module name collision and a
hardcoded summary label in the secondary host. The interrupted run
produced no adopted series. The corrected harness reran all groups.

## Eight-way repeated comparison

The [native ports](peers.py) apply the same last-word masks, `>`
classification, raw high-bit stop and clean-word reductions to both
Rust and C++. The carry pair accumulates two running sums. The suffix
pair reduces each clean word separately. The earlier port pair is kept
unchanged. Each language retains its scalar handling. The compiler
ports use the corresponding optimization at every applicable length.
The HIA dispatcher uses the prior HIA object outside its training bins.
All counters receive the same inputs, ABI and checks.

The table gives elapsed time of the HIA dispatcher divided by the named
counter's elapsed time within each block. Values below one favor HIA.
The new matched controls are the carry pair.

| Cohort | Frozen HIA | Rust carry | C++ carry | Rust suffix | C++ suffix | Prior Rust | Prior C++ |
|---|---:|---:|---:|---:|---:|---:|---:|
| Additional generators | 0.8749 | 1.0984 | 1.0721 | 1.0765 | 1.0553 | 0.9819 | 0.9626 |
| Held-out source files | 0.7649 | 1.0507 | 1.0295 | 1.0467 | 1.0192 | 0.9087 | 0.8881 |
| Rendered Core | 0.9470 | 1.1695 | 1.1046 | 1.1332 | 1.0854 | 1.0339 | 0.9876 |
| Earlier fixtures | 0.9565 | 1.2589 | 1.2422 | 1.2285 | 1.2169 | 1.0425 | 1.0257 |
| Historical Hepta | 0.9876 | 0.9400 | 0.9317 | 0.9576 | 0.9340 | 0.9253 | 0.9285 |
| Training stream | 0.7375 | 1.0993 | 1.0630 | 1.0873 | 1.0405 | 0.9177 | 0.9167 |

| Cohort | HIA µs per sweep | Joint interval vs frozen HIA | Joint interval vs Rust carry | Joint interval vs C++ carry |
|---|---:|---:|---:|---:|
| Additional generators | 3.935 | 0.8199–0.9199 | 1.0169–1.1399 | 1.0482–1.1311 |
| Held-out source files | 5.002 | 0.7186–0.8295 | 0.9759–1.1541 | 0.9552–1.1279 |
| Rendered Core | 7.732 | 0.8995–1.0233 | 1.0795–1.2627 | 1.0240–1.1980 |
| Earlier fixtures | 18.711 | 0.8999–1.0031 | 1.1805–1.3123 | 1.1209–1.2976 |
| Historical Hepta | 29,194.630 | 0.9115–1.0401 | 0.9166–0.9959 | 0.9045–1.0045 |

[The primary host](study.py) uses separately allocated records repeated
to reach at least 4 MiB per sample. Each of 16 processes measures eight
Williams blocks of eight counters. All 6,144 wall and thread samples
are in [the raw record](results/measurements.json). Each ratio is the
median of 16 process medians of eight paired observations. Marginal
medians can give different quotients. Individual sign intervals use
ranks 4 and 13 with 97.87% nominal coverage. The [post-run analysis](summary.py)
also reports ranks 2 and 15 across 15 comparisons with a Bonferroni
family noncoverage bound of 0.007782. The assumptions are independent
process summaries with a common continuous median for each endpoint.
Processes on one machine may share load and clock effects. The intervals
describe timing uncertainty on the listed inputs.

## First sweep, repeated calls and entry costs

An independent packed-input host launches one counter per process.
Eighteen paired rotations each alternate a single-sweep launch with a
separate warmed launch. A first sweep begins after input installation
with no explicit cache flush. Warm calls follow one complete sweep.
The startup column includes Python process launch, pipe transfer,
affinity, execution and teardown. [The summaries](results/summary.json)
cover 4,968 launches across the compact, emitter and entry schedules.

| Cohort | First HIA / Rust | First HIA / C++ | Warm HIA / Rust | Warm HIA / C++ | HIA launch ms |
|---|---:|---:|---:|---:|---:|
| Additional generators | 0.8523 | 0.8583 | 1.1004 | 1.1081 | 1.238 |
| Held-out source files | 0.7765 | 0.7926 | 1.0400 | 1.0168 | 1.085 |
| Rendered Core | 1.0064 | 0.9841 | 1.1611 | 1.1264 | 1.404 |
| Earlier fixtures | 1.1164 | 1.1202 | 1.3069 | 1.2868 | 1.255 |

All individual launch-inclusive comparisons to the carry ports included
one. The first inner sweep favored HIA on the two short cohorts. The
warmed medians favored the carry ports across the four evaluation
cohorts. The independent host also ran the short image directly at every
length. Its 14.12 µs warm median on earlier fixtures compared to 18.67 µs
through the length policy. The current upper cutoff can cost throughput
when a few long inputs dominate the batch.

A separate schedule runs the same new Core with all four HIA lowering
and entry choices, using a 64 KiB target to bound the slower ordinary
emitter's runtime. Times are warm medians in µs per unique sweep.

| Cohort | Ordinary direct | Plain register leaf | Vector wrapped | Vector single entry |
|---|---:|---:|---:|---:|
| Additional generators | 24.325 | 16.590 | 3.456 | 3.443 |
| Held-out source files | 31.308 | 21.363 | 4.579 | 4.538 |
| Rendered Core | 46.926 | 32.982 | 5.892 | 5.876 |
| Earlier fixtures | 93.326 | 61.463 | 13.566 | 13.489 |

Entry diagnostics repeat a single identifier of each length.
The zero-length call measures the empty contract and dispatch path.
Other lengths include the corresponding amount of real tokenization.
These rows show nanoseconds per call.

| Bytes | Policy | Direct short | Wrapped short | Frozen HIA | Rust carry | C++ carry |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 6.43 | 1.77 | 6.10 | 5.74 | 1.95 | 1.67 |
| 15 | 38.18 | 36.36 | 37.14 | 37.47 | 13.52 | 14.35 |
| 16 | 10.90 | 6.40 | 7.38 | 10.19 | 5.29 | 7.03 |
| 63 | 30.38 | 15.61 | 16.88 | 28.44 | 14.17 | 17.97 |
| 64 | 15.00 | 14.27 | 15.15 | 22.04 | 13.52 | 17.33 |
| 1,023 | 217.32 | 216.72 | 217.41 | 270.22 | 207.96 | 226.57 |
| 1,024 | 265.34 | 215.93 | 216.45 | 302.25 | 207.58 | 226.70 |

The scalar path below 16 bytes remains expensive. Future changes to
the cutoffs or tiny-input path will need separate training and fresh
evaluation. These diagnostics did not influence the measured policy.

## Checks and reproduction

The differential harness compared twelve counters on 213,595 inputs
across five suites, including 162,114 lexical rejections. Test rows can
repeat. In addition to the prior controls, all 256 byte values appear
at every active position in final widths 1–15 after three distinct
prefix patterns. The suites include the one-MiB limit and guard status
checks. Seven new ABI and guard-page runs each passed 1,545 calls.
Five changed program or plan attempts were rejected.

[Local proof checks](evidence.py) decode the selected text, check guard
shapes and vector constants and compare both classifiers with verified
Core and scalar predicates. The [record](results/evidence.json) holds
46 satisfiable-premise bit-vector queries with 190 claims and no
satisfying disagreement, plus three rejected instruction mutations.
They cover local properties of routing, masks, counts, reads and carry.
The decoder, scalar contracts and selected instructions are assumptions.
Whole-program correctness, foreign pointer validity and deployment
safety remain outside this evidence.

The recorded host used logical CPU 8 on an Intel Xeon Platinum 8573C
running Linux x86-64. Use Python 3.12, Z3 4.15.4, Rust 1.95.0,
GCC/G++ 14.2 and binutils 2.44. The native controls target generic
x86-64 at optimization level 3. Follow the [upstream checkout requirements](../hia_read_leaf_holdout/README.md#reproduction)
for Hepta history through `68c5c5c` and runtime `307a80f`. Both
`study.py` and `training.py` accept `--hepta` for a separate checkout and
`--rustc` for an absolute compiler path. Run here with the indicated
repositories available locally.

```sh
python -I -B agent.py | cmp - plan.json
python -I -B evidence.py | cmp - results/evidence.json
python -I -B study.py --runtime ../../../hepta-runtime --output results/measurements.json --replay
python -I -B summary.py | cmp - results/summary.json
python -I -B study.py --runtime ../../../hepta-runtime --output fresh.json
python -I -B training.py --runtime ../../../hepta-runtime --output new-training.json
```

Replay rebuilds the images and inputs, reruns correctness checks and
recomputes the statistics. The last two commands collect independent
timings in new files. Profile selection for this series stays bound to
the recorded training data.
