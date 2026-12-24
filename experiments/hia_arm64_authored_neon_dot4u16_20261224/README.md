# Explicit native HIA unsigned four-u16 widening dot product

Independent non-default experiment on exact #1683
48debaac4daa27682e462b3cd8c99d31c19aaf05/tree
f8913a19544f9d185d24c4a5d0e189011950361a. Existing ordinary Core types,
ABI, packed NEON profiles, old verifier, guarded remainder proof HOLD,
default/owner/install/production unchanged.

One exact new ordinary scalar v8 Core source, raw-u64 packed four u16
lanes per input, widen each u16→u32, multiply u32 and widen each product
to u64 **before** horizontal summation. Each mathematical 65535² product
<2^32, sum maximum 4×65535²=17,179,344,900 <2^34, so no narrow reduction
or 64-bit overflow. Fixed literal16/32/48 checked shifts and declared
`trap` preserved. Host exact ordinary Core admission + representation
only HNDOT401 packet (version,width,count,op,source digest); independent
native HIA raw packet validation before writing, not a native full
source parser or vector type. Actual HIA native word author selects
FMOV D0,X0; FMOV D1,X1; UMULL V0.4S,V0.4H,V1.4H; UADDLV D0,V0.4S;
FMOV X0,D0; RET. Raw-u64 GPR ABI only; no SP/LR or memory write, no
nonvolatile vector/GPR write.

Exact native HIA helper4 funcs/34 blocks/107 ops, direct object15376B,
closed GLIBC helper DSO67240B, duplicate object/link and final pinned
repeat byte equal; independent5 spans/20 internal/4 abort calls, sole
f0/GLIBC_2.17 abort, RX/NX/RELRO/NOW. Actual13 native helper calls (2
positive,11 raw exact no-write),3 host source-admission refusals. Actual
native 24B target text (6 machine words) in stock native object720B,
sole exact empty relocation section, no entries. Byte identical to
independent official mnemonic oracle (reference object SHA
4f6e39199240e1084de83e5fd5058110a58365109ac4b0297d96f0cb2a642bab),
never used as target producer. Independent supplied actual full128-bit
vector lane decoder vs ordinary Core all-input bitvector result;49
UNSAT total (6 fixed shift,full u64 result,2 direct independent bounds,
preserved x1–30/D8–15 low64 and modeled FPCR/FPSR). Three actual byte
mutation SAT controls (narrow ADDV, signed SMULL, wrong FMOV), first two
match exact independent negative mnemonic reference; never execute
mutants. No timing or physical/general vector claim.

Actual static Linux AArch64 QEMU ELF16376B SHA
 e5516b19b32032d93f82a50acfb06e94a429394041970da38b3e01c27a576bec.
96 stock raw integer ABI and384 actual prior four FP mode calls=480
actual target results, exact previous C and FP observer assembly with
original timer not restarted. Actual X0/LR/GPR/SP/D8–D15 low64 and
FPCR/FPSR preserved and observer entry restored. 30/96 source cases
above u32;120 actual FP-mode results above 2^32−1, exact maximum
17,179,344,900 observed in all four modes. 4 complete whole private RX
nonwritable ranges before/after across both phases,24 mapping controls,
exact generated→linked→loaded bytes, original CPU10/AS256MiB/STACK8MiB/
FSIZE16MiB/NOFILE32/CORE0 host + guest readiness, exit0/stderr0.
Independent persisted readback13 helpers/11 no-write,49 direct proofs,
480 actual target/384 FP-mode and120 above-u32/4 exact max/4 RX.
No physical ARM64/Mac/Android/Windows, broader vector/FP/ABI, compiler
selfhost, production or absolute safety. DENY_ALL.
