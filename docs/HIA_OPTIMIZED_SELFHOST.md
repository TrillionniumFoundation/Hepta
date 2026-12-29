# Verified candidate builds with the HIA compiler

An Agent can propose an explicit primitive Core rewrite using its workload
context. The caller supplies the original and candidate plus an independently
selected [compiler manifest and pin](HIA_PROGRAM_SELFHOST_BUILD.md). The
following API takes verified programs or Core documents. For assembly input,
pass the result of `hepta.hia_agent_assembly.assemble_program` for each side.

```python
from hepta.hia_core_api import build_optimized_core_selfhost

receipt = build_optimized_core_selfhost(
    original, candidate, output,
    manifest=compiler_manifest, manifest_sha256=reviewed_pin,
    kind="object", timeout_seconds=60,
)
```

| Explicit kind | Eligible input | Result |
| --- | --- | --- |
| `object` | Primitive v8/v9 in the intersection of the [equivalence profiles](HIA_V89_COMPOSITIONAL_OPTIMIZATION.md) and the selfhost scalar export ABI | ET_REL from the pinned HIA compiler. The proof concerns Core. The receipt binds the exact emitted object. |
| `shared` | Primitive v8, one straight-line pure u8 to u8 function in the independent checker subset | GNU ld links the HIA object. The checker separately models the actual object and final ELF, including the ABI wrapper. Each proof obligation must pass. |

Both paths use Linux x86-64. An unproved change, timeout, unsupported profile
or changed source pin stops publication. The caller must choose the kind.
No request silently switches to the hosted machine emitter or to a weaker
proof. Python owns Core admission, SMT orchestration, compiler selection and
local publication. Only the shared path uses a linker.

A single deadline covers both proof stages, building and publication.
The temporary query files are checked against their digests before and
after the final link into the output directory. The returned receipt retains
the digests, not those temporary files. The compiler, checker, solver and
loader assumptions still apply. The API neither executes the emitted program
nor adopts it into a slot. A workload measurement, independent authorization
and rollback state are separate requirements for live selection.

## Replay

Use a clean, matching cold output and the pinned Z3 package. The tests compare
`(x + 1) + 2` with `x + 3` under wrapping u8 semantics, reject `x + 4`, and
separately call the proved shared function on all 256 inputs with zero and
nonzero upper bits. Both v8 and v9 object builds run with the hosted emitter
disabled by a test assertion.

```sh
HEPTA_HIA_SOURCE_BUILD_COLD_REPORT=/absolute/cold.json \
  python3 -B tools/run_hia_unittest_gate.py tests.test_hia_optimized_selfhost
```

## Agent-selected registers and immediates

For a pure single-block Core v8 function from u8 to u8, use
`build_optimized_core_leaf` with a complete plan and the matching HIA leaf
producer. It always checks the linked image. The executable selector belongs
to the caller outside the Agent request. Use a new directory for each producer.

| Plan | HIA producer builder | Explicit choices |
| --- | --- | --- |
| v1 | `tools/build_hia_scalar_leaf_native.py` | Register for every SSA value |
| v2 | `tools/build_hia_scalar_leaf_immediates_native.py` | Registers plus a form for every constant and operation |

This example implements the candidate `(x + 3) mod 256`. Its original uses
two consecutive wrapping additions by 1 and 2. Both inputs use the same
signature, block labels and return interface. The v2 instruction uses a
signed 8-bit immediate. The SSA value `c` still has a lifetime and a register.

```python
from hepta.hia_core_api import build_optimized_core_leaf

plan = {
    "schema": "hepta.hia.scalar-leaf-plan.v2",
    "profile": "hepta.hia.pure-u8-sysv-leaf.x86_64.v2",
    "core_sha256": candidate.sha256,
    "value_registers": {"x": "r8", "c": "r9", "y": "rdx"},
    "constant_forms": {"c": "embedded_only"},
    "operation_forms": {"y": "rhs_simm8"},
}
result = build_optimized_core_leaf(
    original, candidate, output, machine_plan=plan,
    manifest=leaf_v2_manifest, manifest_sha256=reviewed_leaf_pin,
)
```

The version of the plan selects exactly one serialization. The producer,
compiler input frame, measured object, shared image, solver queries and
equivalence proof all belong to this call. Missing forms, conflicting
register assignments, stale Core identities and mismatched producer versions
stop the build. There is no automatic plan search or fallback. This standalone
API does not change the deployed Worker, activate a slot or certify speed.
