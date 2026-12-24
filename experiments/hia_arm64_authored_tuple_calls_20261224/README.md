# Explicit HCFG6403 authored internal void and two-u64 return ABI

Exact #1583 base11f2d20fcdef5d0e3234f5a1caa7fc8239de5258,
treea6384fbc0474386d613ff4179ae493f4c7246231.
New explicit experimental HIA source/runtime lowering only. Original
HCFG6402 source, masks, refusals and target proof unchanged, previous
ordinary tuple_call remains outside HCFG6402. HCFG6401/HIALOW01,
ordinary production/default/owner/loan/resource/installed paths unchanged.

HCFG6403 keeps prior 1–4 closed ranked functions, total1–8 blocks,
0–4 u64 args, local pure u64 scalar/cmp/typed edges. Public entry
still exactly one u64 return. Internal signatures now explicit 0/1/2
u64 returns in x0/x1; void produces no result slot. Packet has original
four header words with new magic HCFG6403; per-function 6 words first
block,count,arity,rank,return count,reserved0. Per-block original 48
words; opcode8 call's immediate now explicit return count 0..2,
target signature checked exactly with rank/argc. Dynamic dense local
slot count increments by actual results (0/1/2), bounded 8 before any
emission. Return terminator first/second positional slots (original
first-target word reused only for return2), validates each initialized
u64 and exact unused fields. Other calls, params and CFG rules unchanged.
Native raw validator checks complete closed representation before any
write; malformed refusal0xfffffffd preserves output and workspace.
Existing source semantic verifier and explicit hosted representation
adapter still needed; Python does not emit target instructions.

80-byte scoped aligned frame, x30 saved/restored, 32-byte op slots
allow two independent result stores; void none. Direct BL targets
finite acyclic signature table, no external calls/relocations.
Internal return0 restores LR/SP only; return1 x0, return2 x0/x1
ordered, caller independent stores. No callee-saved GPR changes,
fixed NOP padding not performance claim. Root external ABI remains one
word; public pair/void and nine/mixed args remain explicit refusal.

Actual reproducible HIA source73bb45cc… Core2057f596…
19 functions/227 blocks/858 operations. Existing stock direct A64
backend helper148080B SHA cdd56944… and genuine glibc DSO199160B SHA
a2282d2d…; 27 complete helper spans,149 internal/19 abort calls,
sole f0 dynamic export, GLIBC_2.17 abort import, RELRO/NOW/NX/no RWX.
Independent repeated direct helper build exact.

Two actual source subjects: original stock tuple_call→no_result+pair
unchanged source bodies; separate new pair recombination wrapper
against same unchanged pair body, order-sensitive result. Native HIA
guest lowerer exact full864/576 machine bytes match independent GNU
mnemonic references. Actual prior native HIA container receives ACTUAL
new text, produces ELF1552B SHA
c8995e81c26002b2259b3a1d8a89b61ff0816fd5864ab4276e8a1db1c4692298
and1272B SHA
84e837aca03cdee9be98de3be0d21264331ec313265801f538a477cbacf1fe94.
9 genuine malformed native inputs (old magic, external two return,
void/result mismatch, pair 1/3 results, callee signature mismatch,
void ret slot, undefined second return, dense slot overflow) all
0xfffffffd with actual output/workspace untouched. 13 actual helper
calls, original all-six exact host+guest hard/soft caps, all original
full source readonly, private guards and helper ABI/loaded HIA+glibc.

Independent supplied actual AArch64 acyclic symbolic whole-machine
function execution: six ordered return-counterexample queries UNSAT
for both complete call graphs and independent structural void-call
proof; explicit matching BL targets, per-call LR/SP and independent
80B frames (peak160B), no x18/x19–29 changes, x0/x1 return ordering.
Two actual wrong-first-return-register source-slot evidence mutants
SAT and two bad BL target mutants refused; never executed mutants.
Proof restricted to actual single-block acyclic tuple subjects, no
combined multi-block tuple proof or full external ABI.

Actual exact guest-produced ELF objects linked into genuine
freestanding Linux AArch64 QEMU ELF20176B SHA
5669e1a1634f8df6790caaf23f5393ff050c28a36fe5f191efbc2412799f8311.
162/162 independent Core and modular oracle results, complete x0
return and x18/x19–29/SP ABI observations, four whole module RX
mapping/text records before/after, original stock24 parser controls.
All original exact host+guest caps; terminal exit0/stderr0. Separate
stock-derived denominator2/162 only, original stock unchanged.
Independent persisted raw readback all13 helper calls,9 refusal outputs,
two actual object identities, six actual stored proof queries,162
actual target records. No physical Android/Mac, production/installed,
whole compiler selfhost, absolute safety. DENY_ALL.
