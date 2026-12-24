# Finite global HIA machine-plan portfolio: actual benchmark and actual NDU advisory

This explicitly selected experiment uses the existing proof-gated x64
scalar-module plan API, without any default change or automatic code adoption.
Six exact unsigned wrapping affine leaves compute x*k+y for k=3,5,10,17,63,65537.
The author supplies two instruction sequences per leaf: strength reduction with
register LEA/add/sub shifts-by-doubling, or fixed-constant register multiply.
Every candidate is independently verified before create-only publication.
No source/instruction limit or target privilege is expanded.

Actual preparation, independent full loaded-symbol readback and ABI tests:
- Two uniform six-function alternatives plus exactly one mixed local-choice
  object produced by the original proof-gated API; structurally legal wrong
  leaf refused object publication.
- Actual generic HIA Direct, GCC 14.2 -O3, Rust 1.95 -O3 as matched source
  baselines. The original independent SysV full-RAX/callee-save/stack harness
  tests 4,145 common cases per function per alternative: **149,220** calls.
- First test observer expected zero for successful original check_entry;
  original actual observer returns 1. This observer-only mistake was retained
  and corrected; all tests were rerun, no producer or proof change.

In the first train-per-leaf/held-out experiment the selected mixed object
did not outperform the uniform multiply plan; measured held-out thread
CPU median ns/call: ordinary 6.239, strength 2.399, multiply 2.048, mixed
2.179, GCC 2.118, Rust 2.231. Shared Dot host and finite sampling: not a
general speed ranking.

## Actual finite global portfolio

Enumerate all 2^6 = 64 complete plans. Every one independently produced
a proof-gated ET_REL and actual linked image. Exact loaded complete text
is checked against each approved object, and every candidate ran the same
131 ABI/value cases per function: **50,304 actual calls**, no difference.
Training uses seven randomized-order actual complete six-call chain rounds;
all variants' returned checksums are identical, and selection uses the
training median only. Held-out uses 11 distinct fresh seeds and complete
six-call chain, no selection lookahead.

Point-estimate global selection: `portfolio-39`, 36.37% of training ordinary
median CPU. The held-out medians (ns per call) do NOT show universal outperformance:

| variant | held-out CPU ns/call |
|---|---:|
| existing ordinary HIA | 5.837 |
| all strength | 2.360 |
| all multiply | 2.232 |
| original train-per-leaf mixed | 2.182 |
| training-global selected portfolio-39 | 2.238 |
| GCC 14.2 -O3 | 2.153 |
| Rust 1.95 -O3 | 2.123 |

These are one actual finite workload run, not a statistical superiority claim.
The global training choice was not best on held-out. This directly exposes the
cost of noisy selection and possible layout/interference differences: an
authoritative proof ensures semantics, not profitability. Future work should
use fresh independent workload strata and robust statistical selection before
adoption. No negative or favorable result is suppressed.

## Actual NDU macro advice

The original corrected Rust recursive provider and actual native HCL2 full
selected response (#1456, exact selected image) each received two new complete
requests generated from training-only 64-plan measurement evidence, plus
abstain and an artificially optimistic unverified shortcut:

- explicit point estimate (zero modeled uncertainty);
- bounded empirical dispersion model, explicitly not probability.

Both actual native responses reproduced the entire original semantic JSON
bytes under the exact selected HCL2 provider identity. Both original and HCL2
recommended portfolio-39, the training minimum, and hard-rejected the
unverified shortcut. The independent held-out data above is **not** used in
the request and shows why even globally measured advice is not proof of
universal optimization or authorization to adopt.

## Reproduce

Use the reviewed exact Core #1441 source with the original proof plan API
and Python environment/solver, local GCC/cc/ld and Rust 1.95 toolchain.
For actual NDU reuse the immutable selected HCL2 target and exact verified
original corrected Rust provider from the earlier source evidence. The two
physical build paths are explicit parameters; no ordinary provider selection.

```sh
python3 -B prepare.py /absolute/Hepta /absolute/new-initial-fixture /absolute/rustc
python3 -B measure.py /absolute/Hepta /absolute/new-initial-fixture
python3 -B global_portfolio.py /absolute/Hepta /absolute/new-initial-fixture /absolute/new-global-fixture
python3 -B ndu_global.py /absolute/Hepta /absolute/new-global-fixture /absolute/exact-HCL2-target-fixture /absolute/exact-original-bridge-checkout /absolute/original-identity.json /absolute/original_raw_oracle.py /absolute/new-ndu-fixture
```

Candidate inventory retains exact private raw proof-receipt hashes; each raw
receipt includes its local output path and thus that hash is a measured
custody fact, not a path-independent reproduction identifier. Selected proof
projections omit only private output paths, while preserving raw receipt SHA,
actual object/plan and complete independent proof obligations. Timing and
choices are measured outcomes; replay can produce different rankings.
