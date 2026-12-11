# Explicit pure-u8 scalar instruction choices, version 2

This optional plan extends the [version 1 leaf API](HIA_SCALAR_LEAF_V1.md).
Its Core scope is unchanged: one pure `u8` parameter/result, one block, at most
64 operations, no calls, branches, memory or effects. Its entry still accepts
an arbitrary 64-bit RDI word, and its final 64-bit `AND RAX,255` guarantees the
entire return register equals the zero-extended `u8` result under the model.
The extra promise is stronger than observing only the low byte of a narrow C
return. This extension does not weaken that promise to improve a benchmark.

## Complete choices supplied by the caller

The v1 four-field plan and its bytes are preserved. A v2 plan adds exactly two
required maps: `constant_forms` for every constant output, and `operation_forms`
for every other operation output. For the same `answer = 3 * x + 1` Core and
SSA names used in the v1 example:

```python
from hepta.hia_program import verify_program
from hepta.hia_scalar_leaf import PLAN_SCHEMA_V2, PROFILE_V2, emit_scalar_leaf

checked = verify_program(core_document)
plan = {
    "schema": PLAN_SCHEMA_V2,
    "profile": PROFILE_V2,
    "core_sha256": checked.sha256,
    "value_registers": {
        "x": "r8", "factor": "r9", "product": "rdx",
        "one": "r8", "answer": "r9",
    },
    "constant_forms": {"factor": "materialize64", "one": "embedded_only"},
    "operation_forms": {"product": "register", "answer": "rhs_simm8"},
}
image = emit_scalar_leaf(checked, machine_plan=plan)
```

| Choice | Exact behavior |
| --- | --- |
| Constant `materialize64` | Emit the original 64-bit immediate MOV. |
| Constant `embedded_only` | Omit its MOV; every actual use must be the right operand of an explicitly selected immediate operation. |
| Operation `register` | Emit the original register form, including the original left-value copy. |
| Operation `rhs_simm8` | Copy the left value, then emit the existing 64-bit opcode 83 form with the exact constant. Only literals 0–127 fit this unsigned Core scope. |
| Operation `rhs_simm32` | Copy the left value, then emit the existing 64-bit opcode 81 form with the exact constant. This scope admits literals 0–255. It keeps imm32 even when imm8 would fit. |

Immediate choices apply only to `int.add.wrap`, `int.sub.wrap`, `bit.and`,
`bit.or` and `bit.xor`, whose original right SSA operand must be an actual
`const`. There is no operand commuting, constant propagation, strength
reduction, implicit form selection or profitability search. Multiplication and
bitwise NOT retain their register forms. A materialized constant may also have
an immediate use, if the caller explicitly selects both. An unused constant
may be explicitly omitted because it has no effects.

An embedded constant cannot be returned, used as a left operand, or used by a
register operation. All original SSA values, including embedded constants,
still require a complete `r8`/`r9`/`rdx` assignment and pass the same conservative
inclusive lifetime checks. This change does not introduce a new allocator or
relax interference. Unknown fields, incomplete maps, unsupported choices and
inexact literal encodings fail closed; there is no fallback.

## Explicit independent consumer policy

The emitter returns
`ScalarLeafMachine.scalar_instruction_profile` equal to
`hia.safe-core.pure-u8-scalar-leaf.immediate-alu.v1` for a v2 plan. The consumer
does not read or trust the producer plan:

```python
from hepta.hia_safe_core import LEAF_IMMEDIATE_POLICY, validate_safe_core_artifact
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT

validation = validate_safe_core_artifact(
    checked, image.object_bytes, final_bytes,
    artifact_layout=LEAF_LAYOUT,
    scalar_instruction_profile=LEAF_IMMEDIATE_POLICY,
)
```

Its separate report profile is
`hia.safe-core.pure-u8-scalar-leaf.immediate-alu.supplied-elf.x86_64.v1`.
The explicit instruction policy is also recorded in the proof subject. Every
body immediate must decode to a typed `(action, destination, literal)` triple:
one of add/sub/and/or/xor, an admitted caller-clobbered destination and an exact
literal from 0 through 255. CMP, negative immediates and other body instructions
remain outside this policy. No encoder, decoder or symbolic ISA semantics are
added; the existing 64-bit immediate ALU model is reused.

The old instruction policy remains the default and rejects body immediates.
The new policy requires the explicit leaf ELF layout and scalar Core profile;
it cannot enable these forms in the ordinary wrapper/abort profile. It may
validate equivalent supplied bytes without invoking this producer. The complete
RAX result, all five original SMT obligations and their timeout limits remain.
Only fresh successful checks of actual final bytes produce a proof receipt.

The strict single-function, zero-import/zero-relocation ELF binder and actual
sealed loaded-byte binder are unchanged. After a successful semantic check,
the caller uses the existing `artifact_layout=LEAF_LAYOUT` when checking the
live mapping. That check does not consume a plan or grant semantic authority.
It still checks the full sealed file, exact entry, kernel mapping identity,
all live executable bytes and repeated observations.

`build_verified_scalar_leaf` forwards the selected policy to the fresh check.
V2 builds return `hepta.hia.scalar-leaf-build.v2` with the producer profile and
instruction policy; v1 receipt fields remain unchanged. Neither helper loads
nor executes the result. The scope remains hosted Linux x86-64, with conditional
SMT model validation; the Python checker and complete hardware ISA are not
kernel proved. No MCP/default/selfhost producer selects this plan automatically.

## Qualification and performance boundaries

`tests.test_hia_scalar_leaf_immediates` covers exact encoding choices, typed
rejection controls, fresh actual-byte SMT checks and sealed native observations.
The original leaf and canonical tests remain required. No earlier v1 proof
qualifies this new policy, and static byte savings do not establish a speedup.
This slice leaves register copies and IMUL in place. LEA/SIB fusion, IMUL with
an immediate, narrow writes, shifts and general optimization are separate work.
