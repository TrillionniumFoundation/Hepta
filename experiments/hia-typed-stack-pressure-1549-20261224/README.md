# Detached exact physical register exhaustion / incoming stack argument carrier

Finite separate candidate, **not ordinary HIA widened argument budget or arbitrary stack ABI**. Exact unchanged stock #1549 `50fa70272c8f5528172b644b21d3d5630890e451` / `7525e5bbc2edd81efe5c127950244954aa06df04`, exact detached grammar #1766 `4b48bd7d8acd0ddcb2e026eb3329d68aec4d61e5` / `bd64486025046f45dd93b4eeec435110437177e1`, exact earlier #1779 scalar FMA raw source/projection and #1795 mixed_0 raw source/projection. Terminal prior report hashes independently pinned and actual raw lowering metadata equals the previous complete projection, preserving all original kernel inverse source and Core identities.

Three separately explicit **physical pressure carrier** signatures only; all retain exactly three *logical semantic* scalar operands in the original HIA source. Other physical parameters are expressly ignored pressure lanes, not undisclosed semantic parameters or ordinary HIA expanded signatures.

| Physical typed prototype | Selected semantic arguments (zero-based physical index) | SysV entry stack spill | AAPCS64 entry stack spill | Result |
|---|---|---|---|---|
| nine float | 0,7,8 -> exact f32 FMA | ninth float at RSP+8 low32 | ninth float at SP+0 low32 | float |
| nine double | 0,7,8 -> exact f64 FMA | ninth double at RSP+8 | ninth double at SP+0 | double |
| nine uint64_t then float,double | 9,10,8 -> exact mixed_0 FMA/narrow | ninth integer at RSP+24 | ninth integer at SP+0 | float |

The original unified detached grammar **still refuses** expanded ninth/eleventh logical parameter signatures with exact `raw_parameter_budget` in all three actual tested cases. No ordinary checker/default/schema or raw compiler argument budget relaxation, no generic arbitrary stack reads, no variadic/hidden-sret/by-memory or unknown aggregate ABI.

## Explicit target packet map

SysV x64 all FP fixtures fill XMM0..7; the ninth physical FP parameter arrives in caller's stack slot beyond the pushed return PC. Move selected XMM0/XMM7 to exact raw RDI/RSI (MOVD zero ext for float or MOVQ for double), then read selected entry stack slot into RDX/EDX **before** aligning the raw nested call. Mixed fixture fills 6 integer argument registers and 3 8-byte stack slots, while separate FP bank uses XMM0/XMM1. Forward XMM0 float and XMM1 double to raw RDI/RSI, read exactly the third integer spill slot at RSP+24 into RDX. One explicitly scoped CALL to raw entry0 with aligned 8-byte frame, restore SP and typed result in XMM0. Other slots never loaded by adapter.

AAPCS64 all FP fixtures fill S/D0..7, ninth spill at entry SP. Mixed fills X0..7, ninth integer spill at entry SP; separate FP bank S0/D1. FMOV selected FP bits to W/X0/W/X1 and exact selected entry stack LDR into W/X2 before saving aligned x29/x30 frame; one BL to exact raw entry0, FMOV result S/D0, restore FP/LR/SP. No arbitrary pointer, no writes to incoming stack slots, no unknown stack offset. Actual feature SSE2 or FP/ASIMD checked.

Closed six-profile HIA packet author (two targets × three explicit carriers) stock verified and actually direct native x64 and stock VM executed. Each wrapper byte/word produced by HIA; assembly packaging provides only incbin and exact CALL/BL relocation/symbol metadata. Independent field decoder checks exact FP regs, selected entry-stack offset/read width before frame change, frame alignment/restoration, sole call and typed result. Conditional all-input symbolic selected-bit routing/stack proof models exact prior raw callee integer ABI and caller frame preservation, not arbitrary unknown stack or machine refinement.

## Independent actual observation and original refusal

Real typed C probes invoke all nine/eleven physically declared arguments with bit-copy input and result. Independent actual assembly probes explicitly populate every FP/GPR argument register and all bounded outgoing stack slots/canaries (SysV one FP or three integer spills, A64 one actual spill; verify saved outgoing words and additional canaries unchanged). Nonvolatile GPR/register/SP on x64; A64 X18 finite, X19–X29, LR continuation, low D8–D15 and SP. Each target independently observes eight requested/effective environmental modes, actual MXCSR/x87 or FPCR/FPSR unchanged through calls and restored. Full exact original raw+adapter linked code inverses, actual live RX read pre/post, no RWX/executable stack. Changed adapter linked nonrelocation byte or call displacement rejected without execution.

Physical pressure rows deliberately paired: identical three selected semantics and expected result, all other physical pressure lanes varied independently. `pressure_controls.py` independently rechecks exact previously qualified raw fixture hashes, walks all paired rows, verifies every ignored input word changed, and verifies both original target terminal receipts. No reexecution in this independent review. Original host+guest caps CPU30s, AS256MiB, stack8MiB, fsize16MiB, nofile32, core0. Actual native x64 and AArch64 QEMU guest; any guest qualification refusal prevents retries and leaves separate static evidence. No physical A64 claim.

### Actual terminal results

- 161 actual stock direct HIA producer and 161 original VM calls; six closed decoded conditional spill route/stack UNSAT,18 packet mutation refusals plus seven invalid selector controls.
- Three selected profiles ×512 independent reference rows per target. **1,935 true typed physical pressure C calls +456 independent register/outgoing-stack probe calls per target**, **4,782 actual calls**. Both actual targets PASS, no guest refusal/retry.
- 768 equal-selected-operand/result pairs, 5,120 distinct changed **ignored** physical filler words, exact fixtures observed in both actual target runs. Independent `actual/PRESSURE_CONTROLS.json`.
- 6 exact linked images,94 original raw function spans,210 raw call relocations,6 exact adapter call relocations,12 changed linked-image refusals, full live mapped byte checks and original feature/cap/FP state/nonvolatile and stack canaries.
- Three original `raw_parameter_budget` logical grammar refusals and five normal stock FP `E_HIA_TYPE` type refusals unchanged. Actual raw terminal SHA256 `9293e7e1fee3712b84033a27f01a9df3da6fc2221c2c0edbbcfbda5e25f95190` compressed `actual/PUBLIC_REPORT.json.gz`.

Reproduce from the exact stock and #1766 unified source folder, eight original kernel source paths, pinned solver and prior official A64 toolcache, and the two exact local prior terminal receipts mapped as `scalar` (#1779) and `mixed` (#1795):

```sh
PYTHONDONTWRITEBYTECODE=1 python -B qualify.py --hepta /path/to/stock --unified /path/to/1766 --kernel-map /path/to/kernel-map.json --toolcache /path/to/official-toolcache --z3-package /path/to/z3-4.15.4 --report-map /path/to/prior-reports.json --output /fresh/private/output
python -B pressure_controls.py /fresh/private/output
```

This is a deliberately separate physical register-pressure ABI carrier, **not added to the previous exact 110-row selector manifest or ordinary admission**. Any future manifest change requires an explicit new pinned contract version. No production/default/owner/install/service change or broad ABI qualification.
