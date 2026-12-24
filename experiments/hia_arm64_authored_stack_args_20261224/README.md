# Explicit HCFG6404 authored ninth AAPCS64 stack argument

Exact #1588 base d72e5ddd1ce6a569adad799387b43c271f99066a,
tree b7dfcb12585dc00ce70e6ddeba3d4d7038d5c996.
New independent bounded single-block pure u64 argument ABI candidate,
not a superset of HCFG6403. Original HCFG6401/2/3 and HIALOW01,
default/installed paths, owner/loan/resource/authority unaffected.
Existing hosted semantic Core verifier and explicit representation
adapter remain required; no Python target-machine word emitter.

1–4 reachable rank-ordered acyclic functions, each one block and one
u64 return, 0–9 u64 args, ≤8 wrapped const/add/sub/mul/internal call
operations, ≤17 dense defined local slots. No mixed widths/signs,
tuple/void returns, CFG blocks, >9 args, recursion, owner/resource/loan,
memory or external ABI extension. Original mixed nine_arguments
fixture is still refused (new test); the two new explicitly pure
u64 fixtures are not a claim of original mixed-width qualification.

Wire HCFG6404 header four u64 fields magic,function count,zero,zero;
per function fixed1056 bytes: arity, op count, acyclic rank, return slot,
eight16-word op records (opcode,left,right,imm,target,argc,nine arg
slots,reserved). For native calls strict target count/arity/rank,
all args initialized and unused zero; ordinary ops require call
fields zero. Full input validation before any writes; malformed
0xfffffffd output/workspace unchanged. No semantic Core parser claim.

Each emitted function has fixed544 machine bytes (64 prologue,
8×56 op slots, ret and padding). 160-byte aligned frame: outgoing
ninth stack arg at SP[0], SP[8] reserved, locals offsets16..144,
LR at152. x0–x7 first8 incoming argument registers, ninth loaded
from entry SP (current SP+160) and copied into local slot; outgoing
ninth written to actual caller SP[0] before BL. Disjoint frame
allocated by callee; return restores LR/SP. No x18/x19–29 writes.
No arbitrary memory writes outside private frame and its outgoing
argument slot. Native HIA source computes every actual instruction
word/displacement; GNU reference only independent witness.
Deterministic padding and stack locals not optimized-performance claim.

Actual reproducible HIA sourcefe2f3a8d… Corefa075b04…,10 functions,
113 blocks,508 ops; stock direct A64 helper65496B ba88e538… and
genuine glibc DSO67552B a5a395bd…, 13 complete spans,81 private
calls+10 abort calls, only f0 and GLIBC_2.17 abort, RELRO/NOW/NX/
no RWX. Exact repeat independently reproduced.

Two distinct new ordinary pure u64 explicit sources:
hia_nine_alt alternating sum of all9 positions; hia_call_nine_alt
uses internal call with deliberate first-register/stack arg swap
(arg1 and arg8) then adds original a0. Independent zero/one-hot
every arg, boundaries and deterministic random cases 73 each.
Actual HIA guest lowerer generated full544/1088 machine bytes,
exact independent GNU mnemonic bytes. Prior unchanged HIA native
container consumed actual emitted text and produced ELF1232B
SHAfea4ed4b06c8b32c3985f6df90c7029344ac42e1120b50c2b388b9537369082e
and1784B SHAa857658142cffac321826adc444fc375e461b133be41b1810fa75a4f986be60a.
9 actual malformed controls (old magic, ten args, nine ops, invalid
return/rank/call argc/recursive target/undefined ninth/unused record)
all0xfffffffd with output/workspace unchanged, total13 actual helper
calls under original all-six guest+host exact hard/soft resource
caps and actual source readonly/private guards/HIA+glibc loaded
ABI observations. No fallback.

Independent supplied exact machine symbolic full acyclic result
execution, all9 u64 input bits including actual caller SP→callee
incoming argument and internal outgoing slot; three UNSAT all-input
result queries (three original function instances), two arithmetic
and one wrong ninth stack-argument code mutants SAT, never executed.
Actual LR/SP restored, independently modeled aligned disjoint
160B/call frames (peak320B), outgoing area and incoming read only.
No general ABI/ISA/all-language proof.

Exact two guest ELF directly linked into actual freestanding Linux
ARM64 QEMU ELF23264B SHA
b8200665b63c521421ae2f95f3289409ba478c1a2f5ffd6e187db623b7f4cfc7.
New independent nine-word AAPCS64 assembly caller passes real ninth
word at incomingSP and separately checks LR, SP equality, incoming
word unchanged and adjacent stack canary before emitting each row.
Stock C observer only adapts new 9-arg context and fixed2/146 fixture
denominator; original stock C untouched. 146/146 actual independent
Core/modular-oracle and full x0/x18/x19–29/SP rows, all actual ninth
stack word and neighbor canary checks, four complete whole-function
RX private loaded text mapping records, stock24 parser controls,
same original exact host+guest caps and alarm, terminal exit0/stderr0.
Independent persisted readback all13 actual helper calls,9 unchanged
refusals,2 exact objects,3 actual machine proof queries,146 actual
target records and guard evidence. Not physical Mac/Android, installed
or production, whole backend selfhost or absolute safety. DENY_ALL.
