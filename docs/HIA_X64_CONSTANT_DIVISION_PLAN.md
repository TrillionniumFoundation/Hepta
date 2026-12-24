# Explicit x64 unsigned constant-division machine plan

This opt-in API is a separate profile, not an expansion of the original v1-v5
plans, current scalar-leaf-module selector, ordinary Agent/Runtime route,
compiler optimizer, or installed release.

The admitted Core is exactly a v8 primitive one-export one-block function
with u64 argument/result, original trap effect, a const u64 divisor of at
least two, original int.div.checked, and the complete returned quotient.
The source remains standard Core; no new opcode or generic division
optimizer is introduced. The explicit immutable JSON plan supplies schema,
Core digest, function, divisor, nonzero unsigned magic and shift 0..63.
The agent chooses these values. The producer never searches or rewrites
the plan. It encodes a 21-byte unverified register-only SysV candidate into
an exact ELF64 ET_REL object without relocations.

The independent verifier only receives actual supplied canonical Core and
complete object bytes. It binds the exact ELF header, section/symbol names
and sizes, complete exported text, decodes the actual magic/shift and fixed
closed MOVABS/MUL/MOV/SHR/RET sequence, and checks three SMT obligations:
nonempty original uint64 domain, full product/result bounds, and equality
of full actual RAX to the original checked quotient on all uint64 values.
A nonzero source constant removes the original division trap in this
bounded shape; any unsupported source/encoding or SAT/unknown outcome
refuses publication. The actual proof precedes create-only object output,
with checker/solver/source custody before/after and existing atomic
publication helper. No loaded image or arbitrary caller stack/machine
context is proved. This is not whole ISA/ABI safety.

The tests include five divisors (2,3,5,10,16), actual wrong magic and shift
SAT witnesses, five malformed encoded object controls, mismatched/zero/one
divisor and invalid plan, existing/symlink paths. For each admitted divisor,
actual separately linked shared object text is compared to the exact
original emitted text using the loaded function pointer and 4,109
integer inputs are executed against independent integer division (20,545
total). That finite target execution is test-only; the build API returns
verified_object_published_not_executed. No runtime default activation.
