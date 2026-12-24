# Explicit HIA-authored x64 two-function internal CALL rel32

Exact independent #1616 parent `0af7a975d998181bc655f9894766007a959dafed`, tree
`66bc07ab69ce3603e3169a3a990239963f96ae95`. Separate finite local experiment
after #1634/#1639 pure leaf encoders; old specialized/default profiles,
owner/loan/install/security/registry and production unchanged. No physical
host checks or runs. This is not B3/whole compiler selfhost qualification.

Exact original typed Core `internal.hepta` has one hidden helper
`helper(a:u64,b:u64)->u64 { a*17+b }` and one public `outer(a,b,n)->u64`;
outer calls helper(a,b) then helper(first,n), returns second. All wrapping
u64, one block per function, no effects, exactly two typed internal calls.
A distinct factor128 source derivative (same bodies except literal) exercises
native shorter/wider signed immediate encoding and different backward
relative distances. Exact source/Canonical Core identities separately kept.
No semantic/body rewriting for either layout.

## Actual HIA instruction and relative call computation

Host verifies ordinary Core and selects explicit instruction records and
function order. New pure HIA `call_encoder.hepta` version tag3: six u64
fields `(tag,op,dst,src,imm,aux)`, admitted low regs RAX/RDX/RBX/RSI/RDI.
Ordinals PUSH RBX=1, POP RBX=2, MOV64=3, ADD64=4, IMUL64 positive imm8/32=5,
RET=6, exact relative CALL=7. Push/pop only RBX, canonical zero unused
fields. CALL fields `imm=pc`, `aux=target`, `pc<=65530`, `target<=65535`,
not current instruction or immediate fallthrough. Actual HIA computes signed
`target-(pc+5)` low32 operand bytes and E8 opcode, and returns all instruction
bytes + count in u64. Host does not compute the relative operand; layout uses
actual native ordinary instruction lengths and specified CALL record fixed
length five, then supplies exact source symbol positions in second pass.
Independent record byte reference only compares native output, never used as
target producer. Existing ELF container writer packages actual native bytes;
resolved local relative operands need **no ELF relocation**. Both forward and
backward symbol orders actually encoded and executed, four actual objects
(factor17 and factor128 times two orders). Public outer saves RBX, copies n,
CALLs helper, moves first result/n, calls helper again, restores RBX, RET;
helper is hidden-local and never exported to the dynamic loader. Exact sample
factor17 forward text30B:

```
534889d3e80d0000004889c74889dee8020000005bc3486bc7114801f0c3
```

Two repeated actual native encoder runs, each 803 packet controls/519
refusals plus44 selected records,8 actual HIA-resolved CALL operands
(four objects);4 source-shape refusals. Actual forward displacements +13/+2;
backward factor17 -17/-28 and factor128 -20/-31. Correct target positions
independently decoded from actual supplied object bytes; no host encoder
substitution. Native HIA encoder built by original ordinary Direct HIA path,
not a cold B3 claim.

## Independent source semantics and exact machine proof

`bind.py` independently validates exact ET_REL header/sections/string tables,
metadata/padding, hidden `helper` and public `outer` symbol extent, complete
text partition and zero external relocations/imports. `verify.py` independent
finite decoder/model and canonical Core evaluator uses neither encoder nor
packet/plan. Includes actual signed CALL operand, complete instruction
boundaries and no unreachable/malformed hidden text; exact two actual
machine transfers land at hidden helper start, both typed u64 argument
vectors match original Core call expressions. All arbitrary u64 inputs and
caller scalar callee-save states; valid aligned SysV caller stack and mapped
private stack of two words + valid caller return assumed. Push RBX at entry
restores alignment, each nested CALL owns return slot at entry RSP-16, actual
helper RET consumes only exact stored return PC, public POP restores original
RBX, terminal RET consumes original caller address (untouched) and leaves
RSP entry+8. No other data memory, no external calls; all function bytes and
both dynamic helper executions covered. Each four supplied objects has
6 UNSAT arbitrary-input/callee-state/typed-call obligations and1 SAT domain
check, total28 queries/run. Three valid semantic mutations yield concrete
SAT (wrong helper factor, saved n, second-call argument). Six malformed
control refusals (inside helper, recursive outer, outside text, POP in place
of PUSH, premature RET, forbidden register/memory form); no mutant executed.
No arbitrary ISA/whole executable verifier or absolute safety claim.

Link only already proof-checked native HIA output through GNU ld. Independent
linked DSO check: complete unchanged `.text`, only public `outer` exported,
hidden helper exactly bound with symbol range, no relocations or other
executable section, RX-only mapping, NX stack, no RWX. Actual native loaded
**complete** text range (both functions) verified before/after, hidden helper
not dlsym-accessible. Actual original ordinary Direct stock objects for both
exact sources plus C++14.2/Rust1.95 references (same unsigned wrapping math,
`noinline` helper) in two complete independent local runs: 102,400 full RAX,
6 callee-save registers and RSP canary observations; 37,171,200 timed calls
with full independent integer fixture and checksum, 11 paired rotated/reversed
rounds per condition/corpus/run. Actual repeated native output and proof
records byte-identical;192 persisted independent identity checks. Existing
three specialized verifier paths actually refuse all four objects/sources
(12 recorded refusals, unchanged).

Paired speedups vs original stock Direct across both repeated runs and both
orders 1.431–2.718x. Same C++ ratios0.580–1.034x; same Rust0.598–1.010x. Most
measurements slower than same C++/Rust; noisy isolated wins not superiority.
Actual reference disassembly included: both C++ and Rust generate one CALL
then a tail JMP for second logical source call; C++ uses interprocedurally
known private clobbers and no explicit saved RBX, Rust uses similar save and
restore to HIA and tail transfer. This first explicit HIA machine plan does
**not** implement that tail-call optimization. Negative timing, all per-round
measurements and both actual repeated runs retained. Finite direct internal
CALL generation verified; full general typed call backend and tail transfer
separate work, no claim universal performance.

To reproduce at exact parent, set PYTHONPATH to exact checkout and pinned
Z3 4.15.4, use original existing C++14.2/Rust1.95 and GNU ld. Run
`generate.py output`, `verify.py output`, `old_refusals.py output`,
`benchmark.py output benchmark <rustc>`, repeat into `output-repeat` and
`benchmark-repeat`, `readback.py`. No new target compiler for HIA text.
Binary and synthetic raw corpus bytes remain reproducible and bound by
receipts; explicit sources, original and repeated benchmark JSON, all first
run solver query bytes and actual malformed/refusal controls included.
DENY_ALL; no production or install authority.
