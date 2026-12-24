# Detached HIA mixed scalar physical ABI signature adapters

Finite separate candidate, **not ordinary HIA typed ABI/admission or aggregate ABI**. Exact unchanged stock Hepta #1549 `50fa70272c8f5528172b644b21d3d5630890e451` tree `7525e5bbc2edd81efe5c127950244954aa06df04`; exact unified detached numeric grammar and original independent reference #1766 `4b48bd7d8acd0ddcb2e026eb3329d68aec4d61e5` tree `bd64486025046f45dd93b4eeec435110437177e1`. Prior scalar (#1779) and fixed-pair (#1787) physical ABI paths remain unchanged. No ordinary parser/VM/types/schema/backend/default/owner/service/install changes.

## Explicit signature and raw ABI routes

Nine explicitly selected physical scalar signatures with exactly three parameters and a single scalar result. Six permutations of (float, double, uint64_t) and three signed/unsigned two-GPR cases: (uint64_t,float,int64_t), (double,int64_t,uint64_t), (int64_t,uint64_t,float). Explicit result carrier: float, double, or uint64_t status (not a C bool/enumeration or an aggregate). The exact #1766 detached source fixture for each selects real prior numeric HIA functions for exact widening, direct signed or unsigned integer RNE conversion, true fused multiply-add preserving source operand order, narrow RNE or explicit signed conversion status. Each raw entry uses three input words in original parameter order and one output word. The original exact inverse source and canonical kernel closure proof is retained. Signed C integer slots are bit-preserved into the corresponding logical signed raw carrier; no implicit casts/contraction or result status discarded.

- **SysV x86-64**: independently count typed FP slots XMM0.. and GP slots RDI/RSI/RDX; MOVD (zero extend exact f32 bits) or MOVQ (f64 bits), or an integer MOV to disjoint caller-saved temporaries R10/R11/RAX in *source parameter order*. Only then move all temporaries to raw RDI/RSI/RDX, avoiding overlap and preserving incoming integer slots during FP extraction. Aligned 8-byte nested-call frame, one exact CALL to raw entry0, restore SP, MOVD/Q into XMM0 if FP scalar result or leave raw integer in RAX for explicit GPR status.
- **AAPCS64**: independently count S/D0.. and X0.. scalar argument banks. FMOV W/X temporary from S/D for FP32/FP64 or MOV GPR for integer, preserving source-order bits in disjoint caller-saved X9/X10/X11 before copying to raw X0/X1/X2. Save FP/LR in aligned 16-byte frame, exact BL to entry0, typed result FMOV S/D0 or leave explicit GPR status in X0, restore FP/LR and return. No FP environment writes or arithmetic in adapter itself. Actual feature gate SSE2 x64 or FP/ASIMD AArch64 guest.

The deterministic HIA author `abi_packet.hepta` exposes 18 closed target/signature profiles and one required reserved-zero selector. Exact stock direct native x64 and stock VM run each packet byte/word and length. Packaging assembly only provides incbin/symbol metadata and exact CALL relocation; not wrapper machine bytes. Independent closed decoder checks source/target register fields, width, counters, disjoint staging transfers, stack and one call, exact scalar return carrier. The conditional symbolic routing/stack obligation checks arbitrary actual typed input bits against corresponding exact raw call arguments and results; assumes selected raw kernel adheres to raw ABI and is not an arbitrary-machine proof.

## Independent actual observations

Real typed C prototypes use float/double/uint64_t/int64_t as selected. Input bits bit-copy with memcpy; actual typed register call and typed result compare independent exact rational oracle, not a raw uint64_t function-pointer alias. Separate register conformance probes explicitly load physical banks following independent FP/GPR counters, set actual nonvolatile canaries, verify complete result, stack balance/alignment, x64 RBX/RBP/R12–R15 or A64 X18 (finite observed), X19–X29, LR continuation and low D8–D15. Actual FP environment MXCSR/x87 or FPCR/FPSR remains unchanged across eight requested and actual-effective observed modes, restored afterwards.

Exact original linked object spans and all relative call relocations inverse-checked at both targets, complete actual mapped RX raw+adapter text compared pre/post, no RWX memory segment/executable stack. Mutated linked image controls refused without execution. Actual x64 and AArch64 QEMU guest under original host+guest CPU30s, AS256MiB, stack8MiB, fsize16MiB, nofile32, core0; no physical A64 target.

The first actual emitter completed all18 profiles and the first x64 case (311 typed C and 136 probe calls), but its independent Python report driver shadowed a loop variable before constructing the next target's observer. The source packet/ABI/proof gates remained unchanged; fixed only that harness variable and metadata labels, replayed from a fresh output directory. No earlier partial run counted in terminal results.

### Terminal actual result

- 533 actual stock direct machine-code HIA packet producer calls and 533 original VM calls; 18 closed conditional bank-route/stack UNSAT, 54 malformed packet decode controls, seven invalid signature/target/reserved selector controls.
- Nine exact mixed typed signatures ×192 deterministic edge/random reference rows each target. 2,799 real typed C calls and 1,224 independent typed-register ABI probe calls **per target**, total **8,046** across native x64 and capped AArch64 guest. The explicit status cases include actual independently expected status0 success,1 NaN,2 infinity,3 range and each actual result was checked.
- 18 linked typed images, 388 exact raw function spans, 852 raw call relocations, 18 exact adapter call relocations, 36 changed-image refusals, complete loaded mapped bytes and nonvolatile/stack/FP-state preservation. Five unchanged original FP type refusals `E_HIA_TYPE`.
- Actual terminal uncompressed report SHA256 `9e35ca7e5b5cf60fe28d754f8b18a7a16039f2f3909d7b8f2f3786e59988f2f2`, retained compactly as `actual/PUBLIC_REPORT.json.gz`.

Reproduce with exact stock source, exact #1766 grammar/oracle, private paths to the eight verified original kernel modules, pinned Z3 and original official Debian A64 toolcache, in a fresh output path:

```sh
PYTHONDONTWRITEBYTECODE=1 python -B qualify.py --hepta /path/to/stock --unified /path/to/1766 --kernel-map /path/to/kernel-map.json --toolcache /path/to/official-toolcache --z3-package /path/to/z3-4.15.4 --output /fresh/private/output
```

This closes only the finite selected physical mixed scalar FP/GPR argument and scalar result adapter route. General arbitrary/stack/variadic/aggregate ABI, ordinary HIA typed language/default integration, physical A64/full cross-platform, full machine refinement and production qualification remain separate.
