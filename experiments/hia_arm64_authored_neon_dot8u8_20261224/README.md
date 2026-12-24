# Explicit native HIA eight-u8 widening UDOT with real ISA admission

Independent non-default experiment on exact #1695
5c383c2ad8de21ff7206763fbfd8d9df76a603a0/tree
a1f689e660a7671e3005ad7ef8ac0faf682ccc04. Existing ordinary Core types,
raw-u64 scalar ABI, earlier exact/wrapping widening dot semantics, old
verifier, guarded remainder proof HOLD, default/owner/install/production
unchanged. This object explicitly requires the dot-product feature; no
generic ARM64 ISA, typed vector or default dispatch claim.

One exact ordinary scalar v8 raw-u64 source, eight packed unsigned u8
lanes per input, cast each u8→u32 before multiplying, sum each group of
four products, u64 widen each group then add. Maximum 8×255²=520200,
no narrow 16-bit or 32-bit overflow. Literal 8..56 shifts and declared
trap remain. Host exact Core admission and HNDOT801 representation
packet; native HIA validates all words and source digest before creating
target text. Not a native full-source parser. Actual machine words:
FMOV D1,X0; FMOV D2,X1 (clear upper64); MOVI V0.4S,#0;
UDOT V0.4S,V1.16B,V2.16B (upper two groups exactly zero);
UADDLV D0,V0.4S; FMOV X0,D0; RET. Earlier independent assembler design
checks refused unavailable scalar ADDP S,V.2S and UADDLV D,V.2S,
without producing objects or executing targets; the valid full-width
variant is selected and checked. Raw GPR ABI only.

Native helper4 functions/34 blocks/111 ops, direct object15544B
SHA1b8d32a5b87bab61e848dce2d6a3ea4cc212566e93972e3076fc559854e15a59,
closed GLIBC DSO67240B
SHAc79a824ede24d7064edbf19e937d5897fe26c8e35f8fceefbb72dbe4db7552a7.
Duplicate object/link and final pinned repeat byte equal; independent
5 spans/21 internal/4 abort calls, sole f0/GLIBC_2.17 abort,
RX/NX/RELRO/NOW. Actual13 helpers (2 positive/11 raw no-write),
3 source admission refusals. Actual native target28B, stock ELF720B,
sole exact empty .rela.text (zero entries). Object
SHA9fb8dbe670d2de052d84ff7dad3e830b45fb7e5dcccca53ffa63be000a76c6fa;
text SHA3322480ff226a2dfdb7facd880bc0c93b04d7c50b4ba13a72d248459180d28c2.
Independent official assembler ARMv8.2-A+dotprod exact reference
SHAef613728aa571c7b94976272702c3ecdcf2a038d6d12918b79dec682fc3aee50,
not a target producer. Actual ARMv8-A baseline assembler refused
dot-product instructions, nonzero exit, no target object.

Independent actual full128-bit supplied instruction decoder and
ordinary scalar reference,59 UNSAT (14 literal checked shift,
1 full u64 result,1 upper two UDOT groups zero,3 independent lane,
4-product and8-product bounds,30 x1–30,8 D8–D15 low64,2 modeled
FPCR/FPSR). Three actual mutant SAT: wrong reduction input, signed
SDOT, nonzero initial accumulator; each exact independent mnemonic
ref, never executed.

The new separate guest feature wrapper runs after the unchanged
original six-resource handshake, checks the actual
/proc/self/auxv bounded LP64 read (one AT_HWCAP and exact AT_NULL)
and requires FP+ASIMD+ASIMDDP mask0x100003; official UAPI header SHA
30bf5e8db4af18d4f8bda6032ff767378423e6fa79cae8ed2dbacb6143c86638.
Same exact static ELF17568B SHA
60770ccf1c640b17d0d5308b225e2b2c764af61410d1395c79d326d77b080f95:
actual original-cap QEMU cortex-a53 HWCAP0x8fb, explicit refusal
zero target calls (exact transcript), exit0/stderr0; no prior
observer/target call. Actual QEMU max HWCAP0xeffffffb includes all
required bits, proceeds to the unchanged prior integer/FP observer
and timer. 96 raw GPR +384 actual FP-mode calls=480 actual observations,
actual X0/LR/GPR/SP/D8–D15 low64/FPCR/FPSR preservation and observer
entry restoration; 260 FP-mode results >u16 and exact520200 in all
four modes.4 whole RX private nonwritable before/after mappings,
24 mapping controls, exact original generated→linked→loaded bytes,
original CPU10/AS256MiB/STACK8MiB/FSIZE16MiB/NOFILE32/CORE0 host and guest
readiness on both phases, exit0/stderr0. Independent persisted
readback59 direct UNSAT/480 actual execution/feature-refusal zero
target calls, original gate intact. Not physical execution, timing,
general target discovery, full compiler selfhost, broader vector/FP
ABI or absolute safety. DENY_ALL.
