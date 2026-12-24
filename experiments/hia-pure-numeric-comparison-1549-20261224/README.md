# Pure FP32/FP64 ordered predicates and explicit raw encoding total order

Separate bounded experimental source on stock Hepta `50fa70272c8f5528172b644b21d3d5630890e451` / `7525e5bbc2edd81efe5c127950244954aa06df04`. No ordinary type/opcode/grammar/verifier/VM/backend/default/owner/install change. `binary_numeric_compare.hepta` is deterministically authored by `raw.py`, ten raw pure integer functions. There is no machine floating-point arithmetic or FP comparison instruction in the HIA implementation. Scalar FP32 uses low 32 bits of raw u64 and explicitly discards upper bits; scalar FP64 uses all 64 bits.

## Precise semantics

Ordered mask per lane has bits `eq=1`, `lt=2`, `le=4`, `gt=8`, `ge=16`, `unordered=32`. NaN of either sign, payload, or signaling/quiet bit sets **unordered only**, with all five ordered predicates false. +0 and -0 are ordered equal (eq/le/ge true, lt/gt/unordered false). Negative and positive infinities order mathematically; finite/subnormal comparisons use exact bit order. No IEEE flags or NaN quieting side effect is claimed; values are only immutable raw encodings. Packed pair mask stores lane0 in bits 0..5 and lane1 in bits 8..13; unused bits are zero.

`raw_total_cmp` is deliberately a **raw encoding** total comparator (`0 less, 1 equal, 2 greater`), exactly matching Rust f32/f64 `total_cmp` on the actual independent reference. It is not an arithmetic canonical-NaN comparator and does not claim universal implementation-specific IEEE totalOrder conventions. For these encodings its exact field order is: negative sign before positive sign; same positive sign orders exponent/fraction lexicographically ascending; same negative sign reverses both. Therefore -0 precedes +0; negative NaNs precede negative infinity; positive NaNs follow positive infinity; payloads and signaling/quiet bits are preserved, ordered by the raw fraction field ascending for positive and descending for negative. Code 1 only for identical raw bit patterns. Packed pair order returns two independent 2-bit codes, lane0 bits0–1 and lane1 bits2–3; no whole-vector lexicographic comparison is implied. The separate arithmetic canonical NaN policy remains unchanged.

The detached `hia-numeric-compare.v1` profile has an exact seven-line ASCII LF source grammar, two bits-carrier parameters, explicit `fp.from_bits` for each operand, exactly one of six explicit predicates or `fp.raw_total_cmp`, and a raw return. Scalar returns `bool` (raw integer 0/1) or `order`; two fixed lanes return `mask2` (lane0 bit0, lane1 bit1) or `order2`. `vec2f32` uses one raw packed u64; `vec2f64` uses two raw u64 words per input, four private argument words. There is one raw integer result; no ordinary typed FP or hardware SIMD ABI is admitted. Example:

```text
hia-numeric-compare.v1 vec2f32
fn entry(a:bits2x32,b:bits2x32) -> mask2
  x:vec2f32 = fp.from_bits(a)
  y:vec2f32 = fp.from_bits(b)
  r:mask2 = fp.lt(x,y)
  ret(r)
end
```

## Actual validation

An independent symbolic interpreter reads the actual verified straight-line Core and proves against direct Z3 FPA predicates, independent sign/exponent/fraction total-order formulas, reversal and transitivity, pair lane placement, and immutable prior FP64 partial-order source (#1587, `f360e0af6f72db4007d5095898eba1e1a0fc2f6e`). 13 actual **all-input UNSAT** raw queries, four SAT source/NaN mutation controls (not machine executed). 28 actual **all-input UNSAT** detached wrapper queries directly against independent FPA/fieldwise specifications, including swapped operand order in typed fixtures. No timeout or assumed result is counted as an UNSAT proof. This is exact finite-width source semantic evidence, not an all-machine/compiler/silicon or whole-language soundness theorem.

Independent exact signed integer values in minimum-subnormal units and independent sign/field reference agree with actual Rust f32/f64 six ordered predicates and `total_cmp` on 8,324 FP32 and 29,828 FP64 pairs (signed edge Cartesian, all exponent/fraction strata, NaN and adjacent/payload cases, random). Actual stock x64 raw calls 152,608 +340 VM; 28 typed fixtures/7,168 actual x64 calls +420 VM; thirteen detached source refusals and five unchanged ordinary stock typed FP/SIMD refusals. All typed original raw function dictionaries and source byte spans are preserved; binary32 scalar raw dirty-high calls explicitly compare correct low bits.

Exact AArch64 re-emission matches prior object byte hashes, source/Core/map and reference trace for all 36 selected guest image runs (28 typed objects and eight selected raw exports). Actual original capped QEMU A64: **159,776 baseline native calls +12,572 alternate FP-environment calls +112 scalar dirty-u32 calls =172,460 actual raw ABI calls**. 480 original function spans, 1,084 exact CALL26 targets (696 internal, 388 abort), complete loaded text pre/post, 72 altered linked-image refusals not executed. Prior exact #1711 observer checks complete X0, X30/SP/X18/X19–29/D8–15, FPCR/FPSR and original caps on host and guest. This is not physical ARM64 target execution or an ordinary typed ABI qualification.

Reproduce with exact stock checkout having the prior immutable source object, Z3 4.15.4, Rust1.95, existing Debian A64 toolcache and exact #1711 observer:

```sh
PYTHONDONTWRITEBYTECODE=1 python -B qualify.py --hepta /path/to/stock --rustc /path/to/rustc --z3-package /path/to/z3 --output ./actual
PYTHONDONTWRITEBYTECODE=1 python -B qualify_a64.py --hepta /path/to/stock --prior . --observer /path/to/exact-1711/observer.c --toolcache /path/to/toolcache --output ./actual-a64
```

Use a fresh private source copy without prior output directories; exact prior terminal report and observer bytes are verified. Two compact terminal reports preserve exact source, proof, trace, object, cap and ABI receipts; no bulk binaries/private paths. Next numeric conversion gaps include exact raw FP32↔FP64 widening/narrowing RNE and FP32 integer/Q32 status/value conversions; existing FP64 integer/Q32 evidence is separate. Ordinary typed FP/SIMD ABI, production/native selfhost integration, complete formal refinement and physical targets remain separate.
