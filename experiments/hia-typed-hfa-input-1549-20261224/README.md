# Detached physical homogeneous two-member aggregate by-value input and result

Finite separate candidate, **not ordinary HIA typed struct/vector ABI admission**. Reuses the exact prior #1787 selected numerical pair sources, raw HIA kernels and independent rational oracle from #1766 `4b48bd7d8acd0ddcb2e026eb3329d68aec4d61e5` / `bd64486025046f45dd93b4eeec435110437177e1`, unchanged exact original stock #1549 `50fa70272c8f5528172b644b21d3d5630890e451` / `7525e5bbc2edd81efe5c127950244954aa06df04`. All raw transitive numeric closure modules are exact pinned original source and Core. The twelve operation/width pair cases (add/sub/mul/div/sqrt/FMA, FP32/FP64) have the **same computational source projection** as #1787; this independent experiment replaces only the previously tested explicit vector physical boundary with real homogeneous two-field struct arguments and returns. Contrast also #1800 HFA return only (three scalar inputs and a separate two-result graph).

Actual C prototypes use `struct {float a,b;}` or `struct {double a,b;}` by value, for one, two, or three arguments and one same-type struct return. Natural size/alignment/offset checked by static assertions: float8/4, double16/8, second field at4 or8. These are not compiler-vector types. Raw input carrier for pair FP32 is one packed u64 per struct and result one packed u64; FP64 is two raw u64 per struct and two independent raw result exports.

## Distinct actual target ABI

- **SysV x86-64**: float struct occupies one SSE eightbyte in each XMM0..2, physical low64 same layout as vector8 but type distinct. MOVQ maps each packed argument to raw RDI/RSI/RDX; one CALL entry0 and MOVQ packed result to XMM0. Double struct occupies two SSE eightbytes **in separate FP registers**, XMM0/1, XMM2/3, XMM4/5 for arity3, unlike one XMM128 per prior vector16 argument. MOVQ each low64 independently to raw RDI,RSI,RDX,RCX,R8,R9. Explicit aligned 56-byte frame saves selected inputs and first result; CALL entry0, save first result, restore all inputs, CALL entry1; independently return low64 XMM0 and XMM1 instead of one packed128 vector result. Restore stack.
- **AAPCS64**: both homogeneous aggregate widths use **two distinct FP member registers per argument**, S0/S1, S2/S3, S4/S5 or D0..5, not the previous one V-register vector argument. FP32 moves individual S bits to W-registers (zero extension) and explicit shift/OR packs raw u64 in X0..2. One exact BL entry0, return low/high32 of raw packed result in S0/S1 (FMOV, LSR, FMOV). FP64 moves D0..5 directly into X0..5, saves inputs and first result to explicitly aligned 80-byte private frame, exact two BL calls with all input words reloaded, independently transfers first and second result to D0/D1. Restore FP/LR/SP. Caller-saved vector registers only.
- Actual SSE2 feature on x64 and actual FP/ASIMD guest. Adapter performs bit moves/integer packing only; no FP arithmetic or ambient rounding changes. Raw numerical operation semantics maintain prior RNE, canonical NaN, signed zeros and explicit true FMA. No claim native simultaneous vector arithmetic, arbitrary HFA layout/arity, by-memory aggregates, sret/variadic, or general ABI register allocation.

`abi_packet.hepta` is a closed twelve-profile HIA emitter (two targets, two widths, arity1/2/3), verified and executed by unchanged stock direct x64 and VM. Actual target bytes/words come from that HIA producer; packaging assembly provides only incbin and exact relative call/BL relocation metadata. Independent field decoder and conditional all-input symbolic bit-route/stack proof check physical bank layout, FP member packing, all raw call arguments, exact two-call order where applicable and result fields. The selected raw callee ABI and preserved caller frame are explicit proof assumptions, not arbitrary-program safety.

## Independent actual checks

Typed C aggregate-by-value calls construct/recover field bits with memcpy and compare against independent rational oracle. Separate actual register probes supply every physical member pattern explicitly, preserve and verify nonvolatile, stack alignment/balance (x64 RBX/RBP/R12–R15; A64 X18 finite, X19–X29, continuation LR, D8–D15 low). Actual MXCSR/x87 status/control or FPCR/FPSR unchanged across eight requested and measured effective environment modes. Complete linked raw+adapter RX bytes and every relative call target inverse-bound to original stock-generated objects, live bytes pre/post, no RWX segment/executable stack. Every call displacement receives independent mutation refusal control; all altered images refused without execution.

Original host/guest caps CPU30s, AS256MiB, stack8MiB, fsize16MiB, nofile32, core0. x64 native, A64 QEMU guest only. Any A64 qualification refusal prohibits later guest launches, retaining separate static evidence. No ordinary grammar/type checker/VM/backends/default/owner/install/service changes.

### Actual terminal receipt

- 560 actual HIA stock direct native x64 producer calls and 560 stock VM calls; 12 conditional decoder HFA input/result route+stack UNSAT, 42 malformed packet decode controls plus seven invalid profile selectors.
- Twelve exact existing pair operation/width cases ×512 independent edge/random pair rows on each target. **7,740 typed C by-value aggregate calls +1,824 independent member-register probes per target**, **19,128 aggregate calls /38,256 returned fields** total. All target calls PASS, no A64 guest refusal/retry.
- 24 linked exact images, 258 original raw function span binds, 564 raw call relocations, 36 exact adapter call relocations; 60 changed linked image refusals without execution. Complete loaded raw+adapter text pre/post, actual eight effective FP modes, feature, cap and register canaries. Five ordinary stock FP type refusals `E_HIA_TYPE` unchanged.
- Actual raw terminal report SHA256 `0c56732f959a81aa4b1b94281334b06c3bbee5707cf5d898685dc22e6e61c62e` compact `actual/PUBLIC_REPORT.json.gz`.

Reproduce with exact original clean stock source, exact #1766 grammar/oracle, eight exact original kernel source paths, prior pinned solver and verified official A64 cross-toolcache:

```sh
PYTHONDONTWRITEBYTECODE=1 python -B qualify.py --hepta /path/to/stock --unified /path/to/1766 --kernel-map /path/to/kernel-map.json --toolcache /path/to/official-toolcache --z3-package /path/to/z3-4.15.4 --output /fresh/private/output
```

Evidence closes only this selected detached two-member aggregate physical input/return boundary, not ordinary language or general ABI, complete selfhost, actual physical A64/mobile, or production.
