# Pure HIA binary64 fused multiply-add (one final RNE)

Exact stock Hepta #1549 source
`50fa70272c8f5528172b644b21d3d5630890e451` tree
`7525e5bbc2edd81efe5c127950244954aa06df04`. Additive pure integer source
experiment: `binary64_fma_bits(a:u64,b:u64,c:u64)->u64`. Computes a*b+c
with one final round-to-nearest-even; NOT multiply then separately rounded
addition. Raw u64 integer registers, not typed f64, no ordinary grammar,
default, owner, production installation or runtime changes.

Special policy: any NaN input, 0*Inf, or opposite-signed infinite product
and addend gives canonical positive quiet NaN 0x7ff8000000000000. Infinity
otherwise propagates correctly. Exact cancellation returns +0; signed
zero product and zero addend preserve common sign; negative tiny exact
nonzero rounds to negative zero. Gradual underflow, finite overflow and
all sign cases. No IEEE exception flag or NaN payload/sign propagation.

The exact prior mul128, normalize_sig, round_pack and shift_jam bodies
from #1626 are reused byte-for-byte. Normalize product and addend in a
128-bit dyadic window with leading bit119. Product retains all 106 bits
(no intermediate rounding). Align smaller by floor plus exact sticky.
For subtraction, subtract its floor and an additional unit iff discarded
fraction is nonzero: the resulting integer plus positive complementary
fraction is exact. Sticky alignment needs exponent distance >=15,
therefore at most one cancellation left normalization, and residual
fraction below two units cannot carry out of the even low word. Deep
cancellation only when alignment exact. Extract one high extended
significand with final jam and use prior exact RNE round_pack; bias and
subnormal shift exact. 24 actual source-block/dyadic invariant UNSAT
obligations, conditional mathematical composition, not monolithic full
FPA or universal backend/silicon proof.

Actual independent arbitrary-precision signed dyadic rational oracle and
pinned Rust 1.95 `mul_add`, C++ `std::fma`, all 197,526 triples identical.
34,781 of those differ from the separately rounded multiply/add reference
(including overflow cancellation, exact product rounding residual, tiny
ties). All signed boundary Cartesian, every exponent alignment neighbor,
cancellation strata and random triples. 489 actual stock VM calls plus
five actual source-mutant counterexamples, no mutant machine executed.
The first final-jam negative stimulus was an odd lower tie whose result
didn't expose the mutation; explicitly rejected as an ineffective control,
then corrected to even lower tie plus tiny positive (original
0x3ff8000000000005, actual mutant 0x3ff8000000000004) and full unchanged
source/target qualification rerun.

197,526 each actual stock direct native x64 and capped QEMU AArch64
guest pure integer calls, exact independent linker/relocation and loaded
text pre/post, unchanged original FP environment; matching FNV
0dff9e74f83b9726. Original A64 CPU30/AS256MiB/stack8MiB/FS16MiB/FD32/core0
hard caps verified inside/outside, no physical ARM claim. Original
typed f32/f64/vector refusal controls remain unchanged.

Reproduce `python3 -I -B prove_source.py --hepta <exact clean stock>
--z3-package <Z3 4.15.4> --output ACTUAL_SOURCE_PROOFS.json.gz` with
fresh output; then `qualify_pure.py --hepta <same stock> --rustc <pinned
Rust1.95> --toolcache <exact original AArch64 toolcache> --output <fresh
external dir>`. Actual source proof uncompressed 7,635 bytes SHA256
`0e60ebc176f195416130c3fa002259e4bb116a1188f860498611ea8f376110ea`;
actual full report 19,429 bytes SHA256
`6bda9b0fd094e0d686bde1b3979f1a38188c10ad358429d11f7568d9a53d552d`.
Hardware FMA feature-specific candidate is separate, not part of this
pure qualification and not required by its target profile.
