# Explicit AArch64 scalar register plans

The hosted `aarch64-direct` backend accepts a separate
`hepta.hia.agent.aarch64-machine-plan.v2` document for the Linux AArch64 ELF
target. The portable, verified Core remains the semantic input. A plan selects
physical registers and layout; it cannot supply omitted integer modes,
ownership changes, releases, effects, or other program semantics.

The canonical capability registry publishes the schemas, target, scalar types,
register set, and caller options. Existing Agent/MCP language discovery returns
this registry; each selected service reports its own admitted machine-plan
schemas. See [HIA_LANGUAGE_REGISTRY.md](HIA_LANGUAGE_REGISTRY.md).

## Plan fields

Version 2 has the six version 1 fields and a required `value_registers` map:

| Field | Required value |
| --- | --- |
| `schema` | `hepta.hia.agent.aarch64-machine-plan.v2` |
| `target` | `aarch64-unknown-linux-gnu` |
| `core_sha256` | SHA-256 of the verified canonical Core |
| `function_order` | Complete permutation of Core function names |
| `block_order` | Complete block permutation for every function |
| `function_alignment` | A supported explicit alignment from the registry |
| `value_registers` | Function name → value ID → `x19` through `x28` |

An empty assignment map is valid. Values absent from the map keep the existing
stack representation. The plan is copied and validated before lowering, so
later mutation of the caller's input cannot change an admitted plan.

For an already verified `checked` Core that contains `add_one` and its scalar
value `a`, this selects one register while retaining the Core's declared order:

```python
from hepta.hia_machine_plan_aarch64 import REGISTER_SCHEMA, TARGET
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct

functions = checked.as_dict()["functions"]
plan = {
    "schema": REGISTER_SCHEMA,
    "target": TARGET,
    "core_sha256": checked.sha256,
    "function_order": [fn["name"] for fn in functions],
    "block_order": {
        fn["name"]: [block["id"] for block in fn["blocks"]]
        for fn in functions
    },
    "function_alignment": 16,
    "value_registers": {"add_one": {"a": "x19"}},
}
image = emit_program_aarch64_direct(checked, machine_plan=plan)
```

The same document is accepted by the hosted SDK `machine_plan` option and the
hosted CLI `--machine-plan` option. Native installed CLI support is reported
separately in the registry. Mach-O, Android, and x86 plans retain their own
target and schema contracts.

## Assignment and lifetime rules

Only signed and unsigned 8-, 16-, 32-, and 64-bit integers, `isize`, `usize`, and
`bool` can occupy these registers. Resource handles, loans, composite values,
and `unit` are excluded. Register allocation is explicit: the backend performs
no allocation search and does not infer assignments from Agent context.

Each verified block has an inclusive interval for every scalar value. Block
parameters begin at position zero. An instruction's inputs and outputs are
live at that instruction, including an otherwise unused output's write.
Terminator inputs include every outgoing edge argument. Two intervals using
the same register must be disjoint. A register can be reused after the previous
value's last use, or in another block after the existing staged edge transfer.

The lowerer saves each assigned callee-saved register in a distinct frame slot
after its existing value, edge, call, and result areas, and restores it on each
normal return. The original 16-byte stack alignment and frame bounds remain in
force. Values can remain live across HIA calls and external runtime calls.
Traps retain the original non-returning abort behavior. The register plan does
not change overflow checks or resource effects.

Version 1 continues to describe layout only and rejects `value_registers`.
Omitting a plan and using a version 1 plan preserve their existing object bytes.
The emitted artifact binds the canonical Core, canonical plan, object, text,
layout, implementation source identity, and lifetime witness. Rewriting a plan
without re-emitting the matching object is rejected.

## Execution qualification

`tools/qualify_hia_aarch64_register_plan.py` compares 10 saved-register encoding
cases against Clang's independent assembler and executes 13 finite observations:
loop edge transfer, a caller value live across an HIA call, ten scalar arguments
including stack arguments, all ten callee-saved registers, stack restoration,
integer wrapping, and a scalar live across allocation and explicit owner drop.
The HIA object producer is forbidden from importing an alternative machine-code
backend or launching an external compiler during emission.

```sh
python -B tools/qualify_hia_aarch64_register_plan.py \
  --execution qemu --clang clang --linker ld.lld \
  --qemu qemu-aarch64 --output /absolute/new/evidence-directory
```

On an actual Linux AArch64 host, select `--execution native`. That mode refuses
other host architectures and invokes the final ELF directly. The native
platform workflow runs this gate after its complete original AArch64 and Core
v9 word-memory domains, preserving their existing checks. Reports distinguish
emulation, native runner execution, formal refinement, and installed release
qualification. These finite execution checks do not by themselves establish
a whole-backend proof or device installation and recovery.
