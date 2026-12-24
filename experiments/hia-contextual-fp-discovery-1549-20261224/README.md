# Versioned source-only contextual FP discovery and selection

Additive review-only manifest and deterministic read-only selection
example for an agent to understand actual HIA capability evidence. Not
in the ordinary HIA registry, compiler default, runtime dispatch,
installed MCP tool catalog or production admission. Emits no machine
code, invokes no business tool, grants no authority, and performs no
installation or external action. No fixture or device identity is
inferred. Ordinary u64 Core admission remains; f32/f64/vec4f32 still
reject E_HIA_TYPE.

Manifest schema hepta.hia.experimental.contextual-fp-selection.v1,
explicit profile explicit-source-review-only.v1. Canonical actual
manifest19,362 bytes SHA256
68091c45b70f5261245bc8f4057d5da209949700df0159c13732e3391a412ca5.
The generator/validator binds exact clean stock source
50fa70272c8f5528172b644b21d3d5630890e451
(tree7525e5bbc2edd81efe5c127950244954aa06df04), exact immutable prior
source commit/tree, source/Core bytes and actual prior reports,
machine archive/member identities, proof and guest boundaries,
same fixture/hardware benchmark image identities. Actual original
stock parser re-verifies both sources/Core/export identity read-only.
No historical result is repurposed as current installed qualification.

## Candidate scopes

* Pure-bit-core-1549.v1: exact #1633
  d5bb880f08a168c916cda32fc13ca75b53c87d59
  (tree e46d4049801cd81cf29ffee035981b868161f5a7).
  Ordinary Core v8 integer bitpattern source; five individual exports
  plus exact mixed workload. Source/Core actual parse, x86-64 actual
  1,447,002 scalar calls and 88,061 mixed rows, A64 coalesced
  object-only (individual prior leaf guest receipts not automatically
  transferred). Preserves original negative mixed performance, pure
  candidate hundreds-fold slower than unscoped hardware Rust/C++.
  No typed FP.
* Fixed-mixed-hardware-packet-1549.v1: exact #1642
  50628372693b973120ddbd1ca3f2a7972aadce90
  (tree dde2ea4714aace715254340c5df1cda78b00e7cc).
  Ordinary Core v8 fixed raw-u64 packet emitter, not ordinary hardware
  FP source syntax. Exact closed triple shape sqrt(abs(((a*b+c)-a)/b)).
  Single scoped RNE FP environment preservation, final canonical
  positive qNaN, conditional proof/direct packet identity. Actual x64
  result/ABI canaries and A64 QEMU guest result (not physical ARM),
  A64 object identity and exact measured x64 per-call comparisons to
  unchanged pure, unscoped Rust/C++ and matched-scope Rust/C++.
  Favorable and unfavorable ratios retained; no measured A64 timing.

## Selection policy

Every request must pin exact manifest SHA and explicit source-review
profile, matching operation, exact shape, raw-u64 parameter/result
counts, RNE/canonical NaN/signed zero/gradual subnormal/no FMA/no
exposed exception flags/exact caller FP environment contract and
one exact evidence scope. Only four listed source/object/native/
guest scopes are understood; none represents an inferred physical
device or installed runtime. Hardware requires explicit opt-in.

* Portable source: pure fallback only if exact requested scope known
  (no invented coalesced A64 guest qualification).
* Correctness review: pure when exact scope present; otherwise fixed
  hardware only in exact mixed scope with explicit opt-in.
* Measured performance review: exact mixed x64 diagnostic workload
  only; actual #1642 same-shape paired performance justifies review
  of hardware packet vs pure fallback, while unscoped Rust/C++
  remain faster for that case. No timing recommendation for A64 or
  unmeasured scalar operation.

All results say execution authority none, not installed, no production
selection. Direct pure selector pins exact reviewed manifest bytes;
recomputing digest of altered bytes will not admit forged artifact.
CLI validates immutable source/evidence first. Strict raw request
JSON refuses duplicate keys, nonfinite constants, malformed, empty
and oversized input. Unknown fields refuse rather than imply permission.

## Actual read-only validation

- Actual exact generation and a separate check invocation, including
  fresh original stock parser and unchanged FP refusal controls.
- 144 exhaustive bounded contexts = 6 operations ×4 exact scopes ×
  3 objectives ×2 explicit opt-in states: actual72 pure review
  recommendations,2 fixed hardware review recommendations,70
  exact refusals. Independent expected table.
- 35 actual malformed/semantic/ABI/operation/scope/opt-in/unmeasured
  performance negatives,7 manipulated-manifest negatives (including
  matching re-computed wrong pins),6 malformed raw JSON controls.
- 4 actual CLI requests and exact expected observed recommendations or
  refusal. Example files included.
- Raw test report230,211 SHA256
  85c820fbb5e42bfefabc3cbfde45e3c88c8a72218c27ab37bcb4ac3ba3d3e49f;
  gzip retained. Original machine reports and archives referenced
  rather than copied. No actual emit/execute, catalog writes,
  default activation, typed syntax expansion or deployment.

## Reproduction

Use immutable exact stock checkout and prior source/evidence Git
objects. All check/select outputs are read-only review evidence,
not runtime instructions.

    python3 -I -B EXP/contextual_selection.py --hepta CORE --write NEW_MANIFEST.json
    python3 -I -B EXP/contextual_selection.py --hepta CORE --check EXP/CONTEXTUAL_FP_MANIFEST.json
    python3 -I -B EXP/contextual_selection.py --hepta CORE --manifest EXP/CONTEXTUAL_FP_MANIFEST.json --request EXP/REQUEST_X64_MIXED_PERFORMANCE.json
    python3 -I -B EXP/verify_discovery.py --hepta CORE --manifest EXP/CONTEXTUAL_FP_MANIFEST.json --output NEW_TEST_RESULTS

The other included requests demonstrate pure portable source, exact A64
guest correctness review and explicit refusal of unverified physical
Android. Any next ordinary typed FP or installed discovery/dispatch
integration must be independently designed and qualified.
