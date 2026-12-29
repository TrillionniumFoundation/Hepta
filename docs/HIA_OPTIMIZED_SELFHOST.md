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
