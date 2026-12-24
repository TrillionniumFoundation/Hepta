# Detached homogeneous two-field floating aggregate result physical ABI

Separate finite candidate, **not ordinary HIA aggregate/typed language/default admission**; distinct from previous fixed-width vector return (#1787), mixed scalar (#1795) and non-HFA aggregate return (#1797). Exact stock #1549 `50fa70272c8f5528172b644b21d3d5630890e451` / `7525e5bbc2edd81efe5c127950244954aa06df04`; exact #1766 unified detached source grammar/oracle `4b48bd7d8acd0ddcb2e026eb3329d68aec4d61e5` / `bd64486025046f45dd93b4eeec435110437177e1`. The two selected **existing exact** #1766 fixtures are `f32_fma_vs_explicit_separate` and `f64_fma_vs_explicit_separate`: three scalar FP parameters and two FP members equal the explicit separate multiply/add result and true fused result. Raw entry0 and entry1 are separately selected exact original HIA closure with inverse source/Core checks. Actual C struct layout verified: homogeneous float pair sizeof8 alignment4; homogeneous double pair sizeof16 alignment8. These are real structs, not vector types or arbitrary packed memory objects.

## Separate physical classifications

- **SysV x86-64**: scalar FP inputs XMM0..2 into raw GPR RDI/RSI/RDX using MOVD (exact zero-extended FP32) or MOVQ (FP64), align a 40-byte frame with separate inputs and first-result slot; exact raw CALL entry0, save result, restore all args, exact CALL entry1. Two float members occupy one SSE eightbyte: extract low32 of first word, shift second low32 up32, OR, MOVQ packed low64 to XMM0. Two double members occupy two SSE eightbytes, independently bit-move first result to low64 XMM0 and second to low64 XMM1. Restore SP and RET. The double struct is *not* the one-XMM vector ABI from #1787.
- **AAPCS64**: FP inputs S/D0..2 to W/X0..2, explicit aligned 48-byte frame preserving FP/LR, separate original args and first-result slot; BL entry0, save first result, reload args, BL entry1. Both result members use distinct HFA registers S0/S1 or D0/D1 (**V0 and V1**), not the vector packing into V0, nor non-HFA X0/X1 from #1797. Restore FP/LR/SP and RET.
- All moves are bit transfers; actual observed x64 SSE2 and A64 guest FP/ASIMD required. Arithmetic and original noncontraction semantics come from selected exact HIA kernels, not the adapter. The separate/FMA results intentionally differ on original exact witnesses. No claim general HFA shape, register allocation, by-memory/sret, arbitrary language types or optimized global SIMD computation.

Deterministic HIA packet author `abi_packet.hepta` emits the four exact machine wrapper profiles. All bytes/words produced by actual stock HIA native x64 and VM; packaging assembler provides only incbin/symbol metadata and standard exact call relocations. Independent closed decoder checks width, source register/argument order, private stack slots, both exact call positions, final result layout, stack and return. Conditional all-input Z3 lane routing proof abstracts exact raw integer ABI calls and their preserved caller frame, not arbitrary callees or machine noninterference.

## Independent actual observation

Typed C calls genuinely return a homogeneous C struct by value from physical ABI. Both actual fields bit-copied and independently compared to exact rational reference. Separate assembly probes directly load scalar input registers and observe exact physical result register patterns, check nonvolatile and stack alignment/balance (x64 RBX/RBP/R12–R15; A64 X18 finite observation, X19–X29, LR continuation, D8–D15 low). MXCSR/x87 or FPCR/FPSR actual state unchanged in eight requested/effective modes. Exact original object and all relative call relocation/span inverses, complete live mapped RX pre/post, no RWX/executable stack. Nonrelocation mutation and each relative call mutation refused without execution.

Original unchanged host and guest resource caps CPU30s, AS256MiB, stack8MiB, fsize16MiB, nofile32, core0. x64 native and actual AArch64 QEMU guest only; any A64 qualification refusal leaves static evidence distinct and prohibits further guest retries. No ordinary source grammar, checker, backend/default, owner, service, installed route or production authority change.

### Actual terminal receipt

- 238 actual stock direct HIA packet author and 238 stock VM calls, four conditional decoded HFA return route/stack UNSAT, 16 packet mutations refused plus seven invalid profile controls.
- Two exact original arithmetic fixtures ×193 reference rows per target. 624 typed C struct-return calls +272 independent register probes per target, **1,792 HFA physical calls /3,584 returned fields** total, all exact. A64 actual PASS with no refusal/retry.
- 4 actual linked images, 78 raw function spans, 186 raw call relocations, 8 adapter exact CALL relocations, 12 changed linked-image refusals; full live text and actual original FP-state/nonvolatile/caps. Five ordinary stock FP type refusals unchanged.
- Original exact noncontraction witnesses again retained: f32 input bits (1065353217,1065353214,3212836864) => separate0, fused2826960896; f64 (4607182418800017409,4607182418800017406,13830554455654793216) => separate0, fused13362180094408261632. Actual fields checked in both target routes.
- Genuine terminal raw report SHA256 `f38da07136c5419d81e7f8293226db2c6d94d95a8acb2c302eeecf70dd6d13f5` retained compactly `actual/PUBLIC_REPORT.json.gz`.

Reproduce in a fresh output path using exact stock source, exact #1766 grammar/oracle, same eight pinned original module sources, pinned solver and original verified Debian cross toolcache:

```sh
PYTHONDONTWRITEBYTECODE=1 python -B qualify.py --hepta /path/to/stock --unified /path/to/1766 --kernel-map /path/to/kernel-map.json --toolcache /path/to/official-toolcache --z3-package /path/to/z3-4.15.4 --output /fresh/private/output
```

This finite homogeneous two-member result route does not remove any ordinary language, selfhost, general ABI or physical platform blocker.
