# Current compiler mixed-resource loop profile

This independent profile extends the current three-register budget ABI to the
actual `f112 → f39` dependency closure. It keeps the word and forward-CFG profiles
unchanged. Its source is the fixed 477,114-byte current compiler source already
identified by the admitted projection contract. The complete 127-function Core
is admitted before selecting the two functions; a projected function is not a
replacement for that admission.

## Exact source slice

| Function | Complete interface | Blocks | Operations | Dependencies |
| --- | --- | ---: | ---: | --- |
| `f112` | `readbuf, mutbuf, u64 → u64`, read/write/trap | 8 | 28 | two calls to `f39` |
| `f39` | `mutbuf, u64 → u64`, read/write/trap | 1 | 27 | none |

The actual back edge is `f112.b7 → f112.b3`. It carries the ordered read-only and
mutable descriptors followed by four scalar values, including the incremented
loop index. The source compares two ranges of a read-only buffer, using lengths
and offsets loaded from the mutable descriptor. The bounded byte count and the
increment are actual source operations; this profile does not introduce a new
loop-fuel register or claim general termination.

The complete import interface retains parameter types **and parameter names**,
return types and effects. This slice does not introduce a returned loan. The
request binds the original whole Core, exact projection, original function
indices, each complete JSON request, and the actual imported function interface.

## Separate object and link domain

The input schema is `hepta.hia.bl-json.v1`; the internal symbol namespace is
`.hia_budget_loop_slots_v1.`. Packet, linker and descriptor magic values are
`HIACBL01`, `HIACLL01` and `HIACLA01`, and the ELF flag is `HCL1`. Public roots
use `.hia_budget_loop_v1_r6m7_r1_e0e_p` and the actual parameter count. These
identities prevent selection of an old two-pointer or forward-only CFG object.

Every internal function has either a `mutbuf` prefix or an ordered
`readbuf, mutbuf` prefix, followed by up to the original sixteen total parameters.
Each logical argument occupies sixteen bytes. The read-only and mutable resource
arguments both contain a pointer and length. Public entry descriptors encode
types 6 and 7 followed by type 1 scalars. No read-only argument is accepted where
the actual imported signature requires a mutable argument.

All blocks retain their function's same ordered resource prefix. A block edge
checks every source and destination type, function identity and resource origin.
It stages **all** arguments before writing any destination slot, including both
words of either descriptor. Back edges use the retained block relocations. These
rules establish symbolic origin preservation, not runtime physical disjointness
or storage ownership; overlapping external buffers are not declared impossible.

Byte loads accept the original read-only or mutable descriptor. Byte stores still
require a mutable descriptor and retain their individual bounds checks. The
existing explicit word load remains restricted to a mutable descriptor. The
unsigned `compare.ne` and `compare.lt` additions produce booleans. Checked shifts
retain the original trapping guard. Resource-valued operation results remain
outside this profile.

## Active-call budget and unchanged capacities

The original prologue, frame formula and argument-copy definitions are reused
byte for byte. The prologue checks and subtracts `((frame_bytes + 16) << 9) | 1`
before its frame and user-memory effects, keeps the remaining budget at `rbp-16`,
and preserves the result pointer at `rbp-8`. The eighteen-byte public wrapper
initializes the original `3221225728` budget once. Internal calls reload the
parent's already-debited remainder. Local loop edges neither allocate another
frame nor debit or refill that value.

This budget limits active stack and call depth; it is **not instruction or loop
fuel**. Sibling calls may reuse a parent's remainder. The existing call-graph
admission still rejects recursive module cycles. General recursive compiler
closure is not claimed.

The global limits remain 128 function records, 1,536 block records, 8,192
instructions, sixteen arguments, the original SSA/relocation/node capacities,
six MiB of active call stack and depth 256. The old forward-CFG profile still
accepts at most five blocks per selected function. The new explicit profile
accepts up to eight blocks, fitting the existing allocated tables; this is a new
accepted source shape, not a larger table or wider old-profile qualification.
Its object input/output, link and workspace caps remain one, eight and sixteen
MiB respectively.

## Normal validation and qualification boundary

The three normal authors emit separate frontend, object and linker HIA files.
Their rendered assembly must pass complete Core admission at the original
author capacities. Source-only controls use the real compiler closure and reject
source/projection rebinding, read-only stores, changed resource edge order,
unknown targets and read-to-mutable call promotion. They also compare the actual
retained budget, staging, checked-shift and relocation definitions.

Actual native compilation of those owners, their consumption of the two real
module requests and the resulting object/link data flow require separate,
source-bound observations. Source controls and image-manifest metadata are not
machine-code correctness proofs. An old CFG build receipt does not qualify this
profile. The linked OS entry remains a trap. No final ELF execution, installed
entry, whole-compiler self-rebuild or absolute machine safety is asserted here.
