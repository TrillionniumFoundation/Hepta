# Bounded mixed numerical five-register tuple packet

Stock Hepta #1549 exact
`50fa70272c8f5528172b644b21d3d5630890e451` tree
`7525e5bbc2edd81efe5c127950244954aa06df04`. Additive explicit finite
diagnostic, not ordinary HIA multi-register ABI, typed f64, default,
installed service or owner authority. Existing individual scalar APIs remain
unchanged. No owner/external pointer, no runtime service invocation.

## Exact defined operations and output

Four raw u64 inputs: integer `a`, signed Q32 integer bits `b`, binary64
bits `c,d`. Five full raw results, not a checksum-only interface:

1. `u64_to_binary64_bits(a)`
2. `i64_q32_to_binary64_bits(b)`
3. `binary64_rne_u64_value(c)`
4. `binary64_rne_i64_q32_bits(d)`
5. `status_u64(c) | status_i64_q32(d)<<2 | classify(c)<<4 | partial_order(c,d)<<7`

Status 0 OK/1 NaN/2 infinity/3 finite range; refusal values zero,
negative unsigned half-to-zero retained, signed minimum retained.
Class zero/subnormal/normal/infinity/NaN = 0..4, order less/equal/greater/
unordered = 0..3, all NaN unordered and signed zeros equal. 5 new SMT
UNSAT obligations establish lossless packed fields and nine-bit extent.

The private tuple returns RAX/RDX/RCX/R8/R9 on x64 and X0..X4 on A64,
captured immediately by independent test-only ABI observers; it is not
exported as an ordinary HIA program ABI. Standard scalar status/value
exports are unchanged.

## Exact composition

Prior individually qualified immutable packet experiments #1658 forward
`66e45d2ec6ff58128b95478aedf1a86f8e8beed1`, #1664 reverse
`6f4447b997216855929a8cbfe35ee8a0f8415a71`, #1669 class/order
`b9b944964498f6a379d8e088f55703b0c56e12ff`. Exact prior archive object
text and entire source plan bytes verified, eight selected bodies copied
with only the exact old private environment prologue/epilogue removed;
all old reverse range/status branches and label edges retained.
In particular, rejected reverse values return before FP arithmetic and
unsigned negative half-to-zero returns zero; status/class need no FP.
Internal branch displacements re-resolved only from original labels, outer
eight direct local CALL/BL targets independently decoded and bound. All
inner code is closed and exact; no external call or memory pointer.

One outer private RNE mask environment (x64 complete MXCSR; A64 complete
FPCR/FPSR) for forwards, valid reverse values and partial order. Sticky
FP flags may accrue inside the closed private scope; none of the selected
result expressions read these sticky flags, comparison sets condition flags
itself, and all original FP state is restored. Integer flags/NZCV are caller
clobbered. Private x64 104-byte stack frame (plus local call return slot)
and A64 112-byte frame including saved LR, with independent SP/nonvolatile
register and FP state observers. No general ISA/silicon proof; exact
composition is conditional on previously qualified selected operation
semantics and masked private FP environment. No public ABI gate widened.

Actual stock VM, x64 native and A64 guest producer calls 1,196 each; exact
974-byte x64 and 808-byte A64 packet, 1,786 independent decoder byte/extent
mutations refused (never executed) and mutated linked image refusal.
136,453 tuples include all 126,054 original conversion rows by exact
permuted input custody, plus 10,399 original order edge/unordered pairs
with independent mathematical reverse oracle. Exact prior forward/reverse
Rust trace replay; actual independent Rust class/order checks 272,906.
Every tuple's five words independently compared, actual 145,709 x64 and
144,552 A64 guest tuple/ABI/environment calls including canaries, original
A64 caps (CPU30/AS256MiB/stack8MiB/FS16MiB/FD32/core0) verified inside and
outside. No physical A64 execution. Ordinary typed FP refusal controls
unchanged.

Reproduce `python3 -I -B qualify.py --hepta <exact stock> --prior
<#1652 actual output> --order-prior <#1669 expanded actual output>
--toolcache <original pinned A64 toolcache> --z3-package <Z3 4.15.4>
--output <fresh external output>`. Actual report 256,897 bytes
SHA256 `62d5c91f19a680b3ddf9c035c92e593a6474eba39f9944863059db628eab3908`.

## Actual matched seven-arm benchmark

Batch vs exact eight individual hardware packet calls, pure HIA, same
previous scoped/unscoped Rust and C++ libraries (actual immutable
benchmark images pinned), same complete five-word result. 955,171 actual
all-arm complete tuples, 52,065 extra scoped alternate mode tuples,
same 8,192 sampled input tuples per arm for both reverse-valid (population
35,381) and any-refusal (101,072) strata. Seven balanced rotations each,
98 measured rows. Exact sealed input images and packet loaded text
pre/post. Unscoped compiler references run under caller RNE only;
scoped references save/restore per operation. All arms check five words,
timed checksums only after correctness passes. CPU/wall measured separately,
shared virtual-host timing noise retained.

Observed paired batch / separate packet CPU ratio 0.503 valid (about
1.99x throughput) and 0.792 refusal (about 1.26x throughput). Batch/pure
0.076–0.088; batch/unscoped Rust 0.599–0.808 and C++ 0.667–0.699;
batch/scoped Rust 0.307–0.334 and C++ 0.265–0.333. No slower batch
median in these finite arms, but **no universal performance claim**:
the earlier individual packet unfavorable compiler comparisons remain
immutable in the parent experiments, and these are explicitly fixed
inputs and operation composition with different callable boundaries.
Report 27,596 bytes SHA256
`a35c24ab0590321167c275a2b371a053983ce563e7110bd7d9176f3b1a2a7a32`.
