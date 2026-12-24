# Explicit native HIA AArch64 packed two-u32 NEON operations

Independent non-default experiment on exact #1667
72358952c0e05b753159a9721755ce3dac5699b8/tree
 e4f76a729da5d51bda4ba1c3c8eadd8c63818697. Ordinary HIA Core types,
ABI, existing default profiles, machine verifier, blocked HCFG6409
remainder proof, authority, installation and production unchanged.

Four new ordinary v8 scalar Core sources, raw two-u64 arguments and
one u64 result, each explicitly disassembles two u32 lanes using
ordinary wrapping casts and fixed literal32 checked shifts, computes
per-lane add/sub wrap or AND/XOR and packs; declared `trap` effect
retained, all three fixed shift guards proven. No new vector type,
public vector register ABI, or generic SIMD optimizer. The host
ordinary semantic verifier checks exact canonical source, then creates
representation-only HNEON201 packet with version/width/count/op and
exact canonical Core digest. Native HIA author validates all packet
fields and digest binding before writing and selects actual word
instructions: FMOV D0,X0; FMOV D1,X1; ADD/SUB .2S or AND/EOR .8B;
FMOV X0,D0; RET. No host target machine selection, no claim native full
source parser on this explicit path. Raw u64 integer calling convention,
only caller-clobbered vector D0/D1 and result X0 modified; no memory or
SP/LR writes. The lower64 of callee-saved D8–D15 is checked, not full
128-bit vector callee-saved state.

New exact HIA native helper5 functions/42 blocks/175 ops; direct helper
18832B, genuine closed glibc DSO67280B, duplicate object/link and final
pinned repeat exact; independent6 spans/20 internal/5 abort, sole f0 and
GLIBC_2.17 abort, RX/NX/RELRO/NOW. Actual20 native helper calls (8
positive and12 strict raw no-write),8 additional source-admission
refusals. Four actual 20B machine bodies and unchanged native stock
ELF wrapper, sole exact empty relocation section, no entries. Exact
independent official GNU mnemonic reference object generated only as
encoding oracle (SHA 9cf1453036be1b2cae08c76540194b4a39eb88c5cc16d577c1fd1a1c158bb48d),
all four complete target text bytes match; reference is never the HIA
producer/target object. Independent supplied decode vs ordinary Core
symbolic per-lane semantics:176 direct UNSAT (44 each: full x0 result,
3 fixed shifts, x1–30, D8–D15 low64 and modeled FPCR/FPSR identity).
Exact integer SIMD architectural scope only; physical state tested
separately. Eight actual wrong lane width/op or FMOV input mutants SAT,
plus two mathematical scalar carry/borrow replacement SAT, no mutant
execution. No timing, generic vector or whole-ABI proof claim.

Actual first observer C compile failed on conflicting macro name
(Werror) before link/target. Retained failure; only new C entry point
binding corrected, no observer checks/caps/timer change. Actual final
Linux AArch64 QEMU ELF35872B SHA
94dc94071c2f6629d18c249b4aea0138cf4807fad36bb86b10997d275829db84.
384 stock integer raw ABI calls and 1536 additional actual FP-mode
calls on same target objects (four effective FPCR/FPSR pairs:
0/0, 0x400000/0x1f, 0x800000/0x08000000, 0xc00000/0x0800009f).
1920/1920 actual result calls, independent Core/oracle, actual x0,
x18/x19–29/SP/LR, D8–D15 low64 and FPCR/FPSR preservation, original
observer FP state restored, 16 whole private RX ranges before/after
(two phases), exact generated→linked→loaded bytes,24 mapping controls.
Original FP assembly reused unchanged except established GNU macro
spelling; original timer not restarted between phases, original
CPU10/AS256MiB/STACK8MiB/FSIZE16MiB/NOFILE32/CORE0 host+guest readiness,
exit0/stderr0. Independent persisted readback all20 helpers/12 no-write,
176 direct proofs,1920 target/1536 FP mode/16 RX. No physical ARM64/Mac/
Android/Windows, general SIMD/FP, complete compiler selfhost,
production/absolute safety. DENY_ALL.
