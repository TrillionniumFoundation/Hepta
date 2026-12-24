# Native one-organ original NDU evaluation digest (bounded HIA experiment)

This closes the original corrected one-organ, zero-tolerance,
no-scalarization **evaluation digest** numerical/serialization component
using typed HIA v9 machine code and the repository's unchanged native HIA
SHA256 author; it composes the prior actual native path, exact abstain
guard, rank and recursive receipt. The original corrected Rust provider
is the independent comparison oracle, not the selected implementation.

Exact upstream commit: `8e52e1187f47f6d4edc8d942fc7cb7eca4bc447d`.
Scoped original source bytes:
- `codex-rs/hepta-ndu/src/evaluator.rs`: SHA256
  `910644ee9c4e90e6859dc746c8a441424909fff68e55a070b7827724a0c3df81`
- `codex-rs/hepta-ndu/src/evaluation_digest.rs`: SHA256
  `9c22395f12e5882be7107a5ac21fd6356a7165ea825373819007e020db065d10`
- `tools/hia-ndu-bridge/src/main.rs`: SHA256
  `2e38ff605c1677d2e1e855a038734680441b9f0179f7999edcff9b5782061b51`

The source author generates deterministic canonical HIA assembly; it is
not a runtime serializer. Validate the generated source with
`python -B experiments/hia_ndu_q32_evaluation_digest_20261224/generate.py --check`.

## Ownership and actual native stages

The explicit experimental borrowed-buffer profile uses a 131072-byte
extent cap for each frame loan. All input buffers remain immutable and
live; all output allocations are distinct and exact extent. The existing
SHA author is explicitly selected up to its frozen 1 MiB caller extent.
The test owner serializes the original outer request JSON and freezes
those exact bytes before hashing. No claim that the HIA program parses
JSON, authenticates provenance, or controls the production slot.

The independent host oracle only checks selected native outputs. Actual
native HIA SHA computes exact original request digest, fixed axis registry
and units digests, episode/coefficient digests, complete recursive receipt,
bound support, contribution, single-organ support aggregation, profile,
policy, base evaluation and evaluation-v2 digest. The actual prior HIA
numeric path produces every value; the previous HIA rank produces every
reason, Pareto flag and disposition. No host rank or host SHA is selected.

Six concrete native frame functions:
- `policy_frame(mutbuf)`: exact constant original policy bytes;
  no caller-supplied rules or tolerance.
- `profile_frame(readbuf,mutbuf)`: first axis-registry and normalization
  digest (32 bytes each), then risk cap and budget little-endian u64.
  The authorized owner must derive the fixed axis registry and exact
  original units digest; this frame checks their nonzero byte shape.
- `bound_frame(readbuf,mutbuf)`: exact original domain and five
  32-byte nonzero digests (request, snapshot, verification, support,
  recursive evidence) in that order.
- `contribution_frame(readbuf,mutbuf)`: objective digest32, generation
  u64 and one 208-byte row. Row: stable ID length u64, 128-byte ASCII
  zero-padded stable ID, verified u64, signed utility u64 bits, risk,
  cost, uncertainty u64, support digest32. Fields are little-endian in
  input; output exact original signed-BE/length-prefixed frame.
- `eval_frame(readbuf rows,readbuf actual_rank_input,readbuf actual_rank_output,mutbuf)`:
  objective32, profile32, generation u64, then n exact 208-byte rows,
  with candidate aggregate support digests from actual native SHA.
  Both previous actual rank snapshots must use their documented exact
  schemas, dimensions and extents. Native preflight independently
  validates candidate identity bytes, strict original lexicographic
  order, exact abstain ordinal/name, metadata equality to original
  rank input, exact original rank row refusal/masks, maximum feasible
  signed utility, evaluated count, frontier equality, all header
  counts/disposition/selection and expected output extent before any
  write. Writes original evaluation domain, digests, generation,
  disposition, evaluated/rejected/frontier in exact stable-ID order,
  reason ordering, optional recommendation and absent scalarization/
  scalar score. No host ranking or unchecked frontier.
- `evaluation_v2_frame(readbuf,mutbuf)`: base evaluation digest32,
  policy digest32 and little-endian disposition u64 (0..2), then exact
  original domain and one-byte disposition.

Each frame returns 0 for success and 1 for the explicit local malformed
input/extent refusal. All such refusals leave entire output untouched.
The frame interfaces cannot prove that externally supplied digests were
authenticated or that an upstream owner actually called earlier gates;
the experiment's synchronous test owner demonstrably does so with
physical sealed native images, verifies unchanged immutable buffers and
canaries, and denies any authority. An external caller must enforce the
same source/identity ownership; no ordinary slot or tool activation.

## Reproduce

From root, use the separately verified original corrected Rust provider
and actual build receipt (not the scalar provider):

```sh
python -B experiments/hia_ndu_q32_evaluation_digest_20261224/generate.py --check
python -B experiments/hia_ndu_q32_evaluation_digest_20261224/qualify.py \
  --oracle-hepta-root /path/to/corrected/provider/source \
  --identity /path/to/actual/identity.json --output /new/output
python -B experiments/hia_ndu_q32_evaluation_digest_20261224/prove_evaluation.py \
  /new/proofs /new/output/native-frame-cases.json
```

The original accepted requests include all reason masks, all dispositions,
ties, inclusive caps, ASCII punctuation, lexical ID names through 128 bytes,
128 candidates and a full long-ID tie (actual native frame 71,804 bytes).
Exact final native/Rust digest for that large tie:
`7c1bc92b6e81ed9c4b56b60578e37a4b4c7ee507a6e97d073e802cfc08b34b6f`.
The actual differential has 28 genuine accepted corrected original Rust
requests and 11 genuine upstream refusals (the latter stop at original
request admission; the earlier native rank/receipt experiments separately
test analogous typed refusals). All 28 final original v2 digests equal,
396 actual previous native numeric and recursive frames, 28 prior native
abstain guard/rank calls, 2572 actual native SHA calls. Direct independent
disposable frame and VM observations are reported separately from the
guarded native composition. Every accepted stage compares exact output
bytes to an independent original frame oracle. Every local refusal checks
complete no-write output.

Ten independent bounded integer extent/count UNSAT obligations and
reviewed exact Core transitive-write preflight graph, plus actual compiled
mutated variants (contribution posture, rank frontier, selected advisory,
resource rejection reason). This is not a general machine ISA lowering
theorem, absolute safety proof, full recursive stream/learning rewrite,
or deployment candidate. The original corrected Rust provider still
owns outer wire parsing, external identities, generalized evaluation,
native continuation and production adoption/rollback. All existing
default paths and production gates stay unchanged.
