# Explicit native HIA two-u32 widening dot modulo-u64

Independent non-default experiment on exact #1691
1267cdc7fd56ee407bb20167db69ea62c9999995/tree
2254a860deb51d1071384a1212136255f5fddd71. Existing ordinary Core types,
ABI, prior four-u16 exact widened dot, prior packed NEON profiles, old
verifier, guarded remainder proof HOLD, default/owner/install/production
unchanged.

One exact new ordinary scalar v8 raw-u64 source: each input packs two
u32 lanes; widen each to u64 before multiplication, sum with ordinary
u64 wrapping addition. Each product fits u64, but their mathematical sum
can exceed 2^64−1; exact maximum 36,893,488,130,239,234,050 maps to residue
18,446,744,056,529,682,434. The fixed literal 32 checked shifts and
declared trap remain. Host exact Core admission + HNDOT201 representation
packet; actual native HIA validates all words/digest before writing;
host representation framing is not a native full-source parser. Native
word author: FMOV D0,X0; FMOV D1,X1; UMULL V0.2D,V0.2S,V1.2S; ADDP
D0,V0.2D; FMOV X0,D0; RET. No NEON public ABI, general vector type,
runtime/default or memory write.

Native helper4 functions/34 blocks/108 ops, direct object15384B
SHA731b2f9e75ec95d8e900987b9f4efea9e8e665a208c2047e785fea228119efd5;
closed GLIBC DSO67240B SHA37ac880e31c987efefa32a9a6a4e0cec8c8177b9c9d21b912fff43f7f49e6d98.
Duplicate object/link and final pinned repeat byte equal; independent
5 spans/20 internal/4 abort calls, sole f0/GLIBC_2.17 abort,
RX/NX/RELRO/NOW. Actual13 helper calls (2 positive/11 exact raw no-write),
3 host source refusals. Actual target text24B, stock container ELF720B,
sole exact empty .rela.text (no entries); target object
SHA989f65fe1b1bf493ef86ed5e52428a09833e048ab5e236e2f625b3c11d8d5bc4;
text SHA5b8b09ddde351171984a100eb51bf1fcc6eb97a332e1f2c419ed6d310cf989e6.
Independent official mnemonic reference exact byte equal,
SHAabc41606158ee57c830098d26a06b0eaf202ab9d9e9f275c267263356e706768,
not a target producer.

Independent supplied actual full128-bit lane decoder, ordinary source
bitvector result and low64 of its 65-bit product sum;46 UNSAT total
(2 fixed shift,2 actual result/wrapped sum,2 independent lane-product
bound and arbitrary u64 addition carry criterion,30 x1–30,8 D8–D15 low64,
2 modeled FPCR/FPSR). Carry (discarded bit 64) is not interpreted as an
overflow trap or saturating result. Three actual mutation SAT controls
(wrong ADDP input, signed SMULL, wrong second FMOV), first two exact
independent mnemonic negative references. Never execute mutant bytes.

Actual static Linux AArch64 QEMU ELF16376B
SHA94bc3b6bc2d5e4d261f5df82e75c7d795d3994c9ba2a276d04a6a9cf5312ff50.
96 raw GPR stock +384 actual prior four FP mode calls =480 target
observations, original prior C/FP assembly, original timer not restarted.
Actual X0/LR/GPR/SP/D8–D15 low64/FPCR/FPSR preservation and observer
entry restoration. 70/96 expected residues above 2^32−1,4/96 independent
mathematical u64 overflow cases; actual FP phase280 above-u32,16
overflow residue matches, exact maximum-sum residue in all four
modes.4 complete whole private RX before/after ranges,24 mapping
controls, exact generated→linked→loaded bytes under original
CPU10/AS256MiB/STACK8MiB/FSIZE16MiB/NOFILE32/CORE0 host+guest
readiness, exit0/stderr0. Independent persisted readback repeats exact
13 helper/11 no-write/46 UNSAT/480 actual target, all original caps.
No physical ARM64/Mac/Android/Windows, timing, broader vector/FP/ABI,
compiler selfhost, production or absolute safety claim. DENY_ALL.
