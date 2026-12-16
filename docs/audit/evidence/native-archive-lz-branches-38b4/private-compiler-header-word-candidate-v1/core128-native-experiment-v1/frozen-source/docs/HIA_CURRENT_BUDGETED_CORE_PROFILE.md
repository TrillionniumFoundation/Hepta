# Complete current compiler module profile

`hia.current-budgeted-core-slots.v1-linux-x86_64` is a separate module ABI and
source relationship for all 127 functions of the fixed current compiler
`examples/hia_bootstrap/selfhost.hepta` (Git blob
`939ff2b759465793faab3d48725ef51a84fb9028`). The old scalar, borrowed, word, CFG
and mixed-resource loop profiles and their existing qualification remain intact.
This profile does not accept their object markers or manifests.

## Complete source admission and real partition

The public request interface admits the complete original primitive v9 Core
before deriving module data. It then compares every requested projection against
a fresh derivation from those exact source bytes. A serialized projection is
data and is never used as an admission capability.

The complete source has 127 functions, 1,526 blocks and 8,183 operations. Original
limits stay 128 function records, 1,536 blocks, 8,192 instructions, 2,048 local
values, 16 parameters and 12,000 relocations. A deterministic dependency-first
walk from `f0`, excluding only its already identified self edge at `f45`, assigns
the first 64 complete functions to `compiler_core_helpers`. The remaining 63
form `compiler_core_frontend`. The helper module is dependency closed. The
front module imports 54 real helper interfaces: its definitions plus imports
total 117, within the original 128-record bound. No fake body or import stub
enters the original admitted Core.

The partition uses the existing projection's named `dependency-closure` mode,
whose old `whole_program_coverage` field therefore remains false. A separate
comparison establishes that this particular `f0` closure contains all 127
actual current functions and that no source function was omitted or duplicated.
This does not change the meaning of the old projection field.

## Positional scalar and resource parameters

This ABI keeps each complete logical argument at its actual parameter index in
a 16-byte slot. Scalar values occupy the first word. `readbuf` and `mutbuf`
occupy pointer and length words. Parameters may be interleaved: the real `f110`
signature is `bool, mutbuf, u64`, and its resource is at position 1 rather than
at the start of its argument list.

Within each function, every block preserves the ordered subsequence of the
function's resource origins and their read/write types. Edges check all source
and destination types, stage the entire argument list, and only then overwrite
destination slots. This preserves parallel-copy behavior, including loop back
edges and scalar permutations. Every mutable call argument denotes a distinct
live symbolic origin. A static origin relation does not prove that independently
supplied pointer/length regions are physically separate or owned by the caller.

Full parameter names, types, results, effects and any `return_loans` field remain
in the original projection interfaces. This particular current source has no
returned loans or resource-valued operation results. The profile explicitly
rejects those unsupported interfaces instead of silently discarding them.

## Complete shared operation domain

The finite object owner supports the 26 operation kinds used by this source.
Relative to the loop owner it adds `bool.and`, `bool.or`, `select`, `buffer.len`,
`buffer.fill_range`, `buffer.store.u64.le`, `compare.ge` and `compare.le`.
It also handles the real `usize -> u64` and `u64 -> u32` wrapping casts.

Loads and stores retain their own descriptor checks before deriving addresses.
A word access checks `offset <= extent` and then `extent - offset >= 8`, avoiding
an overflowing addition. A range fill first checks offset, then count against
the remaining extent; an empty valid range skips address derivation and access.
Writes require a mutable descriptor. Previous effects survive a later trap.
Checked shifts retain the original unsigned 64-bit count check; count 64 or
greater traps. `select` preserves the ordered true and false values and their
full scalar width. These are emitter implementation boundaries, not an ISA
proof or a physical pointer-validity guarantee.

## Call budget and the one self SCC

Internal calls pass the slot pointer in RDI, result pointer in RSI and the
already-debited active-path budget in RDX. The existing prologue checks the
remaining depth and `frame + 16` stack allowance before stack probing or user
memory effects, then saves the remainder at `[RBP-16]`. An internal call reloads
that saved remainder. It never replenishes the budget at a module boundary.
Sibling calls reuse their parent's remainder; the budget is not total execution
fuel.

The fixed source has one recursive SCC, exactly `f45`, and one direct self call
at block 10, operation 5, immediately returned. Source preparation checks that
full relation. The native owner admits a self edge only for the exact `f45`
identifier in `compiler_core_helpers` with the original two-mutbuf/two-u64
interface. All inter-function cycles still fail the retained call-graph check.
The original invalid-target scan and all other graph checks remain present.

That self edge is emitted as an ordinary call with the callee prologue and
budget debit. It is not changed into a tail jump. Exhausted depth or active
stack still traps. Local block edges allocate no new frame, do not debit or
refill RDX and do not establish loop termination. General recursive modules
and unbounded execution are outside this profile.

## Explicit public compiler entry

Only the public root has the exact `readbuf, mutbuf, mutbuf -> u32` interface and
read/write/trap mask 14. Its separately named 18-byte wrapper initializes the
original `(6 MiB << 9) | 256` budget once and calls the actual root body. Its
internal symbol namespace, public name prefix, packet magic, ELF marker and
256-byte descriptor are distinct from every retained profile.

The OS entry remains `ud2`; it is not the pointer/slot ABI. Linking checks the
actual objects, typed import/export names, relocations, wrapper bytes and final
descriptor. The result pointer is a caller-owned logical slot; the `u32` value
is normalized before storage. Neither the marker nor a manifest establishes
compiler correctness, ownership, cold qualification or loaded-code safety.

The component interface keeps the existing 1 MiB object input/output bounds,
8 MiB link representation bound and 16 MiB link workspace. Normal component
observations retain full source-to-Core-to-wire-to-flat producer receipts and
the complete frontend packet -> object -> linker data flow. The final linked
ELF is inspected as bytes; it is not executed or installed by this profile.
