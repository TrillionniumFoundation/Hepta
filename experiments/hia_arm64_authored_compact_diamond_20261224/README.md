# Exact compact register-direct HIA AArch64 pure acyclic diamond

Independent non-default experiment on exact #1662
 df87db45b7f5a5ed9aec03ab559fb030959a19b9/tree
039e32fffd63af2c7fa6308d389086b14082db7b. Existing HCFG6401, full old
packet/validator, original source/verifiers and HCFG6409 proof HOLD
unchanged. No owner/default/install/production change.

Exact original ordinary `hia_cfg_diamond` Core (four-block unsigned
u64 pure compare.lt, two add/sub arms, merge, fixed original constant
multiply and single return). Original native HCFG6401 source packet
fresh authored; new native raw validator reuses full old packet checks
plus exact forward branch/edge/operand/join shape before any write.
Old valid original `edge_swap` loop is explicitly refused by new scope
(actual old native source packet then actual lowerer no-write refusal).
No general branch or loop optimization. Compact native HIA emits actual
AArch64 integer words: unsigned CMP and genuine B.HS to false arm, true
ADD plus direct join B, false SUB, original constant constructed from
raw verified source using MOVZ/MOVK, MUL full x0, RET. No stack or other
memory, SP/LR writes, no callee-saved register writes.

New native helper12 functions/178 blocks/576 ops; exact direct object
91280B and duplicate DSO133200B, independently audited16 spans/91
internal/12 abort calls, sole f0 / GLIBC_2.17 abort, RX/NX/RELRO/NOW.
Final pinned repeat helper bytes exact. Actual14 native helpers (3
positive source/machine/container,1 original loop packet,10 raw exact
no-write refusals), old exact source/native old object identity bound.
Stock unchanged container actual object736B hash
1ce6a9f02fa63e6aab91afc48ef88adaa1764620b193ef959f57608e2c986ed0,
sole exact empty `.rela.text`, zero reloc entries.

Actual complete same-source text1056→44 bytes (264→11 instruction
words,95.83% code-size reduction), frame64→0, both actual complete
executed paths9/10 words. Independent supplied machine decoder covers
all11 words and derives conditions and both paths, complete disjoint
partition, all-input Core result on both and x18–30 preservation:
32 direct UNSAT. Four actual wrong branch condition/false arithmetic/
constant/displacement controls refused (3 SAT,1 structural refusal),
none executed. No timing or physical performance claim.

Actual original typed narrow-source one-program/144-case Linux AArch64
QEMU observer with unchanged ABI/loaded bytes/resource checks and
explicit1/144 fixture denominator only. Actual ELF15824B hash
65dd24f0520c7bfb372e4f294980270fa830a18893c328a56928cd8ce0536512,
144/144 typed cases and independent Core oracle; x0/x18/x19–29/SP,
2 complete private nonwritable RX ranges before/after,24 mapping parser
controls; exact generated→linked→loaded text. Original CPU10/AS256MiB/
STACK8MiB/FSIZE16MiB/NOFILE32/CORE0 host limits and guest readiness,
exit0/stderr0. Independent persisted 14 helpers/10 no-write, original
loop no-write refusal,32 UNSAT,144 actual target calls/2 RX. No physical
ARM64/Mac/Android/Windows, broad ABI, whole compiler selfhost,
production or absolute safety. DENY_ALL.
