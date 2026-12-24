# Explicit selected raw binary64 fused hardware packet

Additive experiment on pure FMA #1685
`46c60c95702f0605181da25d89a682e0da592b7c`; exact unchanged
stock #1549 `50fa70272c8f5528172b644b21d3d5630890e451`, tree
`7525e5bbc2edd81efe5c127950244954aa06df04`.
Raw u64 triple and raw u64 result. Exactly one fused a*b+c FP arithmetic
instruction, not separately rounded MUL/ADD. Canonical positive quiet NaN
policy, signed zero, finite overflow and subnormal semantics match pure
#1685. No typed/default/ordinary feature profile, owner, installation or
production route changes. The previous pure fallback remains untouched.

x64 explicit **FMA3 AVX** candidate: VFMADD213SD XMM0,XMM1,XMM2 encoded as
C4 E2 F1 A9 C2, with exact CPUID.FMA/XSAVE/OSXSAVE/AVX and XCR0 XMM/YMM
state gate before executing any packet. Actual CPUID leaf1 ECX 0xfffa3203,
XCR0 0xe7. Six actual negative feature-mask controls refuse missing feature
or missing OS state; unsupported hardware packet not executed. VZEROUPPER
changes only caller-clobbered upper YMM state (SysV Linux selected ABI).
Private RNE/masked exceptions/no FTZ/DAZ, exact MXCSR restore and stack.
A64 FMADD D0,D0,D1,D2 word 0x1f410800, actual guest HWCAP FP bit checked
before packet execution (0xeffffffb); private zero FPCR/ISB, exact
FPCR/FPSR restore. No physical ARM claim. Both packets canonicalize
only NaN output. Selected instruction encodings independently checked
with test-only x64 and A64 assembler/disassembler; neither emits packet
machine bytes, which are from actual ordinary integer HIA source.

Two actual UNSAT obligations: shifted raw-magnitude NaN canonicalization
equivalence on all result bitpatterns, and independent IEEE FPA constant
fused result from prior differing fused-vs-separate example. Prior pure FMA
24 source-block/dyadic proof obligations and independently exact rational
corpus remain the mathematical basis. Conditional selected ISA feature
semantics, no universal ISA/silicon or whole backend proof.

129 actual stock VM/x64/A64 producer calls each, 167 exact one-byte/
extent decoder negatives, independently bound linked bytes, exact
loaded text and RX mappings. All 197,526 exact earlier independent
dyadic FMA/Rust/C++ rows replayed; actual x64 208,790 and A64 guest
207,382 calls including mode/ABI and complete FP environment checks.
Original A64 guest 30s CPU/256MiB AS/8MiB stack/16MiB FS/32FD/core0 caps
inside/outside. Original typed f32/f64/vector refusal controls unchanged.
Actual uncompressed report 38,617 bytes SHA256
`f07e765cf0094ea986e5f82bb762d7eb22ec22c76578671419bcc228c5f6b583`.

Reproduce `python3 -I -B qualify.py --hepta <exact stock> --prior
<#1685 actual pure output> --toolcache <original pinned ARM64 toolcache>
--z3-package <Z3 4.15.4> --output <fresh external output>`.

## Actual matched true FMA performance

Same raw triple/result, pure HIA, HIA hardware packet, Rust/C++ actual
compiler-generated hardware FMA comparators selected with explicit AVX/FMA
target feature options after actual host capability check, plus separately
scoped versions saving/restoring original FP state. Actual disassembly
requires VFMADD instruction in each comparator; no intentionally inferior
separately rounded arithmetic as reference. All 197,526 rows × six arms
(1,185,156 correctness calls), 12,672 alternate mode/ABI checks per scoped
reference; 8,192 evenly spaced rows each normal input stratum (population
131,476) and at least one nonnormal input (66,050); six balanced rotations,
72 measured samples. Exact sealed input images and packet loaded bytes
pre/post. CPU/wall retained independently; shared virtual host noise,
some CPU vs wall divergence.

Observed paired CPU packet/pure .0274 normal and .0622 nonnormal
(~36.5x and 16.1x faster); packet/unscoped Rust 3.65–6.25x slower,
C++ 4.27–4.69x slower. Scoped C++ packet .640–.839, scoped Rust .924
nonnormal and 1.074 normal (slower normal case retained). These finite
measurements explicitly do not establish universal superior performance.
Actual benchmark uncompressed 22,761 bytes SHA256
`e3581c4099202b5805228a61c6ae65fc7882af5b1ec9ea88eb80d2137911c5a8`.
