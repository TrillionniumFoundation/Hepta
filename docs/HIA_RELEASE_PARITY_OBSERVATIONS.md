# Retained release timing assessment

The repository keeps the original Rust comparison source and an independent
reader for the registered HIA release timing cohorts. The reader checks cohort
coverage, measured batch counts, sample types, medians and both tail statistics.
The native experiment's source, artifacts, functional behavior and execution
identity require their own evidence.

## Restored source and regression coverage

Commit `eeba471ff2ee24ba994c40b78220b9de3b093af9` deleted
`benchmarks/hia_native_ndu/kernel.rs` and the five test methods in
`tests/test_hia_release_parity_tail_gate.py`. The checked-in release protocol
continued to name that Rust file. At the audited `ad73e2a6` source, the tail test
module discovered zero tests.

This change restores the Rust file byte for byte from
`3ea2548b4cf3c5a5d0d6cb82baa351e39a045f4b`, Git blob
`8de8547ac37eb2a5ccb043022f428ce88ea4b3bb`. The original five test methods and
their cohort helper retain their complete AST. Their import now points to
`tools.hia_release_parity_assessment`, whose eight data functions retain the
original function ASTs from the same historical source. The module has only
standard-library imports.

The original regression with one slow holdout sample is particularly useful:
its median and p95 stay at 1.0 while p99 reaches 1.21. The registered tail limit
is 1.2, so all three comparisons must fail. A 1.20 sample remains admissible.
The original training-only failure and missing or duplicate request controls
are also restored.

Eight additional tests cover empty or repeated axes, overlapping training and
holdout inputs, relaxed or nonfinite thresholds, malformed scalar types,
incomplete sample batches, changed frozen work counts and the restored Rust
source identity. The complete current v3 miniature observation produces all
132 registered requests, 33 comparisons and 63 samples per backend and size.
These observations are synthetic data for exercising the assessment logic.

```sh
python -B -m unittest \
  tests.test_hia_release_parity_tail_gate \
  tests.test_hia_release_parity_assessment -v
```

The preserved first execution ran 13 tests successfully, with no skips. Source
provenance, that original result and both captured streams are under
`docs/audit/evidence/performance-reproducibility-ad73/`.

## Meaning of the comparison gate

The existing protocols require HIA's median time ratio to be at most 1.1 and
both p95 and p99 ratios to be at most 1.2 against every C, C++ and Rust baseline
at every registered size. A passing result can therefore include HIA running
10% slower at the median or 20% slower at a tail. This gate measures the
registered tolerance; it does not establish a speed advantage.

For the current release cohort, p99 is the maximum of 63 batch observations
per backend and size. Each batch contains 64 kernel calls. This statistic
describes observed batches rather than a per-call or application-service tail.
The input remains one owned-byte fill/checksum workload.

`assess(rows, specification(build_profile))` checks the registered numerical
observations. Its `native_batch_work_identity_checked` field means the rows'
integer call and sample counts match the registration. A caller must separately
bind actual binaries, source, tools, correctness/refusal results and complete
execution records before using observations as native evidence. The function
continues to return `broad_rust_performance_parity_established=false`.

## Remaining reproducibility work

The historical native experiment runner and its build/measurement dependencies
were also removed in the cleanup. This change restores the comparison source
and offline assessment, while a complete new native campaign still requires
a source-bound build and execution plan for the current Core product. The
original protocol JSON files and all historical performance observations keep
their existing bytes and conclusions.
