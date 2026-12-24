# Detached physical ABI: small two-field FP/status and integer status/value aggregates

Finite distinct candidate, **not ordinary HIA language/type/aggregate ABI admission**. Exact stock source #1549 `50fa70272c8f5528172b644b21d3d5630890e451` / `7525e5bbc2edd81efe5c127950244954aa06df04`; exact unchanged unified detached numeric grammar, original source fixtures and rational oracle #1766 `4b48bd7d8acd0ddcb2e026eb3329d68aec4d61e5` / `bd64486025046f45dd93b4eeec435110437177e1`, eight exact original raw kernel module pins and source/Core inverse witnesses. Prior detached scalar, pair and mixed scalar ABI candidates #1779/#1787/#1795 remain separate and unchanged.

Only six preexisting exact #1766 fixtures selected: `scalar_status_chain`, `q32_status_chain`, `f32_u64_roundtrip`, `f64_i64_roundtrip`, `f32_iq32_roundtrip`, `f64_uq32_roundtrip`. One or two typed scalar arguments, two semantic return fields. The real C result struct is exactly 16 bytes, alignment8, offsets0 and8, verified by static assertions. First fields are float, double, or uint64 status; second fields are uint64 status or signed/unsigned 64-bit integer/Q32 value bits. Q32 scale is semantic, not a new physical C type. Padding bits (float first field) are unspecified and not compared. This does not claim any other aggregate layouts, HFA, packed structs, by-memory/hidden sret, variadic, arbitrary register spilling, or general compiler ABI.

## Exact contrasting physical ABI routes

- **SysV x86-64**: independent incoming FP/GPR counters; direct MOVD/Q or integer MOV through disjoint caller-saved temporaries R10/R11 to raw RDI/RSI. Explicit aligned 24-byte frame saves all inputs and separately first result; CALL exact raw `entry0`, save RAX, restore all inputs, CALL exact raw `entry1`. For FP+status the first eightbyte SSE class returns float/double in XMM0 (MOVD/Q); second INTEGER class returns status in RAX. For integer status/value both eightbytes are INTEGER class, hence RAX first and RDX second. Restore frame, RET.
- **AAPCS64**: independent incoming FP S/D and GPR counters; FMOV/MOV into disjoint temporary X9/X10 then raw X0/X1. Explicit aligned 48-byte frame saves FP/LR, selected raw inputs and independent first-result slot. BL `entry0`, save, restore all input words, BL `entry1`, return first field in X0 and second in X1: all selected aggregates are **non-HFA**, even FP+integer status. The first float field uses low32 bits of X0 with padding ignored. Restore FP/LR/SP and return.
- Actual feature check x64 SSE2 / A64 guest FP+ASIMD. Physical bit transfers have no FP arithmetic or FP state mutation. Semantic conversion/status/RNE/NaN policy belongs to the exact original numeric kernels. The unified raw implementation may recompute original graph independently for both outputs; no claim of optimization or SIMD execution.
- Stock HIA author `abi_packet.hepta` is a deterministic, closed two-target × six-signature producer. Every machine byte/word obtained from actual HIA direct native and stock VM; assembly packages only incbin, exact relocation and symbol metadata. Independent field decoder checks exact banks, stack slots, save/reload ordering, both exact call offsets and result mapping; conditional all-input Z3 proof models prior raw callee ABI as contract, not general arbitrary-program ABI or callee memory noninterference.

## Actual typed C and independent ABI conformance

Real C prototypes return the explicit struct by value; typed fields compared separately against exact independent rational oracle. Additional independent assembly conformance probes directly use physical input/result banks, check both actual outputs, nonvolatile GPR/SP and A64 FP/LR/low D8–D15 canaries. Actual MXCSR/x87 status/control, A64 FPCR/FPSR preserved through eight requested and effective observed modes. Independent exact ELF reloc/span inverse binding, full live RX text pre/post, no RWX or executable stack. Three linked mutation controls per target (nonrelocation byte, each CALL) refuse without execution.

Original host+guest CPU30s, AS256MiB, stack8MiB, fsize16MiB, nofile32, core0 retained. Actual x64 native and AArch64 QEMU guest only; any A64 guest qualification refusal leaves static evidence separate, no repeated guest start. No ordinary grammar, type verifier, VM, schema, backend/default, owner, service or installation changes.

### Actual terminal observation

- 467 stock direct native HIA packet producer calls and 467 stock VM calls; 12 decoded conditional aggregate result route/stack UNSAT, 48 changed-packet decode refusals and seven invalid profile selectors.
- Six exact original #1766 fixtures ×192 independent oracle rows per target. **1,866 actual typed C by-value aggregate calls and 816 independent physical-register probes per target**, total **5,364 aggregate calls / 10,728 result fields**, all checked. No A64 resource refusal/retry.
- 12 actual linked images, 174 exact raw function spans, 360 raw call relocations, 24 adapter relocations to the two raw entries; 36 changed linked image refusals without execution. Complete live text pre/post, feature/cap/mode/ABI receipts. Five unchanged ordinary HIA FP type refusals `E_HIA_TYPE`.
- Terminal actual raw report SHA256 `f2e37e8a8c2391a86b42c369a283e42eddbae9f1a8bf4141e3c39d182eef5d9b`, compact `actual/PUBLIC_REPORT.json.gz`.

Reproduce in a fresh isolated output with exact clean stock checkout, exact #1766 files and the eight exact original raw source modules, pinned solver and original official A64 toolcache:

```sh
PYTHONDONTWRITEBYTECODE=1 python -B qualify.py --hepta /path/to/stock --unified /path/to/1766 --kernel-map /path/to/kernel-map.json --toolcache /path/to/official-toolcache --z3-package /path/to/z3-4.15.4 --output /fresh/private/output
```

This evidence closes the selected physical small aggregate result boundary only; no ordinary source ABI, full selfhost, general aggregate/FP semantics or physical AArch64 device claim.
