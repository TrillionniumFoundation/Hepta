# Pure HIA binary64 addition and subtraction (integer bitpatterns)

Explicit experimental primitive v8 source on exact Hepta #1549
`50fa70272c8f5528172b644b21d3d5630890e451`, tree
`7525e5bbc2edd81efe5c127950244954aa06df04`.
This is a new HIA-authored integer operations implementation, not the
earlier hand-emitted SSE2 finite-add leaf, not typed f64 syntax or FP ABI.
The exact stock parser admits six functions and 126 primitive operations.
Two public functions take u64 bitpatterns and return u64 bitpatterns.
Existing `trap` effect declares the stock checked shifts; actual proof
obligations and finite execution below establish their bounded use.
No resource arguments, ownership, host FP operations, external business
calls or platform profile changes.

## Closed special arithmetic semantics

Binary64 addition and subtraction with round to nearest, ties to even.
Finite normals/subnormals, gradual underflow, both input zero signs,
exact cancellation to positive zero, signed overflow to infinity are
explicit. Subtraction flips only the right operand's sign bit before
the same add core. Same-sign negative zero addition yields negative
zero; opposite-sign zero yields positive zero.

Any input NaN (either sign, any payload or signaling encoding), and
opposite signed infinities after the optional subtraction sign flip,
return canonical positive quiet NaN `0x7ff8000000000000`. Other
infinity values preserve their ordinary sign. No NaN payload propagation,
signaling distinction, FP exception flags, selectable rounding mode or
floating-register ABI is exposed. This explicit policy is shared by the
separate Rust reference. Existing typed FP refusal remains unchanged.

## Actual source-level proof scope

Sign/magnitude sorting, alignment to three extra guard/round/sticky bits,
right shift with discarded-bit jam, finite signed magnitude sum/difference,
normalization and integer nearest-even result packing. The unbounded source
algorithm does not construct huge integers, but its independent test oracle
does: exact signed integer units of 2^-1074, a single ideal nearest-even
rounding, subnormals and range decisions mathematically explicit.

**21 actual Z3 UNSAT source obligations** from the actual stock-verified
Core, covering:
- checked shift guard and exact independent reconstructed shift-jam; actual
  right-normalization jam composition for every finite exponent distance;
- exact finite normalization loop guard, actual CFG step/argument bindings,
  nonwrapping doubling and exponent descent. Positive v below 2^55
  doubles exactly while exponent decreases, so at most 55 steps;
  zero returns directly;
- checked pack shifts, independent additive-bias RNE result formula for
  every normalized 56-bit extended input, original signed-zero packing;
- finite alignment safe shifts, ordered effective exponent distance,
  nonnegative subtraction and bounded sum, carry normalized bit/exponent
  range, exact small-distance alignment, and at most one left normalization
  shift for opposite signs with distance >=2;
- actual NaN/infinity/cancellation decisions, result sign and canonical
  NaN, and right sign flip for subtraction;
- independent real/integer low-residue lemmas for nonzero discarded tail:
  jam encoding preserves strict half-unit decision with no left shift or
  one left shift.

Composition argument: at aligned scale X is an integer multiple of eight.
For fractional Y, X+jam(Y)=jam(X+Y). Since floor(X-Y)=X-floor(Y)-1,
the parity cases also give X-jam(Y)=jam(X-Y). For opposite signs and
distance <=1 the alignment is exact; if distance >=2, source proves at
most one left shift. Nonzero discarded tails map to odd jam values;
after one left shift the relevant low residue is 2 or 6, and the exact
fractional interval stays strictly on the same side of half-unit 4.
Right normalization composes with jam by the proved identity. Exact
ties without discarded fraction use quotient parity. This documents
the bounded source semantics and their composition, not a checked
universal all-pair FP solver or complete backend/ISA refinement theorem.

Four deliberately admitted source mutations (ties always upward, omitted
sticky bit, wrong cancellation sign, invalid infinity instead of NaN) give
actual incorrect stock VM values against independent oracle; no mutated
machine code is executed.

## Actual independent oracle and x64 execution

The independently compiled original Rust 1.95 ordinary binary64 arithmetic
reference ingests actual bitpatterns, uses f64 addition and subtraction
with canonical NaN result policy, and outputs exact bitpatterns. It is
not linked into the HIA artifact. Every Rust result matches the separate
arbitrary-precision integer reference on **285,036 actual input pairs**:
- 1,444 complete signed edge Cartesian pairs;
- 136,240 normal exponent x selected alignment distance x sign strata;
- 32,736 all normal exponent cancellation neighbors;
- 49,080 representable half-ULP tie/adjacent values, both parities/signs;
- 65,536 seeded random pairs.

Actual unmodified stock HIA public VM: 2,063 pairs / 4,126 calls.
**570,072 actual stock Linux x86-64 integer-register scalar calls**
(2 per pair) match both independent references bit-for-bit. Independent
exact ELF parsing binds all 14 original text relocations and verifies
all remaining original bytes. Two malformed linked image controls
actually refuse, no mutated execution. Both exported symbols are RX
and complete actual loaded text 5,729 bytes matches before/after.
Exact stock AArch64 direct object 7,536 bytes, independently checked
and **not executed in this stage**. The 6,557-byte archive preserves
the three original actual machine artifact data streams without
installation; the separate Rust binary is not included.

The compressed actual source proof report and actual finite machine
report retain proof queries, source hashes, original independent
reference pins, all complete edge results and packed hashes for all
285,036 rows. No source verifier gate, profile or production code is
modified. No full IEEE payload/flags behavior, typed HIA FP/SIMD,
physical target execution, owner/service, installed deployment, general
compiler or runtime qualification, universal performance or absolute
safety is claimed.

Reproduce with clean exact Hepta #1549, Z3 4.15.4 and Rust 1.95:

```sh
python3 -I -B verify_source.py --hepta <exact-clean-Hepta-1549> \
  --z3-package <Z3-4.15.4-package-root> \
  --output <fresh-output>/ACTUAL_SOURCE_PROOFS_FINAL.json.gz
python3 -I -B qualify_add_sub.py --hepta <exact-clean-Hepta-1549> \
  --rustc <exact-Rust-1.95-rustc> --output <fresh-external-output>
```

The qualification reads `ACTUAL_SOURCE_PROOFS_FINAL.json.gz` next to
the source script, with exact actual checked Core hash.
