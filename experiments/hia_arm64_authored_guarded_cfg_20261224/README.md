# HCFG6409 guarded scalar CFG source experiment — original proof gate BLOCKED

Explicit, non-default experimental source candidate based on exact #1640
12290f7cd8ac35127859db5ef72cc83afcae3f56/tree
5016f60669e0b6137fb3b3478faff7141f4dffe2. All old profiles, machine
verifiers, container, authority, installed and production routes unchanged.
This directory is a source-only checkpoint; the actual generated target
objects are **not qualified or executed**. No replacement proof or gate.

A separately authored native packet guard admits exactly one ordinary v8
unsigned u8/u32/u64 function with two parameters and one same-width result,
three blocks and explicit `trap` effect. Entry computes `count < width`
for a checked shift or `denominator != 0` for checked division/remainder.
Its true edge transfers the unchanged two inputs to exactly one checked
operation and return. False edge exclusively returns an explicit constant
sentinel. Native raw lowerer independently checks this exact packet shape
before any output/workspace writes, not merely trusting source admission.
The exact fixed 64-byte frame and typed normalization remain as before.
No arbitrary guarded programs, signed division, general trap or alias
semantics, no reduction in declared effects or security authority.

Actual independently pinned native packet helper 43 funcs/896 blocks/3392
ops, direct AArch64 object 460040B and GLIBC DSO 462192B; native lowerer
16 funcs/349 blocks/1240 ops, object 249816B and DSO 264504B. Source/Core,
object and exact independent two-link output pins are retained; full
nonrelocation, internal-call, abort-only GLIBC_2.17/import, f0/export,
RX/NX/RELRO/NOW controls. No new host target-code selector. The actual
native helper campaign passed original resource guards and 38 recorded
calls: 12 positive (source packet, raw lowerer, original container), 14
source refusals and 12 raw no-write refusals. Four actual generated ELF
identities (1512B each) recorded. Their text/packet/object identities and
refusal observations are in `evidence/actual-generation.json`.

Unchanged full-scope independent actual-byte `prove.py` returned
`machine semantic obligation unknown` on the 64-bit UDIV+MSUB remainder
return-equivalence obligation. Reproduced independently. The untouched
same direct solver returned 36 total UNSAT obligations across the actual
u8 guarded shl, u32 guarded shr and u64 guarded div objects, including
three actual predecessor-to-operation guard discharges and three actual
checked-operation guards; six deliberately wrong machine mutants SAT.
These observations do not pass the original four-object proof gate.
`observe_proof.py` is a read-only diagnostic with structured output only,
not an alternative gate; it explicitly records remainder UNKNOWN/REFUSED.
No remainder theorem substitution, no rewritten assertion and **no target
execution of any of the four objects**. The unresolved direct solver
obligation is a genuine proof blocker. The original gate remains failing
closed. No generic portability, physical ABI, production, HIA full selfhost,
performance, absolute safety or installation qualification. DENY_ALL.
