# Detached small mixed non-HFA aggregate by-value input and result

Separate explicit finite physical ABI candidate, **not normal HIA language/type/aggregate ABI admission**. Exact stock #1549 `50fa70272c8f5528172b644b21d3d5630890e451` / `7525e5bbc2edd81efe5c127950244954aa06df04`; exact prior #1766 detached unified grammar, original source fixtures and independent exact rational oracle `4b48bd7d8acd0ddcb2e026eb3329d68aec4d61e5` / `bd64486025046f45dd93b4eeec435110437177e1`. Select two unchanged existing source fixtures: `scalar_status_chain` (raw u64 + binary64; result binary32 + explicit status) and `scalar_mixed_width` (raw binary32 + binary64; result binary32 + exact order). All selected transitive raw numeric functions exact original HIA source/Core inverse; no new arithmetic, no reinterpretation of order as status.

Genuinely typed C *single struct-by-value argument*: `struct {uint64_t first; double second;}` or `struct {float first; double second;}`; real result by value `struct {float first; uint64_t second;}`. Size16, alignment8, offsets0/8 checked by static assertions on both targets. The second input is non-HFA on AAPCS64 despite both FP members because the fundamental types differ. First float/second double input padding ignored; output float padding unspecified and likewise ignored. This is not an HFA, vector, pointer-to-struct, ordinary aggregate lowering or arbitrary ABI claim.

## Exact target classification and two raw calls

- **SysV x86-64**: INTEGER/SSE input for u64+double means RDI + XMM0; SSE/SSE input for float+double means XMM0 and XMM1, not the homogeneous packed f32 single-eightbyte. MOVQ/MOVD from exact source SSE register to raw RDI/RSI, zero extending float bits. Original integer argument remains in RDI. Explicit aligned 24-byte frame saves both argument words and independent first-result slot. CALL exact entry0, save first result, reload both inputs, CALL exact entry1. Result SSE/INTEGER class: MOVD first float into XMM0; second status/order stays in RAX. Restore SP, RET.
- **AAPCS64**: both selected input aggregates are non-HFA, direct X0/X1 (including FP members' stored bits), not separate V registers as in HFA. Explicit MOV W0,W0 for float+double ignores high32 padding, other input unchanged. Aligned 48-byte frame preserves FP/LR and both inputs + first-result slot, dual exact BL calls with all input slots restored, return X0 (first float meaningful low32) and X1 (second u64). Restore FP/LR/SP, RET.
- Actual SSE2 / AArch64 guest FP+ASIMD feature checks. Adapter uses only bit transfers and ordinary integer moves; original numeric operations remain exact #1766 kernels. No ambient FP state change or claim compiler-wide ABI.

`abi_packet.hepta` is closed four-profile HIA author, stock checked and actually executed on stock direct x64 and stock VM. All wrapper bytes/words produced by HIA; assembler provides only incbin/symbol/explicit CALL relocation metadata. Independent decoder checks physical class moves, padding clear, both stack slots, exact call order, explicit result mapping and frame restoration. Conditional all-input solver obligation includes arbitrary upper32 padding for mixed float field, correct raw words and returned meaningful bits assuming selected raw callees respect their raw ABI/private caller frame. Not an arbitrary whole-machine verifier.

Independent actual typed C constructs true by-value struct and field-bit comparisons using memcpy; C initializes padding to 0xa5 as a test input but compiler-visible struct padding is not assumed to survive ABI. Independent actual assembly probe expressly sets the physical unused high32 input bits to 0xa5a5a5a5 for the float+double case on both targets, verifying outputs invariant to the padding. Register/SP and nonvolatile canaries (x64 RBX/RBP/R12–R15; A64 X18 finite, X19–X29, LR continuation, D8–D15 low) and observed FP environment MXCSR/x87 or FPCR/FPSR unchanged for every actual call, across eight requested/effective modes and restored afterwards.

Original host+guest caps CPU30s, AS256MiB, stack8MiB, fsize16MiB, nofile32, core0. True x64 physical host and A64 QEMU guest, no physical A64 claim. A64 guest qualification refusal results in static evidence only for later target cases, no retry. Complete raw+adapter actual linked bytes pre/post live mapped RX, all raw call relocation/spans inverse-bound, no RWX/executable stack. Altered nonrelocation byte or either call displacement rejected without execution.

## Actual terminal evidence

- 181 stock direct native HIA and 181 original VM author calls; four conditional decoded padding/route/stack UNSAT, 16 packet decode mutations and seven invalid selectors refused.
- Two exact mixed source fixtures ×192 independent exact oracle rows per target. **622 real typed struct input+result C calls and 272 independent ABI probe calls each target**, total **1,788 aggregate calls /3,576 returned fields**; 136 explicit poisoned padding probe calls per target. All PASS, no A64 refusal/retry.
- 4 linked images, 92 raw function spans, 212 raw call relocations and 8 dual adapter call relocations exact; 12 changed linked-image refusals; full live text, original caps and actual state. Five stock ordinary FP type refusals preserved.
- Terminal actual report raw SHA256 `ebca3a9dd72e209410a9b3e3e75b680ab7c96a306dcdaa6dbb7201cd3a78f4b7` compact `actual/PUBLIC_REPORT.json.gz`.

Reproduce in fresh private output with exact original stock + #1766 files, eight pinned kernel modules, pinned solver and original verified A64 toolcache:

```sh
PYTHONDONTWRITEBYTECODE=1 python -B qualify.py --hepta /path/to/stock --unified /path/to/1766 --kernel-map /path/to/kernel-map.json --toolcache /path/to/official-toolcache --z3-package /path/to/z3-4.15.4 --output /fresh/private/output
```

No ordinary grammar/VM/checker/backend/default, production registry, owner/install or service changes. General arbitrary aggregate/stack/variadic/by-memory ABI and full native/selfhost/physical qualification remain separate.
