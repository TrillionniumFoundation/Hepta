# Explicit HCFG6402: authored A64 bounded acyclic direct internal calls

Exact base #1573 b307f1ff0782c8236b1a47ba1026c664692ffc2c,
tree5f82288c87a07ef1870091ff750de780830a810c.
Separate HCFG6402 experimental source. Original HCFG6401 authored
source/semantics/closed refusal, HIALOW01, default backend and
owner/loan/resource/authority/install unchanged. The host representation
adapter uses existing verified exact Core and explicitly admits this
subdomain; it does not assemble any machine code. Actual new .hepta
source computes every emitted A64 instruction and displacement.

One exported entry (first), 1–4 closed reachable functions, all signatures
0–4 u64 args→one u64 result, no effects, total1–8 blocks. Original
HCFG6401 local u64 operations, bool comparison and typed CFG edges;
new operation8 direct internal call to a typed function table entry.
Dense local positional SSA slots, per-block 0–4 parameters/0–4 ops;
only immutable source-level packet fields. Acyclic rank assigned by
host admission and independently checked by the actual HIA lowerer:
every call target rank strictly less than calling function rank.
Physical layout interleaves function prologue and its block slots;
actual forward/backward PC-relative BL to exact entry points allowed.
No external call, relocation, multiple returns, recursion, >4 arguments,
resource or non-u64 ABI. Existing original tuple/9-arg examples remain
outside this explicit profile. HCFG6401 still rejects these calls.

Wire: four u64 header words magic HCFG6402, function count, total block
count, reserved0. Each function four u64 words first block, block count,
entry arity, strictly bounded rank; exact contiguous disjoint full
block partition. Each block 48 u64 words: local params/ops, typed term
and edge fields as HCFG6401, four args for each of two edges, four new
8-word operation records (opcode,left,right,immediate,call target,
argc,third/fourth arg). Unused fields exact zero, local use-before-def,
bool/word distinction, complete owner-local control flow and target
signature/argc/rank validated before any output write. Malformed input
returns0xfffffffd, output/workspace unchanged.

Frame80 bytes aligned, slots0–7 local scratch, slot8 saved x30, no
callee-saved GPR changes. Each caller stores args from local slots into
x0–3 and performs BL, result x0 stored in local slot. Callee allocates
separate frame, entry copies args, return restores LR and SP. Internal
CFG uses original parallel edge transfer and conditional branch.
Fixed 32-byte function prologue and 256-byte block slots, deterministic
NOP padding/no performance claim. One public ELF symbol covers complete
closed module text. Native packet structural checks are not whole Core
semantic admission.

## Actual independently verified results

Authored HIA source423eb84d… Core2aa1ccd6…,19 functions/207 blocks/
767 ops; unchanged stock direct A64 emitter produced native helper
126968B ae1d3c7a… and genuine GNU/Linux glibc DSO133624B 893c7741…,
27 complete spans,139 internal and19 abort calls, only f0 dynamic export,
only GLIBC_2.17 abort import, RELRO/NOW/NX/no RWX.
Independently repeated direct helper build exact byte-identical.

Original source fixtures from tests/fixtures/hia_arm64_call_module/
calls.hepta: exact original bodies alpha+beta+gamma and zeta+alpha+
beta+gamma; specific one-entry closed export selection and function
order only. Two semantically distinct external entry programs, nested
acyclic call depth up to4, genuine forward/backward BL. Actual HIA
guest lowerer emitted full864/1152 machine bytes; each independently
exactly matched GNU mnemonic assembler reference. Original unchanged
HIA native container consumed actual emitted bytes, not reference, and
produced actual ELF1544B SHA32c13f40c23022a70e50c10207c05a26ded901766b4f92611b4544de1c5e19aa
and1832B SHA40cff049d8919748b3e65edcdc8689708d68f06197048026dbac7cc26e1054b2.
15 actual malformed wire refusals (old magic, invalid table bounds,
partition/entry/arity/rank/recursive target/undefined call arg/unused
fields/cross-function edge); all original0xfffffffd, all untouched
output/workspace. Total19 actual native helper calls, each original
exact six hard+soft host+guest caps and actual full guarded HIA/glibc
RX/ABI/source checks; no fallback.

Independent supplied-byte acyclic interprocedural symbolic machine
execution verifies all seven original function instances on all u64
input bits (7 UNSAT result counterexamples), each exact BL site and
direction, fresh aligned frame, saved LR/SP restore, no x18/x19–29
writes, peak frame240B/320B. Two wrong-MUL→ADD code mutants SAT; two
wrong-BL-target code mutants rejected before execution. Proof restricted
to these original single-block call graphs; the bounded emitter also
allows combined multi-block+call but no combined path-proof/target
qualification here. Whole text also independently compares to
GNU assembler. No full ABI/ISA/absolute-safety claim.

Actual exact guest-generated objects linked into genuine freestanding
Linux ARM64 QEMU ELF31688B SHA
7a56b93cfdf7171190dd2d235a9b50e2a980539e994e4ad5f5b7cfaf0e61a921.
324 original independent Core and modular-oracle cases (alpha81,zeta243),
all actual full x0 returns, x18/x19–29/SP records, four whole complete
module loaded RX private nonwritable mappings/text identities,
independent stock24 proc-maps controls, all original exact resource
caps, terminal exit0/stderr0. Separate stock-derived compile-time
fixture denominator only (2/324), original observer unchanged; GNU
macro terminator spelling as prior. Independent raw readback verifies
19 actual helper calls,15 unchanged refusals, exact two object bytes,
7 actual-machine proof obligations and324 actual target case rows.
No physical Mac/Android, no installed release or whole native backend
selfhosting, no production. DENY_ALL.
