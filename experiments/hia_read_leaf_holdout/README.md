# Token counting on previously untimed HIA programs

**The tuned HIA counter took 20.8–27.8% longer than the matched Rust
and C++ ports on repeated batches of the new source programs.** The
two generated cohorts also favored the ports. The tuned object improved
on the older HIA object in all four groups. The direction of the
cross-language result changed from the prior large-file experiment.

We found 76 qualifying original sources totaling 27,548 bytes, including
45 embedded programs. The largest contained 1,181 bytes. This is
evidence about short inputs. A large independent original-source test
remains open. The earlier measured files had median sizes of 100,580
bytes for Hepta and 102,859 for hepta-runtime. Repeating the new inputs
in a batch improves timer resolution and adds no independent programs.

## Population

[Preflight](preflight.py) fixed the [766 candidate records](inputs.jsonl)
and [group sizes and stream hashes](population.json) before timing the
new workloads. [The lock](freeze.json) covers the source selectors, both
harnesses, the manifests and inputs from earlier experiments. It is a
local reproducibility check with no third-party attestation. The
[previous tuned experiment](../hia_read_leaf_tuned/README.md) supplies
the counters and matched runner. Their source, object and runner
identities must agree on rebuild.

| Group | Candidates | Kept | Unique bytes | Tokens | Median bytes | Repeats per batch |
|---|---:|---:|---:|---:|---:|---:|
| Original text | 548 | 47 | 14,805 | 4,587 | 270 | 284 |
| New files | 37 | 29 | 12,743 | 4,155 | 337 | 330 |
| Rendered Core | 30 | 12 | 21,355 | 4,065 | 1,269.5 | 197 |
| Self-hosting fixtures | 151 | 20 | 40,753 | 13,220 | 582 | 103 |

[Source discovery](corpus.py) reads fixed Git blobs. The original text
search covers standalone `.hia` and `.hia.txt` files and complete literals
in Python, Rust raw strings, Markdown fences and JSON values containing
`hia-asm.v` in Hepta `8476a26` and hepta-runtime `307a80f`. Python uses
AST constants and skips interpolations. Two files, 42 Python literals
and three Markdown examples qualified. In the second group we considered
only newly added `.hepta` files in `experiments/hia_worker_public_f0/`
and `experiments/hia_store8_authoring/native/` at Hepta `68c5c5c`.

The final two groups are [generated text](generated.py). We rendered
actual hepta-runtime Core JSON with the pinned assembly renderer and
separately called existing Hepta self-hosting fixture constructors from
five pinned tools. The two largest inputs contribute 49.3% of rendered
bytes and 69.2% of fixture bytes. No fixture program is executed.

### Exclusions and checks

- Previous token experiments already examined all 411 Hepta and all 787
  runtime `.hepta` files at the original revisions. We exclude even
  runtime files omitted from previous timings. The previous 975 JSON
  documents, 160 generated programs and earlier boundary controls also
  supply exact-byte exclusions. The 142 HIA literals in the earlier
  Hepta JSON containers are excluded even after decoding.
- Each retained input passes the independent corrected lexical oracle
  and pinned verified Core assembler. We drop prior or repeated bytes,
  normalized bodies and matches under a simple whole-body abstraction
  of identifiers and numbers. A normalized body skips the header and
  blank lines, strips whitespace and replaces decimal digit runs.
- We reject any shared contiguous eight-line normalized window with
  the previous HIA programs, decoded prior JSON literals or other
  accepted programs. For a candidate shorter than eight lines we search
  for its whole body. This removed two 10–23 KB runtime sources and
  six 27–66 KB new files. We process groups in table order, prefer files
  to literals, then longer programs by line count, with stable location
  tie breaks. We also check all 108 retained Core digests for uniqueness
  and disjointness from 399 earlier available Core digests.
- These tests establish disjoint content under the listed rules within
  the recorded tokenizer experiments. They cannot exclude all semantic
  similarities, internal repetition, common idioms, or prior use for
  unrelated purposes. Short independent sources are easier to retain
  under the strict window filter. The selection does not model an
  application deployment distribution.
- The differential run checked 361 distinct streams, including two
  lexical failures, through the matched and ordinary builds, corrected
  lexer and Python oracle. The runners checked six foreign-buffer guard
  outcomes and the build repeated the original canaries. Malformed and
  duplicate cases never entered the timed cohorts.

## Paired elapsed time

The primary C runner is byte-identical to the matched SSE2 runner.
The comparison ports transfer the signed-range tests, carry register
and prefix population sum to Rust 1.95.0 and C++ with G++ 14.2, both
at optimization level 3 for generic x86-64. All six counters retain
their original ABI and semantics. We used logical CPU 8 on one Xeon
Platinum 8573C. Each sample uses one batch of at least 4 MiB with
separate input allocations. Each of 18 processes runs six balanced
blocks of six counters. [Raw samples](results/measurements.json)
include all 2,592 primary measurements with wall and thread clocks.

