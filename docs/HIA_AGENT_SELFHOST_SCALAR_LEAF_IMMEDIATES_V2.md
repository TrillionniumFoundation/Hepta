# Explicit Agent scalar leaf immediate-v2 profile

This separate worker profile exposes the existing HIA-owned immediate-v2 producer. It is disabled unless an administrator selects the exact producer manifest and its SHA256 together with `selfhost-scalar-leaf-immediates-v2`. Tool requests cannot select an executable, manifest path or a new instruction policy. The generic spelling `selfhost-scalar-leaf-v2` is unsupported.

## Operator selection

Use the existing worker options with the separately built v2 manifest:

```
--selfhost-compiler-manifest /absolute/path/to/v2-manifest.json
--expected-selfhost-compiler-sha256 <exact-manifest-sha256>
--selfhost-delivery-profile selfhost-scalar-leaf-immediates-v2
```

Execution additionally requires the exact paired option:

```
--selfhost-execution-profile selfhost-scalar-leaf-immediates-execution-v2
```

Delivery without that execution selection does not enable evaluate, adoption or later lease invocation. A v1 manifest or execution selection cannot be combined with this delivery profile. Existing v1 selections remain separate.

## Finite language and plan

The profile requires explicit primitive `hepta.hia.program.v8` Core: one straight-line function with one u8 parameter and one u8 result, at most 64 supported constant, wrapping arithmetic and bitwise operations, and no imported calls, explicit stack or caller memory access. The target is Linux x86-64 SysV. This does not enable arbitrary assembly, other ABIs or other operating systems.

Read `plan_schema` from discovery. The whole explicit plan has exactly:

- `schema`: `hepta.hia.scalar-leaf-plan.v2`.
- `profile`: `hepta.hia.pure-u8-sysv-leaf.x86_64.v2`.
- `core_sha256`: the exact admitted Core digest.
- `value_registers`: every SSA definition, explicitly assigned r8, r9 or rdx.
- `constant_forms`: every constant assigned `materialize64` or `embedded_only`.
- `operation_forms`: every nonconstant assigned `register`, `rhs_simm8` or `rhs_simm32`.

The HIA producer admits register lifetimes, embedded uses and immediate widths. Python transports choices and does not infer profitable forms. Values 128 and 255 cannot use a sign-extended positive simm8 form; the explicit simm32 form is required when embedding them. Signed-byte forms may encode 127. Multiplication and unsupported operation/form combinations remain rejected by native admission.

## Byte and proof custody

The pinned HIA-native producer emits the actual relocatable object. The existing GNU ld shared builder creates the final ELF under the original bounded operation budget. Before publication, the independent checker receives the exact Core, object and linked bytes and the explicit policy `hia.safe-core.pure-u8-scalar-leaf.immediate-alu.v1`. Its supplied-ELF proof profile and raw subject differ from v1. Retained v1 proof receipts cannot be relabeled as v2.

When separately selected for execution, every disposable child rechecks the same captured inputs and performs a fresh proof before load. The existing sealed-image and complete RX observer then binds those exact bytes to that proof's policy and subject. Calls observe complete RAX, including dirty argument high bits, under the unchanged workload and child deadlines. Each future lease repeats the fresh proof/load checks; a retained receipt is not permission to skip them.

## Qualification boundary

This source candidate is an explicit opt-in implementation, not a deployment or completed whole-worker self-hosting claim. A changed worker source/catalog needs its own exact source pins, matching cold-build receipt, original native Agent/MCP lifecycle tests and installed consumer qualification. Previous v1 or baseline-v2 evidence does not qualify this changed source. The Python checker/model, pinned solver, GNU linker, loader, kernel and hardware assumptions remain; no absolute safety, cross-platform execution or real-task net benefit is claimed.
