# Explicit two-lane raw binary64 fused multiply-add packet

Additive fixed bounded experiment on feature-selected scalar FMA #1688
`fb880efb38bd7bad74828b4fe1c0e746479ceea7`, exact unchanged stock #1549
`50fa70272c8f5528172b644b21d3d5630890e451` tree
`7525e5bbc2edd81efe5c127950244954aa06df04`. The earlier pure FMA #1685
and feature-selected scalar FMA remain untouched. No ordinary vector
type, typed/default/backend profile, owner/installation/production
authority changes. Explicit raw integer-register ABI only:
(a0,b0,c0,a1,b1,c1)->(r0:u64,r1:u64), return RAX/RDX or X0/X1,
one exact single-round a*b+c per lane, canonical NaN independently.
No memory pointer, no general vector ABI claim.

- x64: bitwise MOVQ and SSE2 PUNPCKLQDQ assemble two binary64 lanes for
  A/B/C, exactly one VFMADD213PD XMM0,XMM1,XMM2 (C4 E2 F1 A8 C2);
  independently extract both result words, VZEROUPPER caller-clobbered
  upper YMM state, restore private MXCSR and SP, canonicalize each
  result separately. Same actual FMA3+XSAVE+OSXSAVE+AVX and XCR0 XMM/YMM
  gate before executing any packed packet. Six missing-feature controls
  refuse, no unsupported packet execution.
- A64 FMOV/INS assemble A/B/C, FMLA V2.2D,V0.2D,V1.2D (0x4e61cc02),
  FMOV/UMOV return both lanes. Private FPCR/FPSR scope, exact restore with
  ISB, canonicalize each result separately. Actual guest HWCAP FP+ASIMD
  gate before execution; no physical ARM claim.
- Selected machine instruction encodings cross-checked with test-only
  independent assemblers/disassemblers, neither generates packet bytes.
  Six actual SMT obligations prove three exact lane packs, two independent
  canonical outputs, and swap relation; conditional on selected fused ISA
  lane semantics, no full ISA/silicon/typed-vector proof.
- Actual 186 stock VM/x64/A64 producer calls each, 245 decoder byte/extent
  negatives plus link mutations (never executed). Exact machine 141B x64/
  100B A64, exact loaded text pre/post and x64 RX mapping; private ABI
  observers capture both result words and exact restored FP state.
- 201,642 pairs, **each lane** sees all original 197,526 exact scalar FMA
  oracle rows (permutation bijective), plus 4,116 fixed finite/NaN opposite
  lane controls. Actual prior independent Rust/C++ full scalar reference
  replay; exact prior pure rational/FMA proof and 34,781 fused vs separately
  rounded cases retained. Both actual results checked independently.
  Actual 212,970 x64 and 211,554 A64 guest pair/ABI/environment calls
  (425,940 and 423,108 individual output lanes). Original 30s CPU/256MiB
  AS/8MiB stack/16MiB FS/32FD/core0 guest caps observed inside/outside.
  Stock typed f32/f64/vec4f32 rejection unchanged.

Reproduce `python3 -I -B qualify.py --hepta <exact stock> --prior <#1685
actual pure output> --toolcache <original pinned QEMU toolcache>
--z3-package <Z3 4.15.4> --output <fresh external output>`.
Actual qualification report uncompressed 50,740 bytes SHA256
`a7c4f3ad15ed4bc02613f8754bfad62a0661a85c727f6ac41052d0118999877a`.

## Actual feature-matched benchmark

Eleven arms: prior pure scalar twice, exact prior hardware packet twice,
new packed packet, prior exact Rust/C++ scalar scoped/unscoped twice,
actual newly compiled Rust/C++ packed SIMD scoped/unscoped (same six u64
arguments, u64 pair result, compiler C/Rust struct ABI matches selected
x64 calling convention). SIMD reference disassembly independently requires
actual VFMADD packed-double instruction, not a weakened scalar comparison.
Scalar reference libs exact previous immutable benchmark artifacts. All
2,218,062 complete pair results across arms checked, 89,208 additional
preserving-mode pair checks, and independent 12,744 scoped SIMD ABI
mode checks per compiler. Exact sealed input images and packet loaded
pre/post; 8,192 evenly spaced pairs for each all-normal (90,823 population)
and at least one nonnormal (110,819 population) input stratum. Eleven
balanced rotations each, 242 actual timing rows.

Paired process CPU ratio packed HIA / separate HIA packet 0.750 normal
and 0.600 edge (~1.33–1.67x throughput), / pure scalar .0144–.0208
(~48–69x); relative to actual unscoped packed Rust and C++ 1.50–2.00x
slower; scoped packed C++ .9998 and scoped packed Rust 1.0004–1.0008
(~parity, no credible universal advantage). All slower comparisons
including scalar compiler arms retained; scoped scalar requires separate
environment handling per lane, whereas packed scope once. These fixed
input and call-boundary measurements are not universal superiority;
shared virtual-host clock noise visible, CPU/wall retained separately.
Actual benchmark uncompressed 65,790 bytes SHA256
`0622cb9aeeb697f7690cf3a787bb496b5fe510474da19e67515ddba0016374bb`.
