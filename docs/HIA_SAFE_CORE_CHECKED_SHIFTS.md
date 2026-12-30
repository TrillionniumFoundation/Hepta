# Explicit unsigned checked-shift final-image validation

This is a separately selected, bounded extension of the independent Safe Core
model. It connects existing primitive Core shift semantics to the actual
supplied object and final shared ELF bytes. It introduces no new Core opcode,
does not relax the default Safe Core profiles, and does not authorize execution
or adoption from a serialized receipt.

## Entry points and closed scope

| Entry | Explicit selection |
| --- | --- |
| `hepta.hia_safe_core.validate_safe_core_artifact` | `profile_version=2`, `artifact_layout="hia.unsigned-checked-shift.elf.v1"` |
| `hepta.hia_optimization.build_optimized_direct` | `kind="shared"`, `machine_validation="safe-core-checked-shifts"` |
| `tools/check_hia_safe_core.py` | `--profile-version 2 --artifact-layout hia.unsigned-checked-shift.elf.v1` |
| `hepta.hia_safe_core_discovery.checked_shift_validation_description` | Source-bound description only; it does not run a proof |

The Core input must be an explicit primitive v8 or v9 program containing exactly
one unsigned/bool function and one scalar return. That function must also be
exactly the public scalar entry, whether the source uses inferred exports or an
explicit export table; an explicit empty table is rejected. Its CFG must be
acyclic. It must contain at least one `int.shl.checked` or `int.shr.checked`
operation.
Allowed integer types are `u8`, `u16`, `u32`, `u64` and 64-bit `usize`.
The remaining operations are the existing scalar Safe Core operations, including
unsigned checked casts, comparisons and simultaneous typed CFG edges.

The existing limits remain: 16 blocks, 64 Core operations, six ABI argument
words, 65,536 machine-text bytes, 16,384 stack bytes, 65,536 total symbolic
machine steps, 4,096 machine paths and 1,024 Core paths. Borrowed ranges are
limited to zero for this selection. Calls, resources, signed values, recursive
or looping control flow, multiple returns, floating point and SIMD remain
outside this domain. Unsupported inputs fail; no alternative profile is chosen.

The ordinary profile-version enumeration remains exactly 1, 2 and 3. Selecting
version 2 alone does not admit checked shifts or CL-shift instructions. The new
artifact-layout selection is required. Existing scalar-call and word-memory
profiles keep their original opcode and decoder domains.

## Core semantics

Let `w` be the integer type width, `a` its normalized unsigned input and `k` the
complete normalized unsigned shift count. The independent Core model first
checks `k < w`. A failing check aborts before the shift result or any later Core
operation is observed. It does not apply a machine count mask before this check.

For a valid count, left shift returns `(a * 2**k) mod 2**w`; right shift returns
`a // 2**k`. Discarded high bits from a left shift do not cause an additional
overflow trap. The current Core interpreter labels an invalid count as an
`overflow` trap. The existing native ABI observes nonreturning `abort`, and does
not promise preservation of distinct HIA trap codes. The source and machine
models retain this distinction in the scope and claims.

Every abort outcome is guarded by the path still live before that operation.
Consequently a later trap cannot replace an earlier count failure, and an
operation on an untaken CFG edge is not executed. The existing structural
optimization proof independently retains its full first-trap obligations.

## Independent machine semantics

The decoder newly admits only register forms `REX.W D3 /4` and `REX.W D3 /5`
under the explicit shift selection. It checks every byte, including unreachable
code, and requires branch targets to be exact instruction boundaries. It does
not infer a width, guard or provenance from the emitter.

For these 64-bit instructions the count is the low six bits of CL. Both RCX and
the old destination are read before any write, including a destination that
aliases RCX. A masked count of zero preserves the destination, CF and ZF.
For nonzero counts, CF is the last bit shifted out and ZF reflects the result.
The primary reference is Intel's
[Software Developer's Manual, Volume 2B, revision 093](https://cdrdv2-public.intel.com/929354/253667-093-sdm-vol-2b.pdf),
SAL/SAR/SHL/SHR, pages 4-603 through 4-606 (PDF pages 610 through 613).
Its encoding, operation and flags sections specify the admitted 64-bit register
forms, six-bit count mask and unchanged flags for a zero count. The separate
[instruction preview](https://intel.github.io/SDM/instruction/SAL-SAR-SHL-SHR.html)
is a convenience link; the complete manual is the reference for this model.

Only CF and ZF are observable through this decoder's closed conditional-branch
and SETcc condition set. Consumers of OF, SF, PF or other unmodeled flags remain
rejected, including after a shift and in dead bytes. This avoids inventing values
for undefined flags. Narrow, memory, rotate, SAR and other D3 forms are refused.

The machine model intentionally allows the hardware mask to wrap a count such
as 64 to zero. It does not assume that a preceding native guard exists. The
final all-input refinement query must establish that the supplied machine
bytes nevertheless abort wherever the complete Core count is invalid. Removing
the guard, weakening `>= width` to `> width`, using a 64-bit guard for `u8`, or
reversing SHL and SHR produces a counterexample rather than a proof.

## Five unchanged obligations and build binding

The existing exact obligation inventory is retained:

1. The caller contract is nonvacuous.
2. Every modeled machine memory access is in bounds.
3. SysV stack alignment and preserved registers are maintained.
4. Every admitted input reaches a terminal model outcome.
5. Core and final-image return/abort observations and caller bytes agree.

These obligations quantify over all admitted scalar inputs and ABI state in
the bounded independent model. Exact object/final bytes, relocations, entry,
Core identity, checker source and pinned Z3 identity remain bound. A timeout,
unknown result, incomplete obligation list or changed checker grants no positive
claims. The ordinary shared validation deadline and budgets remain unchanged.

The optimized direct builder first performs a fresh ordinary `verified` Core
equivalence check, emits and links privately, then runs this independently
selected final-image model. It checks the exact shift scope, claims, limits,
five obligations and artifact identities before publication. It rechecks the
compiler/checker/linker identities and final bytes through the existing atomic
publication path. `prefix_verified`, unknown and timeout results cannot replace
the ordinary Core proof.

## Validation boundaries

Tests compare the Core model with the actual current interpreter at all integer
width boundaries; compare the CL model with a repeated single-bit oracle,
including RCX aliases and zero-count flag preservation; and validate actual
direct x64 shared ELF at both v8 and v9. They also refute paired object/final
mutations, exercise typed branches, and require the fresh optimized-build route
to reject malformed or relabeled machine results. Mutated images are never
loaded. Explicit native witnesses use only valid counts of the test's exact
validated artifact.

This is translation validation in trusted Python Core/x86/ELF models using the
identified SMT solver. It is not a Lean proof of those implementations or of the
complete hardware ISA. It adds no recursive-native, whole-language, concurrency,
signal, timing or side-channel theorem. Existing caller/loader assumptions and
the separate authorization requirements remain in force. A passing test suite,
a structural equivalence receipt and this final-image validation each retain
their distinct scope.
