# Detached literal-aware AArch64 streaming register planner — STATIC ONLY

Independent source experiment extending the original #1723 pure scalar
two-parameter row-stream architecture, without modifying the existing
planner or default/ordinary/installed routes. Bounded 1..32 SSA rows,
six original wrapping u64 binary operations plus new explicit op7
const(u64). Row is original 15-bit op/operand format; const row must
have both operand fields zero and separate exact unsigned 64-bit
immediate, binary rows require the separate immediate zero. Backward
frontier removes live constant output without adding artificial reads;
dead literal generates no words and does not change the physical map.
Native HIA source performs first available dead/empty physical register
selection over X0..17; X18 and stack never allocated, no spills.
The new separately versioned seven-argument step selector returns
word count (q0), two packed register-map words (q1/2), up to four
machine words (q3..6), or exact BAD refusal for invalid selectors/
row/map/pressure. Literal selection authors MOVZ on first nonzero
16-bit halfword (or one MOVZ zero) followed by MOVK on remaining
nonzero halfwords, no MOVN/minimal global optimizer claim. Existing
initial/finish semantics unchanged. Binary selection remains
source-compatible with the old six operations. No generic width,
floating-point, mixed ABI, calls, memory, loans/effects or broad
optimization claim.

Native HIA author assembly source SHA
06a2e0fd45a34fc1f0e3d7aedefe83b3414f008bfce6ff27262ef0bd044abddd,
Core55855efa660160702cd899a59de0509232f9862340e8d18db2e9cc73e8a207fd,
11 functions/128 blocks/407 ops. Actual direct helper object36944B
SHA09534c7fd9db2a2346013ecb82d59b5d28a0fdca85c837a22330eda82aeef910,
independent duplicate direct object bytes and static 17 span,
20 internal CALL26 and11 abort CALL26 inventory. No native helper
link/load/runtime execution or QEMU; all following source observations
are the unchanged ordinary Core VM interpreter, and independent
supplied-word static proofs, **not actual native planner calls**.
Hosted ELF files generated for static object inspection only, not
native container output, not executable/linked target qualification.

Original exact historical 394 constant-source corpus
17883d65c04327e4b53f1011b5797bc3f68549c2, original GENERATION.json.gz
remote byte identity, decompressed SHA4f8c222b6093129af41a6d4a61fc9a26108556340e80567a438f1960c55d05ef.
Original prior MOVZ/MOVN compact optimizer preserved, no replacement.
Exact 41 prior #1791 raw-to-A64 ordinary source graphs and original
actual native planner emitted binary-only words (no target retry).
12 new explicit mixed literal 32-row pure Core sources with live and
dead constants, original row/type/caps preserved. Independent
all-input halfword mask/encoding (16 masks) and 4 allocator/frontier
lemmas, not end-to-end proof of native helper compilation. All
word sequences independently decoded and compared with exact ordinary
Core graph; no program execution of generated target bytes.

Actual static-only source evaluation complete: 23,454 public
ordinary Core VM calls, 594 literal word selector results across
halfword masks and registers, six malformed source-VM controls
refused, all 447 complete source cases returned valid words/no
register-pressure refusal. 394 historical literal source exact Core
identities, 41 historical raw source binary cases **exact word-for-word
parity to original actual native A64 guest output**,12 new 32-row
wide literal Core examples. Independently decoded entire source-VM
word streams, actual source result equivalence all 447 all-input
UNSAT, 447 hosted static reference ELF objects with exact complete
machine bytes/symbols, no relocations. Independent persisted readback
all 447 Core source/physical register transition/static proof/ELF
identities and original 41 word parity, no source VM rerun.
No new native helper runtime or target execution.

Static comparison for same historical394 constant fixtures:
previous optimized compact planner actual text4864B, new literal
streaming Core-VM text5916B (+21.6%). Baseline prioritizes wide
register architecture and literal completeness, not speed/size
superiority. Across all447 static results 344 live and242 dead
literal rows; actual source VM literal MOVZ-only words1039. Additional
independent static move-wide lower-bound proof: all 81 category
patterns (each of four 16-bit lanes zero/0xffff/other), exact
MOVZ/MOVN + MOVK reconstruction all input bits,144 independent
lane-coverage lower-bound UNSAT obligations, MOVN improves 31
categories. Minimum only within one initializing move-wide plus
subsequent single-lane MOVK, not arbitrary A64 instruction sequences.
Measured current live literal counts imply a *hypothetical* min1000
words, 39 words/156B reduction across14 literal rows, all historical
literal family; no actual optimized emitter implemented here.
Independent exact report reproduction, no new source VM or target.
This is a concrete next performance opportunity with transparent
bounds, not a universal code-size or runtime claim.

Actual static custody contains the direct helper object and
canonical source, all 447 reference ELF and exact source Core bytes,
compressed source-VM query/proof report and independent static
readback, exact historical remote constant-corpus generation bytes,
and separately reproducible move-wide min/opportunity proofs.
Original resource-refused QEMU gates #1791/#1782/#1749 untouched,
no attempt or new QEMU/native helper execution. No physical,
general ABI/default/production, complete self-host, absolute safety
or timing claims. DENY_ALL.
