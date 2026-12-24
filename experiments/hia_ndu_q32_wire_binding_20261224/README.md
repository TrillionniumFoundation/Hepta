# Original NDU raw JSON -> native HIA typed request binding

Experimental fixed-profile one-organ original recursive NDU request.
Exact original corrected upstream commit
`8e52e1187f47f6d4edc8d942fc7cb7eca4bc447d`. This is the actual original
outer raw JSON request, not only a host-created numeric buffer.

The unchanged checked-in `examples/hia_bootstrap/json_decode.hepta` and
`json_canonical.hepta` compile directly to native HIA machine code. The
new `q32_wire_binding.hepta` consumes the actual immutable native-decoder
arena plus the same original wire. The HIA authoring generator only
writes canonical source, not any runtime parsing or selected values.
There is no selected host JSON parser. Native extraction yields compact
typed binary records; the test owner materializes those records for the
prior actual native Q32 path, recursive receipt, rank and full evaluation
digest. Python raw JSON decode is solely an independent test oracle.

The actual original Rust oracle is invoked on **literal raw bytes** after
checking the pinned executable identity on every call. The original raw
digest uses the exact input bytes, including whitespace, object order
and escape spelling. Native canonicalization is a comparison arm;
its canonical bytes never replace the selected original wire hash.
The native SHA and final v2 evaluation digest match the genuine original
response on canonical, whitespace, reordered, escaped-key and escaped-ID
requests. Four such spellings have equivalent decoded fields and the same
native canonical byte hash but different original raw and final evaluation
hashes.

## Direct arena limits and owner

This distinct development profile has raw wire cap **131072 bytes**, 8192
nodes, depth16, and a 1 MiB maximum borrowed range. This permits the actual
complete 114918-byte horizon512 request and 80012-byte 128-long-ID request.
It does not claim the original full 1 MiB raw JSON allowance. An actual
131073-byte raw request accepted by original Rust is explicitly outside
this Direct arena lane, not relabeled as a semantic refusal.

The synchronous owner calls the unchanged HIA decoder once on immutable
raw input, takes its exact returned used-byte arena, then passes both
unchanged to binder. Structural header/ranges/one-parent monotone sibling
ownership, all node record types, complete exact original required
request/candidate/event fields and numeric representability are
independently checked. The arena-to-wire origin must be authenticated by
this same owner; arbitrary bytes supplied as a plausible arena do not
constitute independent proof of the decoder's execution.

Entry roles:
- `wire_shape(raw,arena)->u32`: structural stage, checks complete schema
  before any semantic admission. 0 success; rejects malformed arena,
  unknown/missing fields, wrong type or out-of-range integer lexemes.
  Original Rust even rejects signed or unsigned lexical `-0` as a float,
  so this binder rejects it rather than silently accepting zero.
- `header_project(raw,arena,out)->u32`: full structural gate, then exactly
  original semantic order: schema/count; budget/risk and resource/risk
  units; stable utility ID; objective/snapshot digest; generation.
  On success returns 240 exact little-endian typed bytes:
  n/gen/risk ceiling/budget u64; objective32; snapshot32; utility-ID u64
  length plus 128 zero-padded ASCII bytes; resource enum (0=nanoseconds,
  1=microseconds, 2=bytes, 3=modeled-work).
- `candidate_project(raw,arena,out,ordinal:u64)->u32`: structural gate
  then original candidate ordinal: ID/previous duplicate ID, cost/risk/
  uncertainty, verification/support digests, exact zero-effect abstain,
  event digests, horizon, terminal bounds, duplicate full event digest,
  discount, instant bounds. In original order the private owner then
  calls actual native numeric recursion before moving to the next
  ordinal, preserving earlier projection refusal versus later bad
  candidate. Success returns exact used length in the 41208-byte
  output allocation; prefix 248 bytes holds ID len+128 padded bytes,
  verified, verification/support digest32 each, signed cost/risk/
  uncertainty/terminal, event count; each 80-byte event contains
  event/preference digests32 each and signed instant/discount. Unused
  bytes stay unchanged, as do all bytes on explicit refusal.
- `finish_candidates(raw,arena)->u32`: called after all candidate paths
  successfully complete; exact missing-abstain check.

Status codes 4294967001..4294967016 correspond respectively to arena,
shape, schema/count, budget/units, stable ID, digest, generation, extent,
duplicate ID, cost/risk/uncertainty, abstain, horizon, bounds, duplicate
event, discount, and missing abstain. Decoder syntax/duplicate/node
refusals use the unchanged decoder's native status convention. These are
local typed refusal classes, not a counterfeit exact serde error string.
The original independent oracle logs exact actual Rust errors and checks
the tested stage/precedence. No full all-invalid-wire refinement claim.

## Actual observation

33 raw original accepted requests and exact complete native evaluation-v2
digest equality, 41 genuine original refusals at corresponding tested
stages (7 decoder, 11 shape, 9 header, 12 candidate, 1 prior numeric
projection, 1 finish). A 75th original-accepted raw wire is outside this
explicit arena profile. Actual composition: 74 native decodes, 33 native
canonicalizations, 67 shape checks, 56 header projections, 434 candidate
projections, 34 finish checks, 422 native numeric paths, 414 native
recursive receipt frames, 33 native ranks, 960 native evaluation frames,
2715 native SHA calls. 21 complete no-write header/candidate refusals.
188/188 actual independent disposable native binder controls and 178/178
VM controls within unchanged per-batch deadlines (large arena direct
cases not labeled VM passes). Nineteen additional actual malformed arena/
mismatched-size controls fail without writes.

Ten all-domain bounded SMT byte/offset/integer lemmas, exact reviewed
typed Core control-flow/transitive-write checks and four separately
compiled wrong-semantics images detected in actual native observation
(-0 acceptance, duplicate inversion, wrong lowercase hex, decimal limit).

## Reproduce

```sh
python -B experiments/hia_ndu_q32_wire_binding_20261224/generate.py --check
python -B experiments/hia_ndu_q32_wire_binding_20261224/qualify.py \
  --oracle-hepta-root /path/to/corrected/provider/source \
  --identity /path/to/actual/identity.json --output /new/output
python -B experiments/hia_ndu_q32_wire_binding_20261224/prove_binding.py \
  /new/proofs /new/output/binder-cases.json
```

No production adoption, installed process transport/response serializer,
external provenance/authentication, all-input semantic/machine refinement,
whole 1 MiB request coverage, or general NDU learning/controller claim.
All original production gates and default profiles unchanged.
