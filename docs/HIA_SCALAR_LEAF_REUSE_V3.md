# Explicit scalar leaf register reuse v3

This hosted direct-byte producer adds an opt-in plan for the existing pure u8
leaf scope. The caller assigns every SSA value, every constant/instruction form,
and every destructive operand decision. It does not search for a register plan
or select a different product backend. The HIA-written v1/v2 native producers
keep their existing interfaces; this v3 implementation is the hosted producer.

## Plan and ABI

The new plan schema is `hepta.hia.scalar-leaf-plan.v3`; the producer profile is
`hepta.hia.pure-u8-sysv-leaf.x86_64.v3`. All fields below are required:

```python
from hepta.hia_program import verify_program
from hepta.hia_scalar_leaf import (
    PLAN_SCHEMA_V3, PROFILE_V3, build_verified_scalar_leaf,
)

checked = verify_program(original_core)
plan = {
    "schema": PLAN_SCHEMA_V3,
    "profile": PROFILE_V3,
    "core_sha256": checked.sha256,
    "abi_registers": {"parameter": "rdi", "result": "rax"},
    "value_registers": {
        "x": "rdi", "factor": "r9", "product": "rax",
        "one": "r8", "answer": "rax",
    },
    "constant_forms": {"factor": "materialize64", "one": "embedded_only"},
    "operation_forms": {"product": "register", "answer": "rhs_simm8"},
    "operand_reuse": {"product": "copy_lhs", "answer": "reuse_dying_lhs"},
}
report = build_verified_scalar_leaf(checked, new_output_path,
    machine_plan=plan, query_directory=new_query_directory)
```

This example requires the actual SSA sequence `factor=3`, `product=x*factor`,
`one=1`, `answer=product+one`, all with u8 wrapping semantics. The canonical Core
digest binds the plan to that input. The output path and query directory must be
new. Building proves and publishes bytes; it does not load or execute them.

`abi_registers` must be exactly the shown SysV pair. The register inventory for
SSA values is `r8`, `r9`, `rdx`, `rdi`, `rax`. A value assigned to the parameter's
incoming register needs no entry copy; a result assigned to RAX needs no return
copy. These are deterministic consequences of the explicit binding.

## Destructive lifetime rule

Every nonconstant operation explicitly chooses one of two forms:

| Form | Required condition | Emission |
| --- | --- | --- |
| `copy_lhs` | Output register differs from LHS register; all live intervals remain disjoint | Copy the LHS, then execute the selected operation |
| `reuse_dying_lhs` | Output register equals LHS register and the LHS's last use is this operation | Execute the selected operation in that register |

The only permitted equal lifetime endpoint is the dying LHS and this operation's
own output. Reusing only a dying RHS is rejected because the LHS copy would
overwrite it before the operation reads it. If both operands name the same SSA
value, reuse is allowed at its final use: both reads precede the destructive
write. A later use or a return extends the old value's lifetime and rejects the
alias. Constants and embedded-only constants retain complete conservative SSA
register assignments; their lifetimes are not silently removed.

The v2 constant forms and operation forms retain their exact limits. In
particular, multiplication still uses the original register IMUL; no immediate
IMUL or LEA rewrite was added. Immediate forms require the same exact u8 RHS
literal and supported action as v2. Callee-saved registers remain unavailable.

The final `AND RAX,255; RET` is retained. Intermediate wrapping and bitwise
operations represent their low eight bits; the final full RAX is the normalized
u8 result even when the caller supplies arbitrary input high bits.

## Independent byte validation

v3 emits the explicit instruction policy
`hia.safe-core.pure-u8-scalar-leaf.abi-reuse.v1` and validates under
`hia.safe-core.pure-u8-scalar-leaf.abi-reuse.supplied-elf.x86_64.v1`. It retains the
existing closed zero-import leaf ELF layout. The independent checker adds RDI
to the permitted caller-clobbered destinations only under this new policy.
No decoder opcode or instruction execution semantics changed.

The five original supplied-byte obligations are solved freshly for the exact
object and final image. The checker does not import or rerun the producer, infer
that a plan must be correct, or treat a prior v1/v2 receipt as a new proof. A v3
instruction sequence that lies wholly inside an older instruction subset can
still be checked freshly under that subset; this is byte validation, not receipt
inheritance. Instructions that write RDI require the new policy.

v1/v2 plans preserve their original inclusive lifetime checks, register sets,
machine bytes and instruction policies. The final-byte checker remains a trusted
Python/Z3 model of the declared finite scope; this change does not establish
whole-language or complete hardware-ISA soundness.

## Functional gates and separate timing protocol

The following existing nonempty, no-skip supervisor runs the old and new leaf
modules together on Linux x86-64 with GNU ld and pinned Z3 4.15.4:

```bash
HEPTA_HIA_LEAF_REUSE_EVIDENCE=/new/outside/source/native-evidence \
python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_scalar_leaf \
  tests.test_hia_scalar_leaf_immediates \
  tests.test_hia_scalar_leaf_reuse
```

The v3 actual cases cover all eight admitted operations, all five value registers,
same-input binary operations, each admitted immediate action, identity returns
and a materialized constant LHS. Every positive case obtains a fresh supplied-byte
proof and checks four high-bit patterns × all 256 low-byte inputs through the same
sealed loaded mapping. Negative admission cases are not loaded.

The new performance experiment is registered independently in
`benchmarks/hia_scalar_abi_reuse/PROTOCOL.json`. It compares the exact old v2 plan,
the explicit v3 plan, Rust and GCC C++ over 31 rounds and 124 frozen samples. The
primary statistic is the per-round v3/v2 time ratio; original eight-arm source
and evidence are unchanged. The shared timing helpers and the new runner are
both hashed into registration and checked again in the measurement child.

```bash
python -B tools/qualify_hia_scalar_abi_reuse_timing.py run \
  --source-root /absolute/Hepta --output /new/outside/source/timing-evidence \
  --cc gcc --cxx g++ --rustc /absolute/toolchain/bin/rustc --linker ld
```

The external shared comparison is u8→u8: only the low return byte is required of
Rust/C++. HIA additionally promises full-RAX normalization and checks arbitrary
input high bits. Those checks and their final AND remain in every HIA arm.
The experiment measures this finite function and ABI, with full preparation and
measurement costs retained; it does not measure whole-language or NDU benefit.
