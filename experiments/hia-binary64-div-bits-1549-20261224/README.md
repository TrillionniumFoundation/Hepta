# Pure HIA binary64 bitpattern division, RNE

Additive experiment pinned to unchanged exact stock Hepta source
`50fa70272c8f5528172b644b21d3d5630890e451` (tree
`7525e5bbc2edd81efe5c127950244954aa06df04`).
Exports `binary64_div_bits(a:u64,b:u64)->u64 effects(trap)`, ordinary Core
v8 raw integer transport. No typed f64 ABI, no backend/compiler
default, provider or installed service changes.

## Arithmetic and special cases

RNE, XOR sign (including zeros and infinities), gradual subnormals,
signed infinity on nonzero/zero or overflow, signed zero on zero/finite
nonzero or finite/infinity. Any NaN, zero/zero and infinity/infinity
return canonical positive quiet NaN 0x7ff8000000000000. No NaN payload
propagation, signaling state, or exception flags.

Decode positive finite magnitudes and normalize both significands
into [2^52,2^53). Double the numerator iff it is below the denominator
(to normalize ratio to [1,2)), decrement result exponent iff doubled.
The integer restoring loop starts with q=1 and r=numerator-denominator.
For 55 iterations choose bit=1 iff 2r>=denominator, then
q'=2q+bit, r'=2r-bit*denominator. This preserves the exact Euclidean
identity q'*denominator+r'=2(q*denominator+r), remainder in
[0,denominator). The quotient after 55 steps is floor(normalized
numerator*2^55/denominator), with exact nonzero remainder contributing
sticky. All shifts, additions and subtractions on the active path are
bounded; no integer division or FP instruction is required. The
quotient extended significand is [2^55,2^56). Adjusted effective
encoded exponent = operand offset difference+1023-adjust, and the
shared finish component receives that field+1151. Additional jam
supports gradual underflow and exactly one RNE rounding. No repeated
rounded operations or use of f64 inside HIA source.

The exact full source bodies `shift_jam`, `round_pack`,
`normalize_sig`, `finish_product` are independently matched to their
immutable published #1626 source
(e35eddd4fd8b995a3e5c1215ae3a1ad88db4ec0c; 18 actual source UNSAT
queries), retaining its original component domains. A possible new
exponent upper tail above the prior domain lies wholly on the explicit
overflow route; source proof checks that extension rather than
assuming prior coverage.

## Actual validation

* 6 functions / 141 verified Core operations. Source7651 SHA256
  480aaa641632481544c68c9182970f153801350754a0f19b3b673e7fb7d30f4c,
  Core18529 SHA256
  001cc6e818b8dc9240d17037e3906a49f1e5c20d8d72e43241dfcc0dfbf5a677.
  Initial own source was correctly rejected for duplicate SSA value
  E_HIA_SSA; distinct loop-local name corrected without any verifier change.
* 19 new actual Z3 4.15.4 UNSAT obligations: all special and sign
  selectors, normalized numerator and exact initial remainder,
  fixed 55-step loop guard, shift bounds and quotient bit/remainder
  transition, strict count descent, exact unbounded integer recurrence
  and remainder bounds, final normalized jam, further underflow
  jam composition, RNE half-side preservation, no-wrap exponent and
  new extreme overflow branch. The explicit induction over 55 iterations
  composes the local obligations. No all-pair IEEE/ISA refinement
  theorem is claimed.
* 7 actual stock VM mutation negatives: ties-up, discarded remainder
  loses sticky, underflow sticky loss, invalid canonical-NaN, sign OR,
  54 instead of 55 iterations, incorrect exponent adjustment.
  No mutant machine executed.
* 301,072 pairs: 1,444 signed boundary Cartesian; 68,792
  exponent-difference boundary strata; 98,208 all-normal-exponent
  divisor neighbors; 66,960 all-subnormal-leading-bit boundary rows
  including both operand orders; 132 exact subnormal midpoint and
  adjacent-denominator rows; 65,536 seeded random raw rows. Independent
  integer rational oracle computes exact n/d*2^scale, floor log2,
  quantization and one RNE with integer divmod (different algorithm
  from HIA restoring quotient). Independent Rust1.95 real f64 divide
  matched every row. 1,934 rows additionally executed in stock VM.
* 301,072 actual x86-64 direct machine-code calls, exact match to both
  independent references. Entire 6695-byte linked HIA text loaded
  pre/post check, independent exact 14 original call relocations; two
  changed linked-image negatives rejected without execution. Ordinary
  linker binds selected shared image; only Rust reference uses host
  FP compiler. HIA generated its own machine text.
* Packed rows little-endian (u64 a,b,result), 7,225,728 bytes SHA256
  e848052a789df6fa5ed125d6602f7eccd57aa38498f06f3c23dd6443a3930df5.

* Same AArch64 stock object re-emitted/archive-identical and executed
  in actual Debian QEMU10.0.13 user-mode guest: 301,072 calls all exact
  same x64/Rust/rational packed rows. Entire 7,204-byte actual linked
  HIA text pre/post; 7 exact function spans, 14 CALL26 (8 internal,
  6 abort), two changed link negatives rejected before execution.
  Host and guest CPU30s/AS256MiB/stack8MiB/FS16MiB/FD32/core0, exit0,
  stderr0. Earlier x64 report correctly retains A64 object-only scope
  at that earlier stage. The final guest receipt is separate.
  QEMU guest is not physical ARM/macOS/Android or installed runtime.

## Reproduction

Use the exact clean #1549 stock source checkout and the immutable
experiment ancestors. Use the existing Z3 4.15.4, Rust1.95 and official
Debian AArch64 toolcache (package and binary SHA pins checked).
Outputs must be fresh outside stock source.

```sh
python3 -I -B EXP/verify_source.py --hepta CORE --z3-package Z3 --output EXP/NEW_SOURCE_PROOFS.json.gz
# The qualifier checks the published immutable ACTUAL_SOURCE_PROOFS.json.gz
# against the verified Core; the fresh proof is independently comparable.
python3 -I -B EXP/qualify_div.py --hepta CORE --rustc RUSTC --output NEW_X64
python3 -I -B EXP/qualify_a64.py --hepta CORE --full-experiment NEW_X64 --reference NEW_X64/rust_reference --toolcache AARCH64_CACHE --output NEW_A64
```

Preserves exact HIA source, source proof with concrete queries, Rust
independent reference, standalone native and guest qualifications, C guest
observer, actual three-machine-artifact ZIP, compressed report with
concrete boundary rows, x64 summary and A64 terminal receipt. No claim
of typed FP, absolute or full backend safety, physical ARM,
production qualification or universal performance advantage.
