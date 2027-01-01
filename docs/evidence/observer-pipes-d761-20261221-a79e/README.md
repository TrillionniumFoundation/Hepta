# Observer pipe-transport candidate archive

Base commit: `d7618dafbc7d1b4e132bc8c53f0c44967fd70195`.

This branch archives an unintegrated candidate; it does not change the production
observer. Apply `candidate.patch` only to an isolated checkout of the stated base.
The patch changes exactly these three existing files:

- `.github/workflows/hia-core.yml`
- `tests/test_hia_selfhost_native_observer.py`
- `tools/hia_selfhost_native_observer.py`

The candidate uses a sealed input descriptor for bounded large frames and retains
stdout/stderr pipes. It preserves fresh sealed-image execution, the original
execution budget, original byte and source checks, and explicit failure capture.
Anonymous stdout/stderr files were rejected by an actual write/truncate/seek
counterexample and are not used by this candidate.

## Retained validation

The exact patched observer source and native test module completed 31 tests in
7.570 seconds, without skips. The complete test log is retained alongside the
patch. These are the original control results, not a claim that tests were rerun
after this archival commit.

A fixed-input names phase completed 257 checks before and after the candidate.
Actual request/response/stream bytes (excluding only the process-local shared
descriptor field and native elapsed field) and 886 binary artifacts were compared
byte for byte. The completion summary is retained in `completed-comparison.json`.

The recorded whole-phase timings were 20.502 seconds before and 20.904 seconds
after. The after recording wrapper additionally read and compared the retained
native bytes inside the timed phase. The before wrapper did not perform that read.
This asymmetric instrumentation cannot establish a performance gain or regression.
A new comparison must record both arms symmetrically and compare after timing.

The original raw before/after trees were lost when the execution host reset after
completion. The retained summary must not be treated as a reusable full receipt.
All independent non-clock receipt fields still need systematic comparison in a
new run. These observations do not qualify a fresh cold chain, a release pair, or
a performance improvement. The candidate is deliberately excluded from the P0
release integration pending a complete, unbiased follow-up result.
