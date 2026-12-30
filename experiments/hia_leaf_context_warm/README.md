# Second holdout with resident HIA and native controls

The [first holdout](../hia_leaf_context/README.md) found a false positive on
a hot histogram. The [second proposal](frozen.py) declines every histogram.
It keeps the first resource and cold-build gates. For JSON marking it
additionally requires at least 1 MiB, chunks of at least 1,024 bytes, an
opening array or object delimiter and 16 to 512 punctuation bytes in four
256-byte windows. This density test is only a hint. It cannot establish JSON
validity or authorize code.

The policy, nine new input generators and order were frozen together under
SHA-256 `a7db16c5e806f3b75c53886c08716b4643f98d53b4f627b85858f4a853cbb262`
before generating any second-round inputs. The [audit](audit_warm.py)
recreates every batch and rejects a digest previously used by either the
original training corpus or the first holdout. No weights or thresholds
were adjusted against this second set.

## Findings

For the three inputs that selected paired HIA, dispatch took 0.4596 times
the time of fixed HIA tables and 0.9971 times the time of fixed paired HIA.
It beat fixed paired HIA in only seven of 14 rounds. For **all five JSON
batches with sufficient mapping budget and resident images**, including
declined cases, dispatch took 0.7207 times the time of tables and **1.3413
times the time of fixed paired HIA**. It beat the latter in four rounds.
Against the lowest-median fixed arm on this group, Rust with paired
transitions, the ratio was 1.3938 with one win. These group comparisons
sum one complete batch of each included input per round, then take the
median of within-round time ratios. They are descriptive summaries of
this workload mix.

The [record](results.json) retains all 945 calls. Each row below uses
14 measured rounds. Ratios divide the elapsed time of dynamic dispatch
by the corresponding direct arm in that round. Parentheses count rounds
below one. The fixed HIA candidate is paired for JSON and lanes for the two
histograms. The strongest external control is the lowest-median fixed arm
among matched and wider C++ and Rust implementations for that input. This
hindsight choice favors those controls.

| Input | Decision | Choice µs | / tables | / candidate | Strongest external | / external |
|---|---|---:|---:|---:|---|---:|
| nested | paired | 76.64 | 0.4807 (14) | 1.0542 (6) | Rust paired | 1.0680 (6) |
| unicode | paired | 74.10 | 0.4879 (14) | 0.9650 (8) | C++ paired | 0.9505 (9) |
| numbers | paired | 78.51 | 0.4414 (13) | 0.9150 (8) | Rust paired | 0.9727 (8) |
| one-string | density | 76.49 | 1.0599 (4) | 2.2140 (2) | C++ paired | 2.0758 (1) |
| small | short chunks | 35.68 | 1.0016 (7) | 1.3946 (1) | Rust paired | 2.3647 (0) |
| tight | mapping | 33.00 | 1.0512 (5) | 1.8174 (1) | Rust paired | 2.1122 (0) |
| unbuilt | build cost | 51.46 | 0.9801 (8) | 2.3710 (0) | C++ paired | 2.2534 (0) |
| one-bin | histogram | 48.02 | 1.0208 (6) | 1.1344 (4) | C++ matched | 0.9615 (8) |
| mixture | histogram | 46.07 | 1.0495 (3) | 1.0870 (5) | C++ four-way | 1.1629 (3) |

The density gate missed a fast case with one long string. A seven-byte
chunk regressed in the first holdout, while rejecting 13-byte chunks in this
holdout missed a gain. The one-bin histogram also favored the four-way
implementation here despite the first hot-input result. The inputs, chunk
sizes and timing protocol changed, so the difference has no single
established cause. A general-purpose dispatcher needs independent target
measurements before deployment. These results support keeping automatic
promotion off.

## Measurement boundary

One Linux x86-64 process pinned to CPU 5 preloads the registered, digest-checked
images on the same shared AMD EPYC 9V74 host. The [harness](warm.py) uses
one outer monotonic clock on both direct and dispatched calls. It covers
the live decision when applicable, image lookup, Python-to-C call, the
[common native loop](batch.c), every transition, every write and chunk return.
The clock reading for choice duration is inside that interval. It is never
added a second time. Python selects only named resident entries. No remote
model, tool service or runtime endpoint participates.

Inputs, prefaulted storage, initial output clearing and the registry exist
before the timed interval. Resetting storage, checking every output byte,
return word and two 64-byte canaries, loading and building are outside it.
The tight and unbuilt contexts simulate resource denials. Their forced
controls remain resident for comparison and spend no build time in the
interval. The cost gate reuses the separately observed cold samples from
the [first run](../hia_leaf_context/results.json). It assumes no future reuse.

Seven arms each had one warmup per input and 14 measured calls. Every arm
appeared twice in each position. Every ordered pair of distinct arms was
adjacent twice within rounds. The 882 measured calls had zero recorded page
faults and 57 involuntary context switches. All observations are retained.
Small gaps between arms using the same code have no demonstrated significance.
No speed, memory safety or profitability guarantee follows.

## Replay

Use the same toolchain and CPU as the first experiment to reproduce the
pinned registry. The offline audit verifies the recorded digest, regenerates
the data, reconstructs all choices, checks order and timing fields and prints
medians and paired comparisons for all seven arms.

```sh
python3 -IB experiments/hia_leaf_context_warm/test_warm.py -v
python3 -IB experiments/hia_leaf_context_warm/audit_warm.py
out=$(mktemp -d)
taskset -c 5 python3 -IB experiments/hia_leaf_context_warm/warm.py "$out/fresh"
python3 -IB experiments/hia_leaf_context_warm/audit_warm.py "$out/fresh/results.json"
```
