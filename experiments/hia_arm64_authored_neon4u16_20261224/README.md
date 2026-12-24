# Explicit native HIA packed four-u16 NEON multiply/saturation and QC restoration

Independent non-default experiment on exact #1676
41f9445b219387c1d53b4ba0b56384754db8489a/tree
75f8e1a560893f3da28ca3589e4df2b266c4fd25. Original packed 2×u32,
ordinary Core types/ABI, verifier/default, blocked HCFG6409 proof,
production/owner/install unchanged.

Two new ordinary scalar v8 raw-u64 bitpattern Core fixtures, four u16
lanes (wrap multiply; unsigned saturating add implemented explicitly
using u16→u32 widening, u32 sum, compare and select clamp65535, cast and
pack). Original fixed literal shifts16/32/48 checked, declared trap
retained. All exact source semantic admission and packet representation
are host-side (strict HNEON401 version,width,count,operation and exact
canonical digest); native HIA helper independently checks packet shape
and digest before writing actual instruction words. No host target
instruction selection or native full source parser claim, no public
vector types or default vector ABI. Native target GPR X0/X1 raw bits
transferred to D0/D1. MUL .4H =5 words20B. UQADD .4H =8 words32B,
explicit MRS X2,FPSR before arithmetic / MSR FPSR,X2 and ISB before
return, because UQADD may set actual FPSR.QC. X2 caller-clobbered only
for saturating profile, no nonvolatile vector/GPR, SP, LR or memory
writes. Lower64 of D8–D15 is preserved, no general128-bit vector ABI.

Exact native HIA helper5 funcs/38 blocks/157 ops, direct helper18152B,
closed glibc DSO67280B; duplicate object/link and final pinned source
repeat exact; independent6 spans/24 internal/5 abort calls, only f0 and
GLIBC_2.17 abort, RX/NX/RELRO/NOW. Actual16 native helper calls (4
positive/12 raw no-write),4 strict source refusal observations. Two
actual target objects20/32 text bytes each match separately independent
official GNU mnemonic oracle (SHA f7528db7f5a920a45cdd8af9a7c8f81de4f9479189fcabbcf1c22d61db56ef95),
never source of HIA target code. Stock actual container sole exact empty
`.rela.text`, zero relocation entries. Independent supplied all-input
SMT actual lane decoder against ordinary scalar Core:103 direct UNSAT
(50 MUL,53 UQADD; both9 fixed shift guards, four widened bound checks
for UQADD, full x0, permitted GPR and D register, modeled architectural
FPCR/FPSR identity). Actual saturating QC side effect modeled and saved
observable FPSR restored, missing restore actual machine mutant SAT.
Five actual machine controls all SAT (wrong FMOV, wrong lane width,
removed saturation, missing restore), none executed. No timing claim.

Actual static Linux AArch64 QEMU ELF23016B SHA
cb6412994914d93ccc95aa6960a56e9f50951724625b4ccb6b20d3337c0c4f38.
192/192 stock raw integer GPR observations plus 768 actual same four FP
mode calls =960/960, same prior exact #1676 observer C/FP assembly,
no timer restart. Actual effect modes 0/0, 0x400000/0x1f,
0x800000/0x08000000, 0xc00000/0x0800009f. 272 actual saturating
UQADD FP-mode observations across68 original saturation cases;136
actual saturated calls had QC initially clear and remained clear at
return (not merely already-set QC). Actual full x0/LR/GPR/SP/D8–D15
low64/FPCR/FPSR and observer entry FP state restored,8 complete whole
private nonwritable RX before/after across two phases, exact text
object→linked→loaded,24 mapping controls. Original CPU10/AS256MiB/
STACK8MiB/FSIZE16MiB/NOFILE32/CORE0 host and guest readiness, exit0/
stderr0. Independent persisted16 helpers/12 no-write,103 direct proofs,
960 target/768 FP/272 actual saturation/136 QC clear,8 RX. No physical
ARM64/Mac/Android/Windows, generic SIMD/FP, complete compiler selfhost,
production or absolute safety. DENY_ALL.
