# Read-only cross-run stability audit of #1978

Immutable source: [#1978](https://github.com/TrillionniumFoundation/Hepta/pull/1978), head `c58d18731ec23383633a40832aecb19a8f9e9665`. This independent descriptive analysis consumes the four original compact timing/report files, verifies both compressed and decompressed SHA-256s, exactly reproduces 5,472 per-round CPU/wall reference/HIA ratios across the two runs (57 graphs × 12 rounds × 2 references × 2 runs × 2 metrics), and checks all 4,104 original samples, all six balanced three-arm orderings per graph, checksums, counts and matching compiler/input identities. No HIA, C++ or Rust code is compiled or executed in this audit. No timings are removed.

## Results

Each graph is classified by the median reference/HIA ratio of its 12 matched rounds (>1 favors HIA). The two campaigns are reported separately rather than treating 537,919,488 timed calls as independent statistical replicates.

| CPU comparison | Wins on both runs | Losses on both | Changed sign |
|---|---:|---:|---:|
| C++ | 9 | 33 | 15 |
| Rust | 6 | 41 | 10 |

Only **2 of 57 graphs** won against both tuned references on both runs. **29 of 57** lost to both references in both runs; the remaining **26** were mixed or tied. Wall-time classification gives exactly the same counts. The chain family contributes 21 of the 29 persistent dual-comparator losses, across 24 chain graphs. Its median graph CPU ratios versus C++ were 0.690 and 0.698; versus Rust 0.735 and 0.711. The ten pressure graphs contribute 6 persistent dual-comparator losses. These categories indicate finite workload coverage, not a diagnosed causal performance mechanism.

Equal-graph-weight geometric means of paired graph medians (not the original aggregate-round median):

| comparator | Run 1 | Run 2 |
|---|---:|---:|
| C++ / HIA | 0.8766 | 0.8611 |
| Rust / HIA | 0.8476 | 0.8336 |

This is not a new benchmark campaign, universal superiority, or production acceptance. There is only one fixed host, two repeats, a nonrandom finite corpus and a shared timing harness; a confidence interval that treats each timed call or graph as an independent random sample of general workloads would overstate the evidence. For genuine broader performance qualification, retain all reference comparators and negative workloads, lock semantics and workload roster before measurement, and record independent host-level and application-level runs. Keep these finite synthetic graphs distinct from actual end-to-end workloads.

## Reproduce the audit

From this experiment directory, with the existing `compact/` archives at the exact source identity above:

```sh
python -m unittest -v test_audit_perf_stability
python audit_perf_stability.py > /tmp/hia-perf-stability.json
cmp stability.json /tmp/hia-perf-stability.json
```

Six test cases passed (complete result and five negative data controls). Repeated report generation was byte-identical. This only reads historical numeric/timing data. No source gate, runtime service, mapping policy or executable artifact is changed.
