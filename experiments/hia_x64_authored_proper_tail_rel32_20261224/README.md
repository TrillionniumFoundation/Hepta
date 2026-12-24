# Explicit HIA-authored x64 proper tail-transfer for exact two-function Core

Exact independent #1616 parent `0af7a975d998181bc655f9894766007a959dafed`, tree
`66bc07ab69ce3603e3169a3a990239963f96ae95`. Same exact source and actual prior
#1641 comparison objects; new separately scoped HIA tag4 packet encoder,
not a replacement for tag3 or an existing/default machine profile. No owner,
loan, install, security, registry, production or physical device activity.
No B3/native full compiler selfhost qualification.

## Same typed Core, distinct tail machine plan

Source is unchanged two-function pure v8 Core from #1641: hidden helper
`a*factor+b`, public `outer(a,b,n)` returns `helper(helper(a,b),n)` with
wrapping u64. Factor17 exact original; factor128 separate explicit derivative.
The new plan preserves both logical original typed source calls. It saves RBX,
saves n, performs actual direct CALL to hidden helper, moves first result
and saved n into next helper argument regs, restores RBX, then **tail JMP**
to helper. Helper RET now returns directly to original user caller, with no
second pushed return address or public extra RET. Both forward and backward
layouts, same two source bodies. Tag4 pure native HIA encoder computes both
signed E8 CALL and E9 JMP rel32 from actual ordinary native instruction-length
layout. Adjacent target (relative zero) is legal only for JMP, not CALL;
current instruction range, out-of-range signed position or malformed fields
refuse. Same six u64 fields and existing pure caller/scoped RBX records,
explicit new op8 tailJMP. Host uses native actual encoded instruction lengths
and supplies exact function layout offsets; no host code bytes or relative
operand calculation. Existing ELF container only. Native HIA computes the
signed low32 displacement and E8/E9 opcode itself; independent reference
bytes only compare native output, not supply output. Actual generated
complete factor17 forward machine text29B:

```
534889d3e80c0000004889c74889de5be900000000486bc7114801f0c3
```

Factor128 actual text32B, same source bodies with changed literal. Exact
native forward CALL +12, JMP +0; backward factor17 CALL -17/JMP -29;
backward factor128 CALL -20/JMP -32. Two independent actual 1,018-control
native record runs each649 refusals plus40 selected native records, exactly
8 target relative transfers per run,4 source-shape refusals. Existing tag3
native executable from #1641 actual unchanged 4 refusals for unsupported
new tag/JMP and adjacent CALL; 12 old specialized semantic verifier refusals
for all four new source+objects. No old admission altered.

## Independent finite machine and exact source proof

Unchanged independent `bind.py` from #1641 checks complete closed ET_REL
section/string/symbol layout and exact hidden local helper/public outer
partition, zero ELF relocations/imports. New separate `verify.py` independently
decodes *supplied* actual machine bytes, consumes no encoder or selected
plan. Every byte in both functions decoded; CALL only within outer to exact
helper entry with aligned SysV stack, JMP terminates outer at exact helper
entry. No hidden instruction extent, nested/external recursion, memory
operand, arbitrary stack operation. Bounded private stack model assumes
valid mapped caller return address and two private aligned words. Actual
first helper CALL stores next PC at entry RSP-16 and RET consumes it; saved
RBX at entry RSP-8 restored before JMP, original caller stack/return address
restored at exact tail-entry offset0. No second return slot; terminal helper
RET consumes original unchanged caller return word, leaves RSP entry+8.
Independent source evaluator walks exact original typed source call graph;
both dynamic machine argument vectors verified against original calls; all
arbitrary u64 inputs and caller callee-save state. Per object 7 UNSAT and1
SAT domain, four objects =32 proof obligations per run. Three valid semantic
object mutations concrete SAT; ten explicit structure/stack/relative call
refusals, including a valid re-bound object with POP removed, its remaining
CALL/JMP target offsets corrected, rejected specifically at original caller
stack restoration assertion before tail. Other invalid target controls include
inside helper, recursive outer, outside text and tail-as-CALL. Mutants never
executed. No arbitrary x86 ISA, OS, complete ABI or general executable safety
claim; no new execution authority.

Actual native ELF-only linker after supplied-object proof: unchanged complete
text, hidden helper bound and not dynamic, sole public outer, zero relocations,
RX-only, NX stack, no RWX. Actual mapped bytes of both complete function
ranges independently checked before/after. No C/Rust codegen for HIA targets.
Two independent actual final local runs each71,680 full RAX,6 callee-save
and RSP canary checks,26,019,840 timed calls. Total143,360 ABI correctness and
52,039,680 timings. Same exact previous #1641 source/Core and corpus hashes;
stock/C++14.2/Rust1.95 and both original two-CALL objects are byte-identical
prior actual comparison subjects, not differently rebuilt. Seven arms,
11 rotated/reversed paired rounds per factor/corpus/run, full integer fixture
and checksum. New actual native output/proof bytes repeated identical,
216 independent persisted identity checks. Paired speedups across all
layouts, runs and corpora:

| exact same-source reference | observed paired median speedup range |
|---|---:|
| prior two-CALL forward | 1.135–1.282x |
| prior two-CALL backward | 1.128–1.278x |
| ordinary stock Direct | 2.541–3.848x |
| previous same-algorithm C++ | 0.921–1.069x |
| previous same-algorithm Rust | 0.873–1.043x |

This resolves the specific finite extra CALL/RET tail overhead, reproducibly
faster than both old HIA two-CALL layouts in every paired median, near C++/
Rust parity. Both negative comparator rows and complete variation retained;
not universal superiority. Prior #1641 actual GCC/Rust tail-transfer
reference disassembly unchanged. General tail legality, cross-module ABI,
full recursive compiler optimization and arbitrary source programs remain
outside this deliberately small explicit plan, do not change defaults.

Reproduce at exact #1616 parent source with original Direct, Z3 4.15.4,
GNU ld, and exact prior #1641 source/evidence artifact custody:
`generate.py output`; `verify.py output`; `old_refusals.py output
<prior-1641-generated-output>`; `benchmark.py output benchmark
<prior-1641-benchmark>`; repeat into `output-repeat`, `benchmark-repeat`,
then `readback.py`. New destination directories. All native output/proof and
actual timings bound; first solver queries and actual control receipts
included. No production or install authority; DENY_ALL.
