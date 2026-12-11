# Explicit pure-u8 scalar leaf, version 1

`hepta.hia_scalar_leaf.emit_scalar_leaf` is an opt-in hosted producer. It accepts
one primitive Core function with one `u8` parameter, one `u8` result, no effects,
one block and a `ret` terminator. At most 64 operations are admitted:
`const`, `int.add.wrap`, `int.sub.wrap`, `int.mul.wrap`, `bit.and`, `bit.or`,
`bit.xor` and `bit.not`. Every intermediate is also `u8`.

The caller supplies a complete plan. No register allocator, profitability
search or automatic rewrite chooses the plan. For example, a Core function
implementing `answer = 3 * x + 1` can use:

```python
from hepta.hia_program import verify_program
from hepta.hia_scalar_leaf import (
    PLAN_SCHEMA, PROFILE, emit_scalar_leaf, build_verified_scalar_leaf,
)

checked = verify_program(core_document)
plan = {
    "schema": PLAN_SCHEMA,
    "profile": PROFILE,
    "core_sha256": checked.sha256,
    "value_registers": {
        "x": "r8", "factor": "r9", "product": "rdx",
        "one": "r8", "answer": "r9",
    },
}
image = emit_scalar_leaf(checked, machine_plan=plan)
report = build_verified_scalar_leaf(
    checked, "new-output.so", machine_plan=plan,
    query_directory="new-query-directory",
)
```

`core_document` must define exactly those SSA values; their actual lifetimes
are checked. Inputs and outputs at the same operation interfere. Dead writes
also occupy their definition point. The only assignable registers are `r8`,
`r9` and `rdx`; incomplete, overlapping or unknown assignments are rejected.

## Representation and emitted bytes

The external entry uses SysV AMD64 `RDI` for the input word and `RAX` for the
result. Intermediate registers represent their low eight bits. The admitted
wrapping and bitwise operations preserve that representation. Exactly one
final 64-bit `AND RAX,255` canonicalizes the entire result before `RET`.
The independent proof retains arbitrary high input bits and compares all of
`RAX`; it does not silently reduce the observation to `AL`.

The generated function has no wrapper, frame, spills, explicit stack or caller
memory accesses, calls, imports or relocations. It uses only already decoded
64-bit MOV/IMUL/ALU instructions and RET. It does not add LEA/SIB, narrow-ALU or
MOVZX-register support to the independent machine model.

The emitter returns ELF object bytes without invoking an assembler. The build
helper invokes GNU ld only for shared linkage, with no libc or CRT input. It
keeps the build deadline across preparation, linkage, proof and publication.
It publishes only after a fresh successful check of those exact final bytes.
Neither function loads or invokes native code.

## Separate proof and loaded-byte layout

The independent consumer is selected explicitly:

```python
from hepta.hia_safe_core import validate_safe_core_artifact
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT

validation = validate_safe_core_artifact(
    checked, image.object_bytes, final_bytes, artifact_layout=LEAF_LAYOUT,
)
```

Its report profile is
`hia.safe-core.pure-u8-scalar-leaf.supplied-elf.x86_64.v1`.
Its static binder requires one function covering all text, exact object/final
text equality, zero relocations/imports, the actual PT_DYNAMIC table, matching
dynamic symbol/string/hash pointers, a unique RX mapping, W^X, effective
RELRO coverage and no dependency, startup, TLS or IFUNC authority. It consumes
actual ELF bytes, not a producer symbol map. The old wrapper/abort layout and
its checks remain the default and do not accept the leaf layout.

The existing independent Core model, byte decoder/executor and pinned Z3
4.15.4 check all five declared obligations. A fresh proof can accept equivalent
noncanonical leaf bytes without invoking this producer. Unsupported layouts,
instructions and solver unknown/timeout results do not issue a successful
proof. These are conditional SMT model results, not Lean-kernel proofs of the
Python checker, full hardware ISA, arbitrary host, concurrency or side channels.

After successful semantic validation, a caller retaining its owned sealed
descriptor and dlopen reference can pass the same `artifact_layout=LEAF_LAYOUT`
to `bind_loaded_safe_core_artifact`. That separately checks the complete sealed
file, exact entry offset, kernel RX mapping identity and every live executable
byte, then repeats the mapping observation. It neither performs semantic proof
nor authorizes execution; later host changes remain outside that observation.

## Deliberate boundaries

This first API is Linux x86-64 LP64 only and hosted by Python. It rejects
selected native backend controllers rather than ignoring an operator's
selection. It does not extend the selfhost compiler, v1–v4 machine-plan schemas,
default producer, MCP catalog, evaluation or adoption route. Calls, branches,
loops, other widths, signed arithmetic, casts, checked operations, shifts,
division, floats and resource operations remain outside this leaf profile.

The regression module `tests.test_hia_scalar_leaf` exercises actual ELF linkage,
all-input model checks, all 256 u8 inputs with dirty high ABI bits, sealed loaded
bytes, the old canonical layout, independent noncanonical bytes and static
rejection controls. This document makes no timing or Rust/C++ superiority claim.

The separate [v2 immediate-choice plan](HIA_SCALAR_LEAF_IMMEDIATES_V2.md) is
explicitly opt-in and retains this v1 plan, instruction policy and default behavior.
