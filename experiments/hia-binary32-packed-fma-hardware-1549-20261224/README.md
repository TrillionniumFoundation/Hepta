# Explicit two packed binary32 hardware FMA lanes

Additive selected feature-specific packet on pure FP32 fallback #1698
`28e3fa7c5eff5a51c92629bb015230b3c005c715`, exact unchanged stock
Hepta #1549 `50fa70272c8f5528172b644b21d3d5630890e451` tree
`7525e5bbc2edd81efe5c127950244954aa06df04`. Raw u64 a,b,c each pack
two binary32 lanes; raw u64 result packs independent low32/high32 fused
a*b+c with true one-round RNE, per-lane canonical positive quiet NaN
0x7fc00000, signed zero, gradual subnormal, finite overflow. No ordinary
f32/vector type, default profile, owner, installation or production
authority changes; previous f64 and pure FP32 fallback unchanged.

- Select x64 only after actual CPUID FMA3/XSAVE/OSXSAVE/AVX and XCR0 XMM/YMM
  state gate. MOVQ exact packed bits, upper64 zero; one VFMADD213PS
  (C4 E2 71 A8 C2), unused upper two zero lanes ignored, not claimed as
  qualified outputs. VZEROUPPER caller-clobbered upper YMM state.
  Restore MXCSR exactly and stack. Per-lane integer NaN canonicalization
  then disjoint result repacking. Six actual missing-feature controls
  refuse unsupported state, no unsupported packet execution.
- A64 FMOV D registers, FMLA V2.2S,V0.2S,V1.2S (0x0e21cc02), FMOV X0,
  independent lane compare/select/repack. Actual guest HWCAP FP+ASIMD
  checked before execution. Save/restore exact FPCR/FPSR with ISB; private
  RNE and no flush. No physical ARM claim.
- Selected machine encodings cross-checked with independent test-only
  assembler/disassembler; packet bytes originate from actual ordinary
  integer HIA source, not external assembler/compiler.
- Five fresh UNSAT obligations for raw binary32 NaN-mask and independent
  canonical lane packing, exact input split and literal IEEE FPA fused
  result; previous pure 25 actual block/dyadic proofs and exact rational
  source remain the basis. Conditional on selected ISA semantics, not a
  whole ISA/silicon or ordinary language refinement proof.
- 149 actual stock VM/x64/A64 producer calls each, 202 exact byte/extent
  decoder negatives, independent linked code mutant refusals. Actual
  106-byte x64 and 92-byte A64 packets; exact loaded RX text pre/post.
  Entire prior 151,077 packed pairs (each lane all 146,965 scalar rows
  plus4,112 cross-lane controls) and independent actual Rust/C++ float
  reference replay and rational custody. Actual x64 161,621/A64 guest
  160,303 packed result/ABI/FP state calls, 323,242/320,606 output lanes
  respectively. Original guest CPU30/AS256MiB/stack8MiB/FS16MiB/FD32/core0
  caps verified inside/outside. Ordinary typed FP/vector refusals
  unchanged; no general vector API claim.

Reproduce `python3 -I -B qualify.py --hepta <exact stock> --prior
<#1698 actual pure output> --toolcache <original pinned A64 toolcache>
--z3-package <Z3 4.15.4> --output <fresh external output>`.
Actual uncompressed qualification report 45,133 bytes SHA256
`91a02873421ae0a5b4ee0b8c72903901f2ba51561b3ddf3fa2f37f57faaa4273`.

## Actual feature-matched packed SIMD benchmark

Same raw u64 triple/result across pure HIA, hardware packet, actual
independently compiled Rust/C++ packed binary32 FMA intrinsics scoped/
unscoped. Both compiler references use actual packed VFMADDPS instruction
(disassembly checked) and same zero high64 input rule. Compiler SIMD target
features enabled only after actual native FMA3+AVX/OS state gate.
No separately rounded or deliberately inferior baseline. All 151,077
packed tuples ×6 arms (906,462 correctness calls, 1,812,924 lane values);
11,862 alternate mode/ABI checks per scoped compiler. Exact sealed
images and loaded packet bytes before/after. Six balanced rotations,
8,192 evenly spaced pairs per all-normal stratum (49,396 population) and
any nonnormal lane input stratum (101,681), 72 measured rows. Shared
virtual-host noise; CPU/wall retained independently.

Paired CPU HIA packet/pure .0228 normal/.0271 edge (~44x/37x faster).
Packet/unscoped Rust 2.14–3.25x and C++ 2.24–2.53x slower. Scoped C++
packet .805–.834 (lower measured time); scoped Rust 1.021–1.170 (slower).
Negative results retained; no universal ranking or ordinary typed/vector
qualification. Actual benchmark uncompressed 25,751 bytes SHA256
`d3c9e69c52d0466df7c2e93876ff1a77d0fdbf48694283141c3b5dc9a0fc4b72`.
