# Pure HIA binary64 bitpattern multiplication, RNE

This additive experiment is pinned to the unchanged stock Hepta source
`50fa70272c8f5528172b644b21d3d5630890e451` (tree
`7525e5bbc2edd81efe5c127950244954aa06df04`). It exports
`binary64_mul_bits(a:u64,b:u64)->u64 effects(trap)` in ordinary Core v8.
No typed f64 admission, backend/compiler default, installed service or
provider changes. This is integer bit transport, not a typed FP ABI.

## Arithmetic

The candidate preserves the previous bit-pattern policy: IEEE binary64
round to nearest, ties to even; XOR sign including zero and infinity;
gradual subnormals; signed infinity on overflow; canonical positive quiet
NaN 0x7ff8000000000000 for any NaN or zero-times-infinity. NaN payloads,
signaling state and FP exception flags are not propagated.

For positive finite operands, decode significand and effective encoded
exponent; normalize each significand into [2^52,2^53) by exact doubling
and exponent descent (at most 52 iterations). The offset exponent is
effective encoded exponent+64, including normalized subnormal operands.
The exact product of the two 53-bit significands is a 105- or 106-bit
unsigned value. `mul128` forms its exact two limbs. Shift by 49 or 50
with sticky to get a normalized 56-bit extended significand; sum offset
exponents and the normalization carry. The result effective encoded
exponent = sum-1151. For encoded exponent <=0, one extra jam shift
supports gradual underflow; for exponent >=2047, return signed infinity.
The existing `round_pack` makes precisely one RNE decision, including
carry from max subnormal or max finite. All HIA arithmetic is stock
integer source, with deliberate checked shifts.

The exact full source bodies of `mul128` from #1605
(22ed6aae19ad8d011ebc2d3b12b1c6fa5e4763bb) and `shift_jam` /
`round_pack` from #1618 (28a9dccc03e08b52e19c42bedc703e229663528f)
are independently compared to their immutable published Git objects.
The original proof reports are pinned and re-read (5 and 21 actual
prior UNSAT queries); their body scope is unchanged.

## Actual checks

* 7 functions, 156 verified Core operations. Source SHA256
  269b0caa2404a791460507e144b00d99398db57238f237b8b2abb4a38c848e2d;
  canonical verified Core SHA256
  2d03ffb0a9284466b2b7f82311d2abcab09c20d759684456c34420162e87ab8d.
* 18 new actual Z3 4.15.4 UNSAT source obligations: exact special
  selectors and signs; normalization entry, step and termination
  invariants; exact full128-to-56 jam and normalization; underflow,
  overflow and round-pack domain; compositional two-stage jam equality
  for all feasible distances; strict half-side preservation; exponent
  sum no wrap. SMT queries and previous body/report pins preserved.
  The elementary loop and scaled-product composition is explicit; the
  abstract multiplication limb proof is compositional and does not claim
  an all-pair IEEE/ISA refinement theorem.
* 6 actual independently discriminating stock-VM mutation controls:
  incorrect ties-up, underflow sticky loss, invalid NaN, sign OR,
  product normalization threshold and underflow exponent distance.
  An initial threshold mutant at 1.5*1.5 was not discriminating (round
  carry compensated); the final threshold negative deliberately forces
  premature normalization at 1*1. No mutant machine code was executed.
* 301,124 input pairs: 1,444 signed Cartesian boundary pairs, 68,976
  exponent-sum boundary strata, 98,208 all-normal-exponent exact-tie
  neighbors, 66,960 all-subnormal-leading-bit boundary pairs (both
  orders and signs), 65,536 seeded random raw pairs. Independent exact
  arbitrary-precision integer-times-power-of-two rational computation
  and ordinary compiled Rust1.95 binary64 multiplication agree on every
  result, including canonical special values. 1,802 inputs additionally
  executed in the original stock VM.
* Actual direct x86-64 machine execution: 301,124 calls, every result
  equal to both independent references. Full 6,735-byte linked text
  pre/post equality, independently checked 16 original call relocations,
  two altered linked-text negatives refuse without execution. No C,
  Rust, LLVM or traditional assembler generated the HIA text; ordinary
  linker supplies the selected shared object, and Rust compiles only
  the independent oracle.
* Actual same AArch64 stock object re-emitted byte-identically to the
  initial archive, linked to the bounded C observer, and executed in
  Debian QEMU10.0.13 user mode: 301,124 guest calls, exact same packed
  rows. Full 7,308-byte loaded HIA linked text pre/post; 8 function spans,
  16 exact CALL26 relocations (9 internal,7 abort), 2 altered link
  negatives refused without execution; host and guest CPU30s,
  AS256MiB/stack8MiB/FS16MiB/FD32/core0; exit0, stderr0. This is actual
  guest machine execution, not physical ARM, macOS, Android or installed
  runtime qualification. The earlier x64 report correctly retains the
  A64 object-only scope at that earlier observation.
* Complete native/reference packed rows: little-endian u64 (a,b,result),
  total 7,226,976 bytes, SHA256
  07d7059ac85c359e67185735670bb805edb287d8e809cb953e175ec8f0cc3320.
  A64 fixture carries those exact rows.

## Reproduction

Use an exact clean stock source checkout and the published experiment
directory. Run the following using an already available pinned
Z34.15.4 package, Rust1.95 compiler and verified official Debian
AArch64 toolcache (the original pinned binaries and package extents
are checked by the script). Outputs must be new, outside source.

```sh
python3 -I -B EXP/verify_source.py --hepta CORE --z3-package Z3 --output EXP/NEW_SOURCE_PROOFS.json.gz
# The qualifier checks the published immutable ACTUAL_SOURCE_PROOFS.json.gz
# against the exact verified Core; the fresh proof can be compared.
python3 -I -B EXP/qualify_mul.py --hepta CORE --rustc RUSTC --output NEW_X64
python3 -I -B EXP/qualify_a64.py --hepta CORE --full-experiment NEW_X64 --reference NEW_X64/rust_reference --toolcache AARCH64_CACHE --output NEW_A64
```

Preserved files: actual source, standalone source proof, Rust oracle,
stock native and A64 guest qualifiers, C guest observer, original
machine archive (three objects/images), compressed actual x64 report
with concrete boundary rows, source proof queries, x64 summary and
actual A64 terminal report. No private paths or external service data.
No claim of a typed FP ABI, complete formal safety, universal performance
advantage, physical target or production qualification.