Times are median microseconds for one sweep through a group after
dividing by batch repeats. We first divide elapsed times within each
block, then take the median ratio within each process and finally the
median across processes. Values above one indicate more time for the
numerator. Ratios can differ from quotients of separate timing medians.

| Group | HIA µs | Rust µs | C++ µs | Prior HIA / tuned | HIA / Rust | HIA / C++ |
|---|---:|---:|---:|---:|---:|---:|
| Original text | 8.106 | 6.360 | 6.439 | 1.1093 | 1.2777 | 1.2606 |
| New files | 6.535 | 5.357 | 5.395 | 1.1056 | 1.2082 | 1.2199 |
| Rendered Core | 7.896 | 7.404 | 7.382 | 1.1975 | 1.0808 | 1.0627 |
| Self-hosting fixtures | 19.121 | 17.453 | 17.535 | 1.1317 | 1.1035 | 1.0983 |

| Group | HIA / Rust joint interval | Slower blocks | HIA / C++ joint interval | Slower blocks |
|---|---:|---:|---:|---:|
| Original text | 1.2398–1.3435 | 105/108 | 1.2146–1.3166 | 103/108 |
| New files | 1.1620–1.2569 | 100/108 | 1.1503–1.2486 | 107/108 |
| Rendered Core | 1.0332–1.1820 | 74/108 | 1.0124–1.0931 | 79/108 |
| Self-hosting fixtures | 1.0563–1.1437 | 90/108 | 1.0318–1.1430 | 81/108 |

The [post-run analysis](analyze.py) recomputes both sets of summaries
and [intervals](results/analysis.json). For the eight primary
paired wall-clock comparisons it uses order statistics 3 and 16 out of
18 processes. With independent process summaries sharing a continuous
median per comparison, the Bonferroni upper bound on family noncoverage
is 0.01050. Individual sign intervals use ranks 5 and 14 with nominal
coverage 96.91%. Machine load and frequency can be correlated over time.
These bounds apply to the specified runs and workloads on one machine.

## Independent host and total cost

[A separate C host](host.c) links the original counter symbols directly.
One counter runs per process on the same CPU. One packed input copy
remains resident. The [launcher](independent.py) collects 18 balanced
rotations of six counters in each group, each with one single-sweep
launch and one warmed repeated launch in alternating order. All 864
launches are recorded. Each launch validates the token sum. The first
sweep starts after input loading, without cache flushing. The repeated
measurement starts after one complete sweep.

| Group | First HIA / Rust | First HIA / C++ | Warm HIA / Rust | Warm HIA / C++ | Launch HIA / Rust | Launch HIA / C++ |
|---|---:|---:|---:|---:|---:|---:|
| Original text | 0.9197 | 0.9256 | 1.2280 | 1.2778 | 1.0157 | 1.0105 |
| New files | 0.8990 | 0.9092 | 1.2205 | 1.2265 | 1.0726 | 0.9730 |
| Rendered Core | 0.8644 | 0.8789 | 1.0666 | 1.0890 | 1.0287 | 1.0774 |
| Self-hosting fixtures | 0.9295 | 0.9324 | 1.0881 | 1.0835 | 0.9674 | 0.9480 |

The first inner sweep favored HIA. The repeated medians favored both
ports again. Single-sweep launches include Python subprocess overhead,
pipes, input loading, CPU pinning, counter work and teardown. Per-counter
launch medians for HIA and the two ports ranged from 1.16 to 1.55 ms.
All eight individual single-sweep launch intervals included one. These
data give no clear launch-inclusive advantage.

A complete collection took 36.10 s, including 1.28 s for the snapshot,
5.02 s for building the suite and canaries, 20.65 s for population
selection and 0.047 s for differential checking. These shared setup
costs precede timing. The total excludes initial preflight, result file
writing, replay and post-run analysis.

## Reproduction

Run from this directory with the [upstream dependencies](../hia_read_leaf_tuned/README.md#reproduction).
Use a checkout with Hepta history through `68c5c5c`, including `8476a26`
and `93bea8c`, and a runtime checkout with `307a80f`. Pass `--hepta`
with a separate checkout containing the later commits when needed.
Use the recorded toolchain and CPU 8 for replay. An absolute Rust
compiler path may be supplied through `--rustc`.

```sh
python -I -B preflight.py --runtime ../../../hepta-runtime
python -I -B holdout.py --runtime ../../../hepta-runtime --output results --replay
python -I -B analyze.py | cmp - results/analysis.json
python -I -B holdout.py --runtime ../../../hepta-runtime --output fresh
```

Replay rebuilds the binaries and sources, reruns differential checks
and verifies stored samples and summaries. The last command collects a
new series in a directory that must not yet exist.
