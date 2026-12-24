# Native HIA original NDU advisory response wire experiment

This completes the **tested finite one-organ advisory semantic response**
from the original raw JSON through private native HIA decoder and typed
binding, actual native Q32 recurrence, rank, recursive evidence, evaluation
digest and now a true native JSON response writer. The genuine corrected
Rust original at 8e52e1187f47f6d4edc8d942fc7cb7eca4bc447d is only the
independent comparison oracle, never the selected serializer.

The native response deliberately has a different explicit schema,
hepta.hia.experimental.ndu-response.v1, and separate identity schema
hepta.hia.experimental.ndu-native-identity.v1, profile
hia-direct-q32-owned-advisory-v1, test provider binding
83783f2ab842369f0e1af8133f4622df1c03ec0423da3d8ded60d886881dcc81.
This binding is actual HIA SHA256 of the fixed domain and actual seven
emitted native object digests in order. It is not a software signature
or an authenticated installed provider receipt. **No copied Rust identity,
rustc claim, slot activation, or production authority**. Native response
authority=DENY_ALL, safety_certificate=false, status=advisory.
Except the explicitly separate schema and provider identity every genuine
original semantic response field agrees byte-for-byte in canonical JSON
representation, not only the digest or recommendation. In particular,
candidate evaluated/rejected/frontier order, rejection reason ordering and
all original-order paths, full values, resource/risk and recursive evidence
digests are preserved.

## Exact response owner

Explicit Direct borrowed-byte native_response(s, actual_rank_input,
actual_rank_output, output)->u32 uses disjoint live immutable input
snapshots and exact one synchronous caller; each foreign loan remains
within the existing 1 MiB maximum. Native semantic frame (little-endian):
- Seven raw digests of 32 bytes in order request, objective, snapshot,
  policy, profile, evaluation, experimental provider-binding; generation,
  row count n, total value count (three u64, 248-byte header).
- Each 296-byte row: ID length u64 + 128 zero-padded ASCII stable ID
  bytes, original input ordinal u64, verified u64, three 32-byte digest
  fields (verification, support, recursive evidence), risk/resource/
  uncertainty u64, horizon u64, value start index u64, projection count
  u64 (zero). Rows in exact sorted original stable-ID order; the
  complete value vectors (n+1 signed i64/Q32 per path) follow in
  corresponding sorted-row order.
- Exact previously returned native rank input/output, same metadata and
  actual selected immutable numeric path first value. Preflight rechecks
  shape, context digest nonzero, stable ASCII identity, strict ordering,
  original ordinal permutation, complete horizon/value extents/bounds,
  exact original rank metadata and hard/risk/resource masks, maximum
  feasible utility, exact frontier flags and counts/disposition/selection.
  No extra factors or arbitrary tie break.
- Native dry run counts the complete UTF-8 JSON result using mode0 (no
  output byte stores). Only after validating full length/extent does
  mode1 emit actual bytes through native primitive stores. Returns exact
  used byte count, leaves any extra suffix unchanged. 4294966971 malformed
  local snapshot/refused; 4294966972 output extent; all explicit refusals
  write no output bytes.

Each original event_digest and preference_digest needs at least 64
raw ASCII/JSON bytes, so within the original 1 MiB raw cap no more than
8192 event records fit. Including 128 terminal values, native response
preflight allows at most 8320 complete values. All original stable IDs are
ASCII and every emitted JSON byte is ASCII/UTF-8; no host formatter or
unchecked string escape. Decimal formatting is native unsigned and
two's-complement signed, including u64 generation maximum. Conservative
output bound 4096 header + 2048 per candidate + 21 per value, below the
unchanged 1 MiB foreign output limit for this bounded original profile.
The input owner must authenticate actual digest/stage source; an arbitrary
externally supplied nonzero digest is not authorization.

## Actual evidence and measured-input distinction

43 full genuine original raw original v2 digests and native semantic JSON
responses agree (37 previous/synthetic and six separately modeled actual
measurement cases). Includes exact full raw 1,048,576-byte and 914,063-byte
typed requests, 128 long-ID tie, horizon512, original signed/unsigned
decimal boundary and all reason masks/dispositions. Native response bytes
also pass unchanged existing actual HIA canonical JSON owner for every
accepted request. Largest actual native response is 95,871 bytes.
605 actual private owner, 458 native path, 458 native receipt, 43 rank,
43 actual native abstain guard, 1088 native evaluation frames, 3050 native
SHA, 63 native response calls (20 complete no-write local refusals), and
43 actual native response canonicalization calls. Independent disposable
native response comparisons 63/63; ordinary bounded VM 60/60, larger
native-only snapshots not labeled VM passes.

The exact six initial measured requests file SHA256
bd8194add358a986354b588eadbcfba8451a459f0fef412064c44ee3df73f336
were all genuinely refused by original Rust and actual native same-owner
candidate gates **before ranking**. Direct three: nonzero abstain
uncertainty; historical B2 three: uncertainty exceeds Q32 probability
domain. No recommendation exists; no fabricated advisory response.

The distinct explicit bounded-model input file SHA256
192e5f97376a13ff0320d4b6ff0a36610a152bc6b4e6170ce247efe36a9adac5
uses the separately disclosed normalized dispersion ratio mean
max-deviation divided by (baseline median plus deviation), true zero
abstain, unchanged measured gains and explicitly modeled risk premium
rather than observed probability. Original model plan metadata SHA256
d9d3e52ad2a4d7df2909c67b3faf913756450fb43d749de3b55bd6ee1fe340e4.
All six are genuinely accepted. In both backend-specific bounded models,
equal-risk and modeled-risk-premium choose unique optimized_shift_add;
hard-invalid optimized candidate leads to an explicit
ParetoSetRequiresSlowPath with no recommendation and frontier
[abstain,retain_baseline]. Unverified candidates rejected regardless of
utility. These are original and native matched finite modeled outcomes,
not universal performance or adoption. Six actual captured native
response JSON bytes and original-v2 comparisons plus separate original
six refusals are in measured-native-responses. No reproduction of
original Rust provider identity appears in those native responses.

Ten bounded extent/ASCII/decimal SMT UNSAT lemmas and exact source
guard: all stored bytes are under write-mode=1; dry-run mode is preserved
by every transitive writer; full shape and measured output-size gate
precede all writes. Five actual independently emitted wrong native
semantics detected (uppercase hex, wrong signed decimal, sorted instead
of original path order, wrong rank mask gate, wrong inclusive extent).

## Reproduce

From root, use actual original corrected Rust binary and receipt; the
measurement fixture paths are explicit optional user-authorized inputs.

```sh
python -B experiments/hia_ndu_q32_native_response_20261224/generate.py --check
python -B experiments/hia_ndu_q32_native_response_20261224/qualify.py \
  --oracle-hepta-root /path/to/corrected/provider/source \
  --identity /path/to/actual/identity.json --output /new/response \
  --measured-cases /path/to/initial-measured-cases.json \
  --bounded-model-cases /path/to/separate-bounded-model-cases.json
python -B experiments/hia_ndu_q32_native_response_20261224/prove_response.py \
  /new/proofs /new/response/native-response-cases.json
python -B experiments/hia_ndu_q32_native_response_20261224/capture_measured.py \
  /new/response /new/measured-native-receipts
```

No installed provider contract, external provenance/authentication,
native process transport or original error-message JSON writer,
general controller/learning/adoption, full machine-code refinement
or absolute safety claim. Existing production and ordinary defaults
unchanged; all authority denied.
