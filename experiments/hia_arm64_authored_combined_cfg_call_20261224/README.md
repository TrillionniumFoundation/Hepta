# Actual joint HCFG6402 multi-block CFG and ranked internal calls

Exact #1578 base45b243e58f923710889a16f82bf1d786554bba5d,
tree124d765dbaf29f71f6fd8da17d9de549714978df.
No new emitter or profile modification. Same exact HCFG6402 authored
native helper/DSO 893c7741… and original unchanged HIA container,
same original host+guest all-six hard/soft bounds, all original
source/guard/ABI/loaded HIA+glibc checks. Existing HCFG6401/HIALOW01
refusals remain intact. New closed combined path subjects:
- hia_call_loop: new simple wrapper calls exact existing stock edge_swap
  4-block backedge body with parallel swap; wrapper adds19. Five blocks,
  two functions, original edge_swap body unchanged.
- hia_branch_nested: new typed branch/join wrapper dispatches to exact
  original alpha/gamma/beta call module bodies; join multiplies17.
  Seven blocks, four functions, original nested bodies unchanged.
Both verified exact Core, with original-body selection and documented
new wrappers, not entire original stock fixture identity.

Actual guest HIA lowerer produced 1344/1920 machine bytes, independently
exact complete GNU mnemonic references; prior HIA native container
consumed actual emitted words, not reference, and produced exact ELF
2032B SHA13517a5f45c171aa0c5e5daaebe7615bcce851ebdb689a84a2e9101aa3923812
and 2616B SHA0c7891ad8a7fcedd371773e3ae10b0a11347dccc972eb179d825589c7e37a5c0.
Three genuine new recursive wrapper-target, wrong call argc, cross-owner
function edge invalid controls return0xfffffffd with full output and
workspace unchanged. Seven actual native helper calls under exact
unchanged original resource/ABI guards. No fallback, static reference
never passed to actual target caller.

Independent supplied actual-byte symbolic decoder proves all12 source
blocks for arbitrary local u64 input bits, 50 UNSAT counterexample
queries including13 direct callee-argument obligations. Calls use
rank-ordered arbitrary summary congruence: exact source/machine
callee target, ordered call event and all args equal, same pure summary
applied in both block transitions; every callee's own entry/prologue
and all local blocks proved under live stack preconditions. Induction
on acyclic call ranks and source block transition sequences, including
loop backedge and typed parallel moves; no universal termination claim.
Exact BL forward/backward targets, separate aligned frame80, saved LR/SP
restore, no callee-save changes. Two wrong actual MUL→ADD mutants
give SAT; two wrong BL target mutants rejected without execution.
This is combined path refinement for these two complete supplied-byte
subjects, not general proof of every language program/whole ABI.

Actual exact produced objects linked into genuine freestanding Linux
AArch64 QEMU ELF20944B SHA
da38dfbec8015211a299696fe4951d5b43d312f17d9828c50487b07ec446a62c.
117 independent expected and actual results, loop36 / branch81;
full x0/x18/x19–29/SP records, four complete actual whole-module RX
private nonwritable loaded ranges before/after, original stock24
proc-maps control tests, exit0/stderr0. Separate stock-derived
observer only changes fixture denominator to 2/117; original source
unchanged and GNU macro lexical adaptation previously proved.
Independent raw readback all seven helper calls, three unchanged
refusals, exact generated objects, 50 total/13 callee-arg proof queries,
117 actual target records. Physical Mac/Android, install, production,
whole compiler selfhost, absolute safety not qualified. DENY_ALL.
