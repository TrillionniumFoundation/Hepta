# Detached minimum move-wide streaming A64 planner — STATIC ONLY

Exact baseline #1824 c6a522779e539ba872a9f37cf88783eff1b763c4
retained unchanged. New explicit literal-aware 1..32 SSA u64 stream
source, same two input registers, old six binary ops and separate
u64 literal field/new seven-selector step contract. New only:
const_count and const_word select smaller MOVZ-vs-MOVN initializing
background and remaining MOVK lane writes with deterministic MOVZ
tie. No other source rule, liveness, physical X0..17, register/
pressure refusal, default/installed/admission/ownership route altered.
Canonical exact unchanged nine helper functions, including complete
frontier/step/finish. New two utility functions background_count
and use_movn. Independent exact direct A64 machine-body bytes and
normalized relative CALL26 site/type/addend/source-callee identities
for all nine unchanged bodies, all six public wrapper bytes and
semantic normalized call records unchanged. Public const_count/
const_word wrappers have changed underlying implementation by
declaration, not claimed unchanged behavior. No new helper runtime.

New HIA assembly source9b6cd21353c8c4aff13724e72ed65ab6a9bb66f4ffd6e7a2f180a9f548d253ea,
Core b646a672b3019d8e2143cb61328d6ffeee0637dc0655eaead1a392c7e84a7cab,
13 functions/138 blocks/432 ops. Actual direct helper ELF40056B SHA
3130e800c02b738b0021c11c2ce9c987416e56274a24a21cbe77392f3384f0e6,
two identical direct builds, static 19 spans/26 internal CALL26/
13 abort CALL26. Not loaded, linked for execution or executed.

Original #1824 exact 81 halfword category and144 lower-bound
symbolic proofs rechecked; minimal only within one initializing
MOVZ/MOVN plus single-lane MOVK instructions, not all possible A64
instructions or general optimizer. Exact published #1824
static archive/summary/old complete source streams read. New
qualification is compositional source VM and static only: all
changed live literals are evaluated using the unchanged public
ordinary Core VM on the actual new exact source step contexts.
Each q0..6 result checked against independent expected minimal
literal and old register maps. Exact unchanged literal-free,
dead-row and finish word outputs of old source are retained by
canonical unchanged function and unchanged guard/control branches,
not reexecuted or represented as new full source VM campaigns.
Independently decode and prove entire old and entire newly
composed word streams for each exact447 source graph (394 original
literal,41 exact prior binary,12 original wide literal). Static
hosted ELF reference only, not native object serializer/loader
or execution output. Actual direct A64 helper object only, no QEMU,
native helper runtime or target execution. Original QEMU refusals
and original resource/ABI policy remain untouched.

Actual new source Core VM calls2743: all344 original live literal
step contexts, q0..6 exact source VM selector results,81 primitive
category records plus invalid-selector checks and six old malformed
controls. 81 symbolic category and144 lane-coverage lower-bound
proofs independently replayed unchanged. Actual composed source
proofs: all447 original complete all-input supplied-word proofs
replayed and all447 new full composed source stream all-input UNSAT;
447 complete hosted static reference ELF byte checks. Independent
retained readback repeats all source/canonical unchanged identity,
changed literal source VM result framing, old and new full machine
proof and complete static ELF bytes without source VM or target
rerun. Exact native direct object unchanged-function/wrapper audit
also separately retained.

Actual composed static target text: 10732B old →10576B new,
exact reduction156B (39 words), with all original source graph and
register/liveness semantics preserved. Historical394 literal
5916→5760B; original exact41 native binary machine-word streams
2848→2848B; original12 mixed wide literal streams1968→1968B.
Prior distinct old compact historical394 actual native text4864B
remains smaller than5760B; do not overclaim this scoped improvement.
No physical timing/performance or all-program ISA claim. The first
baseline #1824 hypothetical minimum is now materialized in changed
Core VM words and complete compositional static proof, **not actual
native helper output or target runtime**.

Archive retains actual direct helper ELF/canonical Core, static
reference composed objects and exact source canonical bytes,
compressed complete source VM/proof evidence and independent
readbacks. Original QEMU/physical gate failures never retried.
No complete native selfhost, deployment/default/installed/production
or absolute safety claim. DENY_ALL.
