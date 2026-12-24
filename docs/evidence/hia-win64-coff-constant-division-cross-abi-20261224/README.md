# Win64 direct COFF constant division v1/v2: actual Linux cross-ABI and static PE only

Source [#1453](https://github.com/TrillionniumFoundation/Hepta/pull/1453) exact `19f76c6710351098ccd044e44c0413212b4e9a93`, tree `6d0fca6462611cac1dd37a35cea75df5d404e985`, exact #1440 parent `9a9781fce40837af6314b8e3e568ab29e31b446a`. Direct HIA object uses Microsoft x64 RCX input, RAX return (not SysV RDI). Source checked independently through exact remote plugin tree/blob identities; local actual evidence ran on the exact tree-equivalent staged source. Previous Win64 scalar profile and default route unchanged.

## Proof and original cross-target cases

The 18 actual supplied AMD64 COFF objects contain one complete RX text section and one sole external function, zero imports/relocations. Closed primitive v8 u64 checked division source, explicit independently verified magic/shift or power variant. Actual complete independent instruction/object decoder never invokes producer or uses supplied plan for proof. v1 literal MOVABS RAX, MUL RCX, MOV RAX,RDX, SHR, RET; v2 power MOV RAX,RCX, SHR, RET; v2 add-back exact RCX multiply-high, SUB/SHR residual, LEA register sum, shift, RET. 18 SAT parameter domains +36 UNSAT numeric obligations (unsigned intermediates and full original quotient equality); seven legally encoded incorrect formulas SAT-refuted, no publication. Decoder checks only volatile GPR effects, unchanged nonvolatile GPRs/RSP before RET, no explicit memory access except architectural return address read, no home space, nonvolatile XMM, MXCSR/x87 or direction flag mutation. Arithmetic flags are volatile. Scope assumes valid original Win64 call stack and executable unchanged text; no full ISA/ABI/CET/SEH theorem. All 22 source regressions passed and 2167-file source support closure checked.

| Version | Divisor | Explicit variant | Exact magic | Shift | Text bytes | Actual Linux ABI calls |
|---:|---:|---|---:|---:|---:|---:|
| 1 | 2 | mulhi_shift | 9223372036854775808 | 0 | 21 | 4109 |
| 1 | 3 | mulhi_shift | 12297829382473034411 | 1 | 21 | 4109 |
| 1 | 5 | mulhi_shift | 14757395258967641293 | 2 | 21 | 4109 |
| 1 | 10 | mulhi_shift | 14757395258967641293 | 3 | 21 | 4109 |
| 1 | 16 | mulhi_shift | 9223372036854775808 | 3 | 21 | 4109 |
| 2 | 2 | power_shift | — | 1 | 8 | 4113 |
| 2 | 4 | power_shift | — | 2 | 8 | 4119 |
| 2 | 32 | power_shift | — | 5 | 8 | 4132 |
| 2 | 9223372036854775808 | power_shift | — | 63 | 8 | 4115 |
| 2 | 7 | mulhi_add_shift | 2635249153387078803 | 2 | 28 | 4123 |
| 2 | 14 | mulhi_add_shift | 2635249153387078803 | 3 | 28 | 4128 |
| 2 | 19 | mulhi_add_shift | 12621456471485482685 | 4 | 28 | 4132 |
| 2 | 31 | mulhi_add_shift | 595056260442243601 | 4 | 28 | 4132 |
| 2 | 63 | mulhi_add_shift | 292805461487453201 | 5 | 28 | 4132 |
| 2 | 65535 | mulhi_add_shift | 281479271743490 | 15 | 28 | 4127 |
| 2 | 9223372036854775807 | mulhi_add_shift | 3 | 62 | 28 | 4116 |
| 2 | 100000000000000003 | mulhi_add_shift | 8137815841988765045 | 56 | 28 | 4132 |
| 2 | 18446744073709551615 | mulhi_add_shift | 2 | 63 | 28 | 4112 |

The v1 five original sources/corpus are the same #1429 canonical sources and 4,109 values per divisor. The v2 thirteen original/full-width #1440 sources and all binary case records are exact-sha matched (original 4,112 prefix plus per-divisor boundaries). All 18 canonical source identities match actual ARM64 scope; all 13 v2 corpus identities match. Wide unsigned values are exact decimal strings in the public JSON projection. No speed or runtime throughput claims.

## What physically ran, and what did not

**Actual Dot Linux x86-64 Microsoft cross-ABI:** 18 independently proof-gated exact COFF supplied text bodies mapped in fresh private guarded pages, made nonwritable RX before calls. Independent Linux SysV-to-Microsoft caller invokes the actual code with RCX input, genuine architectural CALL and 32-byte shadow/home space. The separate C/assembly caller is compiled only for observation; never compiles HIA divide. **74,158 actual quotient+ABI rows**, zero mismatches, 18 complete original-to-loaded exact text ranges and 36 pre/post private RX mapping checks; all actual rows checked eight nonvolatile GPRs, actual RSP restoration and untouched 32-byte home space, full128 XMM6–XMM15 canaries, DF clear, actual MXCSR and x87 control unchanged. Full private executable mapping removed after each invocation workload.

**Static PE files only:** independently GNU i386pep linked all 18 exact supplied COFF objects to static PE files, each exact unique public divide symbol and complete original file text bound in nonwritable RX section by independent PE parser. These static PE images have diagnostic entry linkage only, were **never executed** and are not native Windows loader or application evidence.

Independent persisted re-read re-proved 18 exact supplied objects, rechecked all original canonical/corpus bytes and complete PE/loaded observation ranges, 74,158 actual raw cross-ABI rows and all 55 command digests across 254 retained artifacts. Actual original Linux summary SHA256 `9c02b9eaf1e69b475a4108e0ce436bc2494fccf87831982d3609b4a93dda7bce`; exact fixture manifest SHA256 `cfb706963cff821d2899f5192105f1160f19a1565335df631bded226674ae704`; independent receipt SHA256 `170b9327269086ecf494f941c4f46a0c6139a115639534ea4f5cca00139ac0d4`. Public [OBSERVATIONS.json](OBSERVATIONS.json) gives exact object, proof, original text, corpus, static PE, raw and observer executable identities; digest references identify private retained source/evidence, this projection is not the private bytes.

**Native Windows AMD64 remains blocked.** At the current observed check 2026-12-24 11:59 UTC, exact new hosted workflow [51580062880](https://github.com/TrillionniumFoundation/Hepta/actions/runs/51580062880) upstream Linux producer job 159419638826 queued, conclusion null; no downstream actual Windows job allocated. Previous independent hosted workflow [51552985101](https://github.com/TrillionniumFoundation/Hepta/actions/runs/51552985101) upstream job 159329298621 also queued, conclusion null. Current authorized environment inventory has no Windows target (only Dot and configured Linux/macOS hosts). No reboot, system change, user data access, native Windows execution, or workflow rerun. Separate pinned read-only-credential workflow describes real Windows-2025 MSVC observer and independently parsed PE/actual native AMD64 loader gate. Source/static controls do not qualify that gate before real execution. No ROG or 4060 timing interference.

No general/default optimizer, production Runtime, whole-language safety or full cross-platform qualification is claimed.
