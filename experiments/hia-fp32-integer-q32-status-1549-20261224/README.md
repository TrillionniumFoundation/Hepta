# Direct FP32 signed/unsigned integer and Q32 conversion/status profile

Independent bounded experiment on exact stock Hepta `50fa70272c8f5528172b644b21d3d5630890e451` / `7525e5bbc2edd81efe5c127950244954aa06df04`. The original #1730 FP32 `floor64`, `shift_jam`, `round32` and #1652 FP64/integer `highest_bit` helpers are selected by exact immutable source/Core pins and preserve the original canonical function dictionaries. New `binary32_integer_q32.hepta` is mechanically authored from those pinned sources by `raw.py`, 19 functions, 12 raw exports. No binary64 floating cast or intermediate arithmetic: new forward path aligns integer magnitude directly to the p24 guard/round/sticky domain and rounds once; reverse derives exact binary32 significand and scale. Prior FP64 integer/Q32 and FP32 width conversion experiments remain unchanged.

## Raw semantics and status

Four independent forward modes: unsigned `u64`, signed two's-complement `i64`, unsigned raw Q32, signed raw Q32, each to FP32 RNE. Q32 represents exact integer times `2^-32`; integer zero converts to positive FP zero. Signed min magnitude is correctly decoded modularly. Highest set bit `p` determines one left align or right-jam to bit26 and biased exponent `p+127-scale`. Rounding uses prior exact `round32` once. All nonzero input magnitudes produce normal finite FP32; no conversion via rounded FP64.

Reverse modes convert FP32 to those same four integer/Q32 carriers under RNE. The exact normal significand is 24 bits; scale0 or32. Effective exponent `e+scale` below126 rounds magnitude zero (including all subnormals), 126..149 uses a bounded exact 1..24 right shift quotient/remainder RNE, 150..190 uses exact 0..40 left shift, ≥191 exceeds raw u64 range. Apply signed/unsigned range **after rounding**. Signed `-2^63` accepted, `+2^63` rejected; negative unsigned accepted only if rounded magnitude zero, including signed zero and negative half tie. Status codes: 0 success, 1 NaN, 2 infinity, 3 finite range/invalid negative unsigned; every refusal returns raw value bits0. NaN and infinity are classified from the original FP32 bits, not a scaled intermediate. Upper raw input bits are ignored for FP32 reverse. No floating flags, NaN payload policy beyond classification, or alternate rounding is specified.

## Detached type source profile

`hia-numeric-fp32-integer.v1` carries eight explicitly versioned direction modes for scalar forward/reverse and scaled/unscaled signed/unsigned values. Exact bit carrier, identity from/to bits, explicit `fp.from_integer.rne`, `fp.from_q32.rne`, `fp.to_integer.rne.status`, `fp.to_q32.rne.status`, and a status-value result carrier for reverse. Example:

```text
hia-numeric-fp32-integer.v1 f32_to_i64_q32
fn entry(a:bits32) -> i64q32bits_status_value
  x:f32 = fp.from_bits(a)
  y:iq32_status = fp.to_q32.rne.status(x)
  r:i64q32bits_status_value = int.status_bits(y)
  ret(r)
end
```

Reverse status and value are **two separate single-result raw private exports**; no atomic multi-result FP ABI. Forward has one raw `u32` result. Signed semantics are explicit two's-complement bits. Ordinary FP32/64/SIMD admission and production tool routing untouched; no generic typed ABI claim.

## Actual proof and cross-reference

Fourteen actual conditional source UNSAT (exact highest bit and alignment/jam domain, signed magnitude, reverse exponent/scale/range, independent additive-bias RNE and output/status composition). **All twelve actual direct full-input Z3 FPA queries UNSAT**, covering the four forward, four reverse status and four reverse value modes with exact original classification and range guards. The independent direct FPA model scales by a power of two; for forward Q32, scaling is exact and commutes with rounding because nonzero outputs remain normal. The actual HIA source instead aligns directly to the scaled integer exponent, so no FP64 input or double rounding. Four SAT actual source mutants distinguish lost sticky, ties-up, signed positive range and negative-zero unsigned refusal. Twelve further typed all-input wrapper UNSAT conditional on those exact raw semantics. No direct SMT timeout was counted as success. These bounded source results are not whole machine/ABI/backend or absolute safety proof.

Independent exact integer-times-powers-of-two RNE and actual Rust `f32`/C++ `float` conversion/status references agree on **9,679** forward integer and **11,894** reverse FP32 corpus rows, including all leading-bit and exponent/scale strata, exact midpoint ±1, signed edge, NaN/Inf, random and dirty high bits for raw FP32. Actual stock x64 raw **133,868** calls +468 VM; eight detached profiles/3,072 logical rows, **4,608** x64 typed calls +252 VM; twelve detached refusal controls and five unchanged ordinary type refusals.

Twenty selected A64 guest image runs, exact source/Core/map/object/reference trace: **138,476 baseline native calls +10,108 alternate FP-environment calls +64 dirty-high scalar controls =148,648 actual original-capped QEMU AArch64 raw ABI calls**. 548 exact function spans,900 actual CALL26 (508 internal/392 abort), full mapped text pre/post,40 altered linked-image refusals without execution. Complete X0, X30/SP/X18/X19–29/D8–15/FPCR/FPSR checked by the exact prior #1711 observer. Initial observer script included an unused import and stopped before any execution; corrected harness, full exact replay passed. No physical A64, ordinary typed/default, installed provider, real owner route or hardware SIMD ABI claim.

Reproduce with exact #1730 raw source `binary32_full.hepta`, stock checkout with exact #1652 source Git object, Z3 4.15.4, pinned previous Rust/C++ and Debian A64 toolcache. The exact #1711 observer SHA `dbcdc040f00b882bde83ce3ad293f2710c06e5008a2663c9b6776b443ea141af` and first report are verified by the second qualification:

```sh
PYTHONDONTWRITEBYTECODE=1 python -B qualify.py --hepta /path/to/stock --base /path/to/1730/binary32_full.hepta --rustc /path/to/rustc --z3-package /path/to/z3 --output ./actual
PYTHONDONTWRITEBYTECODE=1 python -B qualify_a64.py --hepta /path/to/stock --prior . --base /path/to/1730/binary32_full.hepta --observer /path/to/1711/observer.c --toolcache /path/to/toolcache --output ./actual-a64
```

Use fresh private source and output directories; exact earlier object and trace inputs must match. Two actual compact reports retain all proof/trace/source/object/cap/status evidence with no private paths or bulky binaries. The bounded pure numeric FP32/64 raw same-width arithmetic, comparison, conversion and detached profiles now have meaningful machine evidence; ordinary canonical typed language/native selfhost, ABI, physical target, broad refinement and installed tool closure remain separate.
