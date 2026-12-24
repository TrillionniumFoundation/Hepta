# Native HIA finite Q32 original recursive receipt evidence

The original corrected bridge at `8e52e1187f47f6d4edc8d942fc7cb7eca4bc447d`
uses SHA256 over its complete signed-BE recursive path frame. This experiment
implements that precise finite component in ordinary typed HIA v9 and uses
the repository's unchanged HIA SHA256 author (the actual original source
in `examples/hia_bootstrap/sha256.hepta`). It does not implement the outer
JSON request wire, provenance verification, contribution/evaluation policy
digest, continuation controller, adoption or production authority.

The explicit synchronous `q32_receipt_frame(readbuf,mutbuf)->u32` profile
uses distinct live caller buffers with 65536 maximum bytes per loan.
Numbers in the input envelope are little-endian:
- Follow the original order of five exact nonzero 32-byte context digests:
  objective, episode, coefficient, units, terminal outcome.
- Signed terminal, signed fixed lower/upper (+/-1,000,000 Q32), event
  count n (1..512), all 8-byte words.
- Every 88-byte event: 8-byte sequence (one-based exact input order),
  32-byte event digest, 32-byte preference digest, signed 8-byte instant,
  signed 8-byte discount.
- Complete n+1 signed 8-byte value vector, four-byte projection count
  (must be zero in the original bridge profile).

The input extent is exactly 204+96n; output adds the exact original 41-byte
domain separator `hepta.ndu.recursive-utility.scalar.q32.v1`. Numeric fields
in output are all big-endian; all digest bytes remain in their original
order. The native preflight rejects missing digests; out-of-order sequences;
duplicate complete event digests (not prefix matches); invalid discount,
instant or bounds; projection; wrong terminal or *any* supplied value.
It reuses exact checked-in Core bodies of the previous Q32 ties-even
recurrence to independently check every value against immutable event data.
The first buffer write is only after these complete checks. Status0 success,
1 horizon, 2 exact extent, 3 bounds, 4 zero digest, 5 sequence, 6 duplicate,
7 discount, 8 unsupported projection, 9 inconsistent vector. The caller
must keep source and output live, disjoint and immutable as appropriate.
No refusal writes any output bytes. This numerical emission path does not
authenticate context digests supplied by an upstream caller.

The test owner constructs the original context from genuine requests: the
existing native HIA SHA256 computes the episode digest (snapshot bytes +
stable ID), coefficient digest, canonical units digest and selected complete
canonical native frame digest. Host SHA256 is only an independent comparison
arm, **never the selected result**. Existing SHA's exact success result is
32, not zero. Its native scratch is 1088 bytes and output digest 32 bytes.

## Reproduce

From repository root, use the actual separately built corrected recursive
Rust provider, source checkout and verified build identity:

```sh
python -B experiments/hia_ndu_q32_receipt_20261224/qualify.py \
  --oracle-hepta-root /path/to/corrected/provider/source \
  --identity /path/to/actual/identity.json --output /new/output
python -B experiments/hia_ndu_q32_receipt_20261224/prove_frame.py \
  /new/proofs /new/output/frame-native-cases.json
```

The actual original and native/VM reports include 18 accepted original
requests, 12 original refusals, 48 genuine previous native path calls, 180
genuine existing HIA SHA calls, 36 complete raw frames and original Rust
digest matches, 60 frame calls including 24 no-write refusals, and independent
disposable Direct and VM comparison through maximal horizon512. The complete
maximal 49,397-byte frame digest is
`bd516a37fbf09d93405b41847cd0ddde08885cc9a3b640cfaafd8126bab9fd83`
and equals original Rust. The unchanged 60s VM gate is used separately for
maximal horizon due the quadratic full-digest duplicate check.

Ten independent SMT extent/record/digest-comparison lemmas are UNSAT,
and exact typed Core identity/CFG checks cover the preflight store boundary;
the previous recurrence has its own separate integer lemmas. Four actual
compiled wrong-semantics images (domain, endian, digest-prefix, whole-vector
mutation) are detected by independent differential observations. The source
is not a general ISA lowering proof or an absolute safety claim. The
original corrected provider still owns outer identity and JSON parsing,
full policy evaluation/receipt validation, continuation, learning, and
authority. No existing profile changed; no production enablement.
