# Exact FP32↔FP64 raw widening and narrowing

Separate bounded source experiment on exact stock Hepta `50fa70272c8f5528172b644b21d3d5630890e451` / `7525e5bbc2edd81efe5c127950244954aa06df04`. Four previous helpers (`normalize32`, `floor64`, `shift_jam`, `round32`) extracted from exact #1730 raw source preserve canonical function dictionaries. No ordinary type, opcode, verifier, VM, native backend, typed ABI, default, installation, owner or production change. New raw functions use only integer bit operations, exact exponent arithmetic and previously authored integer rounding; no floating cast or intermediate FP64 arithmetic/double rounding in the HIA implementation.

**FP32 → FP64 widening:** explicit normal exponent `+896`, fraction left-shift by 29; nonzero subnormal normalized by the prior exact integer helper, with target exponent `offset+864`. Target sign shifts to bit63. All finite FP32 values widen exactly; signed zeros and infinities are preserved, every NaN maps to positive canonical qNaN `0x7ff8000000000000`. Upper raw input bits from a u64 register are ignored by the exact FP32 mask.

**FP64 → FP32 narrowing:** raw binary64 exponent `e` determines the exact rounding domain. NaN maps to `0x7fc00000`. `e<873` produces signed zero (strictly below half minimum FP32 subnormal); `873≤e<897` produces the subnormal region with a single `shift_jam(sig,923-e)` to the actual target FP32 quantum; `897≤e<1151` uses `shift_jam(sig,26)` and exponent `e-896`, with one exact `round32` RNE, including carry to infinity; `e≥1151` gives signed infinity. This is direct one-round narrowing, no compounded rounding or FP64 round-to-float intermediary. RNE uses exact guard/round/sticky, preserving ties-even, underflow, subnormal/normal transition and finite/overflow midpoint. FP exception flags and NaN payload propagation are outside this bounded semantics.

The separate `hia-numeric-width-cast.v1` detached grammar has four explicit directions: `f32_to_f64`, `f64_to_f32`, `vec2f32_to_vec2f64`, `vec2f64_to_vec2f32`. Exact single bit carrier, identity `fp.from_bits`/`fp.to_bits` and one `fp.widen.exact` or `fp.narrow.rne`; no implicit numeric conversion or mixed-width operation. Pair widening consumes packed raw u64 lane0/lane1 and returns **two independent single-result raw GPR exports**, not an atomic typed vector ABI. Pair narrowing takes two raw u64 inputs and returns one packed u64. Scalar raw u32/u64 argument/result wrappers preserve exact low bits. Example:

```text
hia-numeric-width-cast.v1 f64_to_f32
fn entry(a:bits64) -> bits32
  x:f64 = fp.from_bits(a)
  y:f32 = fp.narrow.rne(x)
  r:bits32 = fp.to_bits(y)
  ret(r)
end
```

## Actual results

Two actual **all-input UNSAT** queries prove the actual canonical width conversion source expressions equal direct Z3 FPA FP32→FP64 / FP64→FP32 (canonicalizing only NaN output), with no timeout/partition needed. Three all-input raw pair mapping UNSAT and five all-input detached typed wrapper UNSAT conditional on the already proven scalar conversions; three SAT actual source controls distinguish wrong widening exponent, wrong narrowing shift and lost midpoint sticky. This bounded source semantic proof is not whole machine/native compiler/silicon or ordinary language soundness.

Direct independent exact signed dyadic encoding and real Rust/C++ width casts match **6,690 FP32 values** and **35,320 FP64 values**, including every exponent field at several fraction strata, signed special/subnormal/normal cases, actual exact FP64 representations of FP32 midpoints and adjacent input bits, overflow threshold and random bits. New actual raw stock x64 native calls **90,710** +245 VM; four typed profiles/2,048 logical rows, **2,560 native calls** +115 VM. Eleven detached syntax/type controls and five unchanged stock ordinary FP/SIMD type refusals recorded.

Nine selected A64 guest linked image runs re-emitted exact prior byte-identical objects, preserved exact typed source/Core/map and independent result trace: **93,270 baseline native calls +6,167 alternate FP-environment calls +16 dirty scalar inputs =99,453 actual capped QEMU native ABI calls**. 125 exact function spans,238 CALL26 targets (143 internal/95 abort), complete mapped text pre/post and18 changed-image refusals without execution. Prior exact #1711 conformance observer checks complete X0 and X30/SP/X18/X19–29/D8–15/FPCR/FPSR using original host and guest caps. Initial guest observer harness attempt stopped before execution due to local variable shadowing of its AST module; corrected harness, complete unchanged-input replay passed. No physical A64 execution or ordinary typed/packed atomic ABI claimed.

Reproduce using exact #1730 raw source `binary32_full.hepta` (pinned exact source and Core), stock history, Z3 4.15.4, Rust1.95, C++20 and existing official A64 toolcache. Exact prior #1711 observer pinned SHA `dbcdc040f00b882bde83ce3ad293f2710c06e5008a2663c9b6776b443ea141af`:

```sh
PYTHONDONTWRITEBYTECODE=1 python -B qualify.py --hepta /path/to/stock --base /path/to/1730/binary32_full.hepta --rustc /path/to/rustc --z3-package /path/to/z3 --output ./actual
PYTHONDONTWRITEBYTECODE=1 python -B qualify_a64.py --hepta /path/to/stock --prior . --base /path/to/1730/binary32_full.hepta --observer /path/to/1711/observer.c --toolcache /path/to/toolcache --output ./actual-a64
```

Use fresh private output directories; the second command checks exact first actual report and object hashes. Two compact actual reports retain source/proof/object/reference/cap/ABI pins, no bulk binaries/private paths. Exact FP32 signed/unsigned integer and fixed-Q32/status conversions remain the next separate numeric gap. Ordinary typed FP32/FP64/SIMD ABI, integrated selfhost, physical targets and broader proof gates remain untouched.
