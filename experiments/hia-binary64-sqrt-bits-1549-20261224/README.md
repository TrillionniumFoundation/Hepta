# Pure HIA binary64 square root, RNE

Additive experiment on unchanged stock source exact
`50fa70272c8f5528172b644b21d3d5630890e451` (tree
`7525e5bbc2edd81efe5c127950244954aa06df04`).
Exports `binary64_sqrt_bits(a:u64)->u64 effects(trap)` in Core v8.
Raw integer bit transport only; no typed f64 ABI or grammar change.

For positive finite inputs normalize significand m in [2^52,2^53)
with exponent offset e, input m*2^(e-1139). Parity of unbiased
exponent e-1087 is odd=(e+1)&1. Desired extended significand is the
square root of the exact integer N=m*2^(58+odd), range [2^110,2^112).
The stream m<<(10+odd) supplies 32 pairs of top bits followed by
24 zero pairs. A fixed 56-step restoring integer square root maintains
q^2+r=prefix, 0<=r<2q+1. Each next pair d computes bit iff
4r+d>=4q+1, q'=2q+bit,r'=4r+d-bit*(4q+1). The exact final root
q=floor(sqrt(N)) is normalized in [2^55,2^56); nonzero remainder
means nonzero fractional tail and sets sticky. Final effective
encoded exponent floor((e-1)/2)+480 is always 486..1534.
Use unchanged exact prior `round_pack` for one RNE decision. Positive
finite inputs, including subnormals, always produce a normal finite output.
Preserve ±0 and positive infinity bitwise, canonical positive qNaN
for any NaN or any negative nonzero (including negative infinity).
No signaling or payload propagation, no FP exception flags.

Both reused HIA function bodies `normalize_sig` and `round_pack`
match exact published #1628 source
ce517c09735437bd1db844a2fd83d29814cd6d8f (prior proof receipt
pinned). All new source is pure integer arithmetic, fixed loop and
checked shifts; no FP instruction is emitted.

## Actual validation

* 4 functions,112 verified Core operations. Source5662 SHA256
  f1cacaa422a4a422448a0f569dc55eedefc38d9073ea28af600e570566a22584;
  canonical Core13621 SHA256
  edfad9e9b38d054aa5c99a92eed7dbd33d3786fae5b3f8bd4efb349ee217a32b.
* 19 new actual Z3 4.15.4 UNSAT obligations, source exact special
  selectors, parity, input stream and exponent bounds, actual
  fixed count and digit transition, nonwrapping scales, remainder
  invariant, separate integer prefix identity, complete stream
  reconstruction, final jam and round-pack domain. Integer induction
  over 56 steps is explicit. This is scoped source proof, not whole
  all-input IEEE/ISA refinement.
* 7 actual stock VM mutants rejected by independent result comparison:
  missing remainder sticky, invalid NaN, signed-zero loss, wrong
  iteration count, parity, root trial factor and output exponent bias.
  An initial strict-trial-comparison mutation at sqrt(1) was not
  discriminating after final RNE; a discriminating wrong trial-factor
  negative replaced it. No mutant machine was executed.
* 274,734 inputs: 38 signed boundaries, 110,538 all exponent/fraction/
  sign strata, 98,208 squared output-midpoint neighbors across every
  normal exponent, 414 subnormal leading-position rows, 65,536 seeded
  random raw inputs. Exact independent arbitrary precision isqrt at
  the final binary64 quantum, compare 4*N with (2*q+1)^2, then one
  RNE. This is structurally different from HIA extended-precision
  restoring algorithm. Rust1.95 hardware f64.sqrt reference matches
  every independent row. 1,394 stock VM rows.
* Actual direct x86-64 native calls 274,734 all exact. Entire 4,718
  linked HIA text bytes pre/post, 8 original call relocations and
  two altered link negatives rejected without execution.
* Actual identical stock AArch64 re-emitted archive object, linked
  to the C observer and executed in QEMU10.0.13 user mode: 274,734
  guest calls all exact. 5,000 loaded HIA text bytes pre/post;
  5 exact function spans; 8 CALL26 (4 internal,4 abort); two link
  mutation controls refused without execution. Host and guest CPU30s,
  AS256MiB/stack8MiB/FS16MiB/FD32/core0, exit0 stderr0.
  Earlier x64 report retains its object-only A64 scope; the separate
  final guest receipt is actual emulation, not physical ARM.
* Exact packed little-endian u64(input,result) rows total 4,395,744
  bytes SHA256 a5a4d7966fe7a8d1c30efecf73a0d03217724ebdebac7edc716b2625a0bf264d.

## Reproduction

Use an exact clean #1549 stock checkout, immutable experiment ancestors,
existing Z3 4.15.4, Rust1.95 and pinned official Debian AArch64 toolcache.
New outputs outside stock source; independent prior proof and exact
package/binary identities checked.

```sh
python3 -I -B EXP/verify_source.py --hepta CORE --z3-package Z3 --output EXP/NEW_SOURCE_PROOFS.json.gz
python3 -I -B EXP/qualify_sqrt.py --hepta CORE --rustc RUSTC --output NEW_X64
python3 -I -B EXP/qualify_a64.py --hepta CORE --full-experiment NEW_X64 --reference NEW_X64/rust_reference --toolcache AARCH64_CACHE --output NEW_A64
```

Preserved exact HIA source, source proof queries, independent Rust
reference and exact integer oracle, C guest observer, direct machine
artifact archive, compact actual source/native/guest evidence.
No production/default/owner/install change, typed FP, universal
performance or complete formal safety claim.
