# HIA-authored binary64 bitpattern to signed i64 nearest-even

Explicit experimental primitive v8 **integer-register** conversion, exact
Hepta source commit `50fa70272c8f5528172b644b21d3d5630890e451`, tree
`7525e5bbc2edd81efe5c127950244954aa06df04`. This is a distinct numerical
bridge after the earlier classification/partial-order experiment. It
converts the binary64 value to an unscaled signed i64, not a Q32 scaled
quantity; it is a building block toward fixed-point NDU conversion, not
a general floating arithmetic implementation.

Input is a u64 IEEE-754 binary64 encoding. The shared private HIA function
`round_pair` returns (status:u32, value:i64); the existing stock public
single-result scalar ABI is preserved by two explicit public wrappers
`binary64_rne_i64_status` and `binary64_rne_i64_value` that each call that
same pure private function. The pair is a deterministic projection via two
stateless calls, not a new aggregate ABI.

| Status | Meaning | Value on this status |
|---:|---|---|
| 0 | Rounded finite value in signed i64 range | Exact nearest-even result |
| 1 | NaN (all signs/payloads, quiet or signaling) | 0 |
| 2 | Infinity, either sign | 0 |
| 3 | Finite rounded result outside signed i64 range | 0 |

Signed zero, subnormals, and magnitudes below 0.5 round to zero. Exactly
±0.5 rounds to zero. Ties such as ±1.5 and ±2.5 round to ±2. Exactly -2^63
is accepted; +2^63 and larger magnitudes outside the representable
signed range are rejected. No ambiguous saturating result or numeric
sentinel is used without status.

## Implementation and actual source proofs

The exact stock parser admits 63 primitive operations in the private function
and one call in each public wrapper (65 total). There are no resource
arguments, owners, loans, host FP operations or external business calls.
The existing checked shift effect is declared `trap` because the Core
op requires it. All five actual shift sites are proved to have count
strictly below 64 for every u64 input, using the explicitly selected
in-range count before each shift. No trap semantics or verifier gate
is weakened. Sign application uses unsigned wrapping subtraction and
an explicit same-width wrap cast, so i64::MIN does not use overflowing
signed negation.

The nearest-even finite right-shift path uses quotient/remainder,
half-unit comparison, and quotient parity. A separate specification
uses the equivalent independent additive-bias formulation for fixed
exponent e and shift k: (significand + 2^(k-1) - 1 + quotient_parity) >> k.
Large finite integers instead shift the significand exactly. Small and
special values and signed range are specified separately.

Actual Z3 4.15.4 proof: **71 UNSAT** counterexample queries. The
closed symbolic interpreter traverses the actual stock verified Core
including the private call/result projection. The 68 exponent branches
are proved complete and disjoint; each of the fixed normal-exponent
branches uses both free symbolic sign and all 52 free fraction bits.
The prior generic symbolic constraint formulation was stopped after at
least 20 actual passing partition queries for solver efficiency (no
claim of completion for that run); the exact fixed exponent projection
proved every branch, with no reduced input domain. Additional complete
proofs cover all five checked shift conditions and exact public wrapper
projection. Four deliberately admitted mutations produce actual SAT
controls: ties always upward, incorrect negative limit, NaN/infinity
status swap, and unclamped checked shift. Mutated code never executes.
The proof is conditional on the restricted actual-Core interpreter,
specified bitvector operation semantics and solver; it is not an ISA
or whole-language backend refinement theorem.

## Actual independent oracle and native qualification

- Arbitrary-precision exact signed integer reference in units of
  2^-1074, with mathematically exact quotient/remainder and ties-even.
- Independently compiled original Rust source on Rust 1.95.0:
  `f64::from_bits`, `round_ties_even`, explicit NaN/Inf and signed range
  checks before the Rust conversion (the cast is never used to detect
  an overflowing input). The Rust executable is a separate oracle, not
  linked into any HIA output; the binary is not included in this package.
- **33,756 actual reference input rows** with both statuses and values:
  66 explicit boundary cases, 922 exact tie/adjacent patterns,
  16,384 all-exponent/sign/fraction strata, and 16,384 seeded random
  patterns. All actual Rust reference outputs match the independent
  integer oracle. Counts: OK 18,386, NaN 19, infinity 4, range 15,347.
- Original stock HIA VM: 1,116 pairs / 2,232 public wrapper calls pass.
- **67,512 actual stock x86-64 integer-register wrapper calls**
  (33,756 paired inputs) match both independent references exactly (no
  traps; all statuses match). Exact original x64 object text and linked
  text are independently bound through all seven actual PLT32
  relocations (four private calls and three uninvoked abort stubs).
  Two malformed byte-binding controls actually refuse. Entire linked
  2,425-byte text is compared before and after isolated scalar calls.
  Original preflight and final x64 object/shared byte hashes match.
- Actual Linux AArch64 direct object 3,624 bytes, 2,548-byte text,
  independent native ELF64 ET_REL inspection; **not executed**.
  The small 4,081-byte data ZIP preserves three actual HIA machine
  artifacts (x64 object/shared and A64 object) without installation.
  It does not include the separate Rust executable or private request path.

Complete actual proof query texts, SAT counterexamples, all boundary/tie
native rows, packed all-domain row hashes, exact module/object/library
and solver pins are in the compressed report. The final public summary
is derived from the same exact actual report. No claims of typed HIA
FP, full FP semantics/rounding control, SIMD, NDU end-to-end acceleration,
full-platform native execution, production or absolute safety. Stock
typed f32/f64/vec4f32 remain rejected (separate prior #1587 evidence).
No grammar, default backend, resource/owner, install or release changed.

Reproduce using the exact clean Hepta checkout, separately supplied pinned
Rust 1.95.0 compiler and Z3 4.15.4 Python package/library:

```sh
python3 -I -B qualify_rne.py --hepta <exact-clean-Hepta-1549> \
  --rustc <exact-Rust-1.95-rustc> \
  --z3-package <Z3-4.15.4-package-root> --output <fresh-external-output>
```
