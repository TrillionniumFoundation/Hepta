# Explicit raw binary64→integer/Q32 reverse hardware packets

Additive finite experiment, stock Hepta #1549 exact
`50fa70272c8f5528172b644b21d3d5630890e451` tree
`7525e5bbc2edd81efe5c127950244954aa06df04`. Original pure #1652
`a8b1b033f61a272cf51491cd2fec29ad4de48bb1` and forward hardware #1658
`66e45d2ec6ff58128b95478aedf1a86f8e8beed1` are unchanged.
No ordinary typed FP, verifier/target gate, default, installation, owner or
runtime authority changes. Explicit finite machine packet experiments only.

Six selected unary functions have same bit-input status/value interfaces
as #1652 for u64 unscaled, u64 Q32 and signed i64 Q32. Status u32:
0 OK, 1 NaN incl. signaling, 2 infinity, 3 finite out-of-range; all refusal
values zero. Signed Q32 uses two's complement output bits; exact minimum
allowed. Unsigned negative accepted only where RNE yields zero (including
negative zero, negative exact half and all smaller magnitudes).
The existing signed unscaled API and prior forward conversion are untouched.

- Raw magnitude/sign classify NaN/Inf first, then exact positive exclusive
  range and negative inclusive range or half-to-zero bound. Status does no
  FP operations. Value paths return zero before FP on refusal and on accepted
  unsigned negative zero-rounding; the other valid inputs enter a private
  RNE environment.
- x64: exact scale 2^32 for Q32, CVTSD2SI private RNE; high unsigned input
  adjusted by exact 2^63 subtraction and reinserting bit63, only in the
  admitted high half (all such binary64 inputs are already integral).
  Save/restore exact MXCSR and stack, no x87.
- A64: exact Q32 scale and FCVTNS/FCVTNU round-to-nearest-even; exact
  FPCR/FPSR save/restore with ISB; no physical device execution claim.
- 23 fresh UNSAT queries evaluate the **actual previous canonical HIA
  convert_pair** via the unchanged prior source interpreter and establish
  exact threshold equivalence in every exponent partition, refusal-zero,
  accepted unsigned negative zero, exact unsigned-high-half and signed
  minimum. Previous full 23 proof results are pinned and preserved. The
  hardware value argument is conditional on selected ISA semantics;
  no full ISA/silicon or entire backend proof.
- 1,212 actual stock VM, x64 and A64 guest producer calls each. 1,734
  single-byte/extent independent decoder negatives (not executed), branch
  destinations bound exactly, separate linked-code mutation controls, exact
  pre/post loaded bytes. 126,054 exact prior mathematical/Rust rows × six
  outputs: 786,804 actual x64 and 782,994 A64 guest calls including mode/ABI
  canaries, all passed. Original A64 guest 30s CPU/256MiB AS/8MiB stack/
  16MiB file/32FD/core0 caps verified inside and outside guest. Stock typed
  f32/f64/vector refusals reproduced unchanged.

Reproduce: `python3 -I -B qualify.py --hepta <exact clean stock> --prior
<#1652 actual output> --toolcache <pinned original A64 toolcache>
--z3-package <Z3 4.15.4> --output <fresh external output>`. Regenerate the
original fixture/Rust executable using #1652's published runner. Exact
source, original prior proof, fixture hashes and complete Rust output
are read back. Actual uncompressed qualification report 275,484 bytes,
SHA256 `d65be5db2ed2246082c6456f8b6a5e1c97c1c7ec5b6f7460a80c6d1cf6f3544c`.

## Matched performance (valid and refusal strata separate)

`qualify_benchmark.py` verifies correctly typed one-argument raw input,
u32 status/u64 value references, 4,537,944 correctness calls across six
arms (pure/packet HIA, unscoped Rust/C++, separately scoped Rust/C++),
plus 5,715 actual mode/ABI checks per scoped compiler per operation. Exact
8,192 valid and 8,192 refusal rows per operation, each sampled evenly from
the exact original order; six balanced orders per stratum, 432 measured
rows. Exact tested sealed input images and packet pre/post text checked.
Unscoped comparison under caller RNE only, scoped references preserve
caller MXCSR. The hardware packet itself can avoid FP setup for status
and rejected values; no equivalent claim about compiler optimizations.

Observed paired process CPU ratios, packet/pure approximately 0.071–0.187
(~5.3–14.2x faster), packet/scoped C++ 0.338–0.817 and packet/scoped Rust
0.334–0.900; the packet also has slower cases than unscoped Rust or C++
(e.g. signed Q32 valid value 1.29x Rust and 1.50x C++). All measurements
and negative comparisons retained. Shared virtual host clock noise (some
CPU > wall) is visible; no universal speed or typed/general FP claim.

Actual corrected benchmark report uncompressed 155,853 bytes SHA256
`af79ae0b9384a794f5beb9502ab4638c7322a76f600bf662a5a2d5ef8cea1cbf`.
