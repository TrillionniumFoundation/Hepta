# Explicit x64 acyclic unsigned branch plan v1

A selected, bounded HIA source API allows an agent to submit either explicit
forward branch instructions or conditional moves for one closed primitive
v8 Core function with two u64 parameters and one u64 result. The plan is
bound to the exact canonical source hash and has its own versioned schema.
No implicit machine plan search, default Direct change or new runtime route.

Separately implemented encoder and supplied-byte validator admit only
register MOV, ADD, SUB, CMP, scale-one LEA, unsigned JB/JAE short forward
branches, unsigned CMOVB/CMOVAE, and RET. They require exact instruction
boundaries, no tails or unreachable bytes, complete coverage of acyclic
original source paths, no unknown flags, no borrowed memory, calls, stack
manipulation or preserved-register writes. Strict bounds: one source
function, at most eight source blocks, 32 operations per block and 64
machine instructions; no unbounded control flow. Unsupported or refuted
objects do not authorize publication.

The validator independently reconstructs the original unsigned Core CFG
and the supplied bytes including CF transitions. It proves full 64-bit
RAX result equivalence and unchanged integer preserved registers/caller
SP before RET under the declared caller stack model. Each structural
machine path must be satisfiable; the union covers entry and paths are
pairwise disjoint. The fixture branch and CMOV objects require 9 and 5
SMT queries, respectively. Legal wrong predicates have actual SAT
counterexamples. Checker, original verifier, solver, source byte and
published-object identities are bound/rechecked.

Actual fixture SHA-256:
- branch: a69b94228c7ec4b206adcdac052dc8e542c44191b0fd429e9c0545b896ab5249
- cmov: 3c774faff4d43154279ae14b83642cf3cd0a0e9f33caedf15efefe7eba0c883b

Source regression tests run both supplied objects through independent
actual linked/loaded x86-64 integer SysV ABI and value observations,
including 8,290 calls with edge and random input pairs. The predecessor
independent #1472 research measured 41,205 five-arm actual calls and
different branch/CMOV profitability by workload. This is not proof of
universal optimization, whole ABI/ISA, arbitrary control flow, default
runtime installation or production execution authority.
