# Native Q48 READ-bias construction

This example constructs the already qualified eta=1 continuation parameter file
with HIA machine code. It intersects closed integer intervals, chooses the
integer with minimum absolute value, encodes the corresponding exact F64, and
writes a 159-word parameter array. The only potentially nonzero word is C-order
index 101, the READ row's bias. It uses no floating-point arithmetic or gradient.

## Actual qualification

The frozen `qualify.py` completed once on 2026-12-25 using the Hepta source at
`5b486bb60da16f0444f8f894c1e6f792af6bf861` and its official owned-lease API.
All **22 owned calls passed**: 12 valid cases and 10 refusals. The formal
compile/verify/encoding/evaluate/adopt path also executed its separate fixed
three-case workload. Completed response replay added no owned invocation;
closing left zero active leases.

The native output contains a 1,272-byte parameter array with SHA256
`d4e8466c8b8b0a56ddc75251adfc4c659410b9ca0af2de5d5ab22fefd9e54869`,
identical to the previously selected eta=1 parameter file. Its sole nonzero
value is `13987603566343 / 2^48`. No installed provider, live model or deployment
state was changed. Qualification body wall time was 10.412 seconds, including
compilation and evaluation; the subprocess wrapper measured 10.564 seconds.
This is not a per-edit latency benchmark.

## Byte interface

`program_read_bias(input: readbuf, output: mutbuf) -> u32` accepts:

- Four ASCII bytes `B481`, followed by a little-endian u32 interval count,
  from 0 to 256.
- Exactly that many `(lower, upper)` signed i64 pairs, little-endian.
- Every bound lies in `[-2^48, 2^48]`. Each pair describes a closed interval.

The output extent is exactly 1,296 bytes. On success it contains three signed
i64 values `(selected_k, intersection_lower, intersection_upper)`, followed by
159 F64LE words. The output begins as all positive zero; word 101 becomes
`selected_k / 2^48`. A zero interval count uses the complete allowed domain and
therefore selects positive zero.

Status 10 rejects invalid magic, count or extent. Status 11 rejects a bound
outside the numeric domain. Status 12 rejects an empty interval/intersection.
Every refusal happens before the sole output-writing block; the qualification
checks every refused output byte against its original sentinel.

## Exact integer F64 encoding

For nonzero k, let `p = floor(log2(abs(k)))`. The admitted domain gives
`0 <= p <= 48`. The biased exponent is `p + 975`, the fraction bits are
`(abs(k) - 2^p) << (52-p)`, and the sign bit is set exactly when k is negative.
All shifts and intermediate integers remain in range. Every admitted k has at
most 49 significant bits, so the encoding involves no rounding. Zero has a
separate positive-zero path. Both domain endpoints and the smallest positive
and negative Q48 values are included in the real native cases.

## Host and scientific boundaries

The host still derives the closed Q48 bounds using the frozen Python/Fraction
normalizer. That normalizer checks all fixed action comparisons, the original
L2 radius, legal masks, lowest-index tie rules, and F64 round-to-nearest-even
addition boundaries. HIA does not yet derive those bounds from activations.

`prepare_fixture.py` records the provenance of this normalization from the
separate eta=1 study. Rebuilding its two scientific fixtures requires that
study's pinned files at the documented relative location. The checked-in
`FIXTURE.private.json` is sufficient for qualification: its historical name is
retained to preserve the original frozen source and protocol bytes. It contains
normalized synthetic bounds and byte-level expected results, with no host
paths, credentials or user trading data.

The two scientific cases obey the original approximately 0.629 radius. The
generic plus/minus-one cases qualify the interface's numeric domain only;
they are not claimed as in-radius scientific candidates. Parameter-byte
identity links this constructor to the separate eight-row actor/native-affine
qualification. It adds no new population, PMF, trading, or whole-provider
quality result, and it does not implement joint K/eta/parameter adoption.

## Reproduce the component qualification

The current emitter and driver use `read_bias_q48.hepta`, with exactly the
original program bytes. `PROTOCOL.json` and the qualification records retain
their historical names and file identities. Obtain the frozen example files
from Hepta `efc25976cddc127aca6ec763aea404a723adc7e1` to reproduce that recorded
run. A run of the current scripts requires a new frozen protocol and fresh
source-bound results; the old protocol and PASS are not rewritten or inherited.

Use an isolated checkout of the source commit above, and retain these example
files at their frozen versions. The protocol checks the service, owned-lease,
tool client, HIA program, fixture and driver file identities before execution.
The output directory must not already exist.

```sh
python -B qualify.py \
  --protocol /absolute/path/to/PROTOCOL.json \
  --source-root /absolute/path/to/pinned/Hepta \
  --output /absolute/new/private/qualification
```

The source emitter can be run separately with `python build_source.py`; it
refuses to overwrite a different HIA program. `QUALIFICATION.json` records the
actual completed case identities. The full result, native image, tool journal,
stdout/stderr and subprocess receipt are retained in the private research
archive. The static review receipt is separate from the dynamic result.
