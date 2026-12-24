# Pure HIA packed binary32 fused multiply-add fallback

Exact unchanged stock Hepta #1549
`50fa70272c8f5528172b644b21d3d5630890e451` tree
`7525e5bbc2edd81efe5c127950244954aa06df04`.
Additive independent FP32 numerical experiment on #1694. Raw
`packed_binary32_fma(a:u64,b:u64,c:u64)->u64`, low32 and high32
represent independent binary32 lanes; result packed low32/high32. Exact
single-round a*b+c per lane. No ordinary f32/vector type, ABI, default,
owner, installation, runtime or production route changes. Prior f64
scalar/SIMD operations remain untouched.

Exact signed binary32 dyadic arithmetic, **not f64 accumulation then f32
conversion** (which could double round). Normalized 24-bit significands,
exact 48-bit product fits u64, bit55 window with 8/9 bit alignment and
addend shifted32; common exponent bias512. Smaller-alignment floor and
exact sticky, opposite-sign directional correction subtracts floor plus
one if lost fraction. Sticky occurs only distance>=9, limiting
cancellation to at most one left normalization; the unknown fraction
below two units cannot cross final 29-bit extraction quantum. Deep
cancellation only on exact alignment. One final binary32 RNE with
gradual subnormal jam, finite overflow, signed zero. Any input NaN, 0*Inf
or opposite-signed product and addend infinity canonical positive quiet
NaN Bits0x7fc00000. No exception flag/payload propagation. Final lane
packing is disjoint. 25 actual canonical source block/dyadic invariant
UNSAT obligations; conditional composition, not a monolithic all-triple
FPA or whole backend/silicon proof.

Actual independent exact integer signed dyadic oracle and pinned Rust
f32 `mul_add`, C++ float `std::fma` agree on all 151,077 packed tuples.
Each lane independently receives all 146,965 scalar corpus rows (bijective
step11 permutation), plus 4,112 fixed opposite-lane finite/NaN controls.
7,148 scalar rows differ from separately rounded product/add reference.
533 actual stock VM comparisons, five actual source mutants detected
(including directional subtraction, final sticky, invalid NaN, signed zero
and wrong high-lane selection), mutants not machine executed. Initial
isolated SSA name refusal corrected without altering verifier; proof
report variable-shadow fixed and all unchanged 25 proofs rerun.

151,077 actual stock direct x64 and capped QEMU A64 guest packed calls,
302,154 separately exact lane outputs per target; matching FNV
cd17fe3fd424e374, original FP environment and exact linked text before/
after, independent relocation mutations refused. Original guest
CPU30s/AS256MiB/stack8MiB/FS16MiB/FD32/core0 caps verified inside/outside.
No physical ARM execution. Stock typed f32/f64/vec4f32 rejection unchanged.

Reproduce `python3 -I -B prove_source.py --hepta <exact stock>
--z3-package <Z3 4.15.4> --output ACTUAL_SOURCE_PROOFS.json.gz` then
`qualify_pure.py --hepta <same stock> --rustc <Rust1.95 toolchain>
--toolcache <exact prior A64 toolcache> --output <fresh external dir>`.
Actual proof 6,807 bytes uncompressed SHA256
`911a4e945cd67812721fd56b8e6d87353a69e230438ed90d6f8a327d1924482a`.
Actual qualification report 20,072 bytes SHA256
`ea8a817863c7a46ac24d93f56bed712d0bed2b2f21c03d4ba8d56c23cf37ad95`.
Hardware FMA3/NEON candidate is separately selected and not required by
this pure target profile.
