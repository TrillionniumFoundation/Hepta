# Primitive v8/v9 scalar CFG optimization

The explicit profile hia.optimization.scalar-cfg.v8-v9.v1 extends the compositional optimizer to admitted primitive v8/v9 scalar programs. It does not qualify returned loans, resource-bearing values or v9 word-memory operations. Those use the separate [modern resource relation](HIA_V89_COMPOSITIONAL_OPTIMIZATION.md); the existing primitive v1-v7 resource profile and LLVM build entry also remain separate.

## Actual admission

Both inputs first pass verify_program. The new profile checks the actual bodies:

- Inputs must be explicit primitive v8 or v9 Core with matching schemas. Composite lowering is outside this profile.
- Function parameters, results, block parameters and local outputs must be signed or unsigned 8/16/32/64-bit integers, isize, usize, bool or unit.
- Every returned-loan slot must be null. The admitted effect set is empty or contains only trap.
- Operations must be modeled scalar operations or direct calls. Terminators are return, jump, branch or trap.
- Every callee body must be present and the call graph must be acyclic. Obligations are ordered from callees to callers.
- Signatures, CFG edges, block parameters and ordered call sites remain identical between the two inputs.

This is semantic admission, not a schema whitelist. The dispatcher can select the separate modern resource relation when actual resource state is present. A valid Core program outside every declared profile produces unknown. Core rejection produces rejected. Neither result authorizes an optimized build.

## What is checked

The independent bit-vector encoder models declared-width wrapping arithmetic, checked overflow, signedness, casts, comparisons, Boolean operations, division and shift conditions. For each scalar segment it asks whether any input can produce a different first trap or observed value. Verification requires every query to be UNSAT with pinned Z3 4.15.4.

Observed values are call arguments, return values and simultaneous argument tuples sent across CFG edges. Every callee body is checked before its callers. Corresponding scalar call outputs are shared symbolic values. A callee change cannot be hidden by checking only its caller.

Loops use structural block correspondence and equality of edge transfers. The checker does not unroll loops, assume a bounded input subset or claim termination. VM instruction budgets, runtime cost, wall time and native stack exhaustion are outside Core behavioral equivalence.

The result records the profile, both actual admissions, scalar type inventory, call graph, callee order, obligations, exact Core digests, checker source identity and loaded solver identity. optimization_profiles() returns detached machine-readable descriptions. Descriptors and retained reports grant no authority.

## Explicit installed CLI and SDK

The installed hosted CLI and public Core SDK expose the same existing structural checker. Select one profile from `optimization_entrypoints()["profiles"]`; these are the three existing `optimization_profiles()` declarations. Selection restricts the relation admitted from the actual bodies. It cannot admit a program, choose a different model or turn `unknown` into `verified`.

```sh
hia verify-optimization before.core.json --candidate after.core.json \
  --profile hia.optimization.scalar-cfg.v8-v9.v1
```

```python
from hepta.hia_core_api import verify_core_optimization

result = verify_core_optimization(
    before_bytes,
    after_bytes,
    profile="hia.optimization.scalar-cfg.v8-v9.v1",
)
```

The SDK requires an explicit profile. The CLI reads standalone Core JSON through the existing bounded, no-follow reader and optionally accepts the exact versioned policy with `--policy`. A verified result exits zero; rejected, unknown and timeout results exit nonzero. Different schemas, a selected profile inconsistent with the admitted bodies, missing or wrong solver identity, unsupported recursive scalar calls and exhausted limits do not produce proof.

This action is hosted. An already selected native CLI keeps its own original grammar and never falls back here. The hosted action rejects native-helper selection at entry, after reads and before result publication; it does not claim an atomic environment lock.

Ordinary Agent `hia_verify` already uses modern structural verification through its behavior-equivalence fallback, and the research CLI already has `verify-optimization`. Those routes remain unchanged. Legacy `validate_translation`, `verify-translation` and the finite cost-search action continue to use their separate v1-v7 scope. No new MCP tool or execution permission is introduced.

An actual verification report binds the requested profile, independently admitted profile, structured/canonical input digests, canonical programs, checker and solver identities, and complete obligations. The existing `base_input_sha256` and `candidate_input_sha256` fields keep `VerifiedProgram.input_sha256` semantics: they do not hash incidental JSON whitespace. Retained reports do not replace fresh verification.

## Direct machine output

build_optimized_direct(base, candidate, output, ...) and the Core API alias build_optimized_core_direct re-admit frozen inputs, require fresh equivalence and pass the exact candidate to the existing direct x86-64 emitter. This route supports x86_64-unknown-linux-gnu object or shared output. Objects use no external compiler or assembler. Shared output uses the selected linker.

Publication binds both Core inputs, optimization report, emitted object, final artifact, target, backend implementation and linker identity. Source, solver and tool identity are rechecked before and after publication. Output must be a new path. A failed required check publishes no artifact. The optional `required_profile` argument restricts the fresh Core check before emission; `machine_validation` independently selects the final-image check and never widens its machine domain.

Default machine_validation="none" checks Core equivalence and exact build bindings while leaving backend refinement open. Optional machine_validation="safe-core" requires shared output and the existing independent unsigned, acyclic, single-function final-ELF model. Unsupported profiles fail that requested build. Exact final bytes and candidate Core must match the independent result. v9 uses the existing v3 Safe Core semantics profile.

The separate machine_validation="safe-core-scalar-calls" selection requires a final shared ELF and the existing hia.scalar-calls.elf.v1 supplied-byte model. It admits only explicit primitive v8/v9, one exported entry, two to four reachable straight-line unsigned/bool functions, one scalar result per function, and an acyclic call graph. Its original limits, including 64 source operations, 32 call sites and 128 expanded calls, remain. Both Core versions use that call model's explicit profile version 2. Signed functions, branching or looping callees, resource interfaces, recursive calls and broader function inventories fail the requested build.

This call selection binds the exact candidate, original emitted object, final ELF, entry and full function inventory to all five original model obligations. A different profile, incomplete result, missing or unknown obligation, source drift or expired total build deadline prevents publication. The old none and safe-core selections retain their existing meanings and never silently choose the call model.

The explicit `machine_validation="safe-core-word64-calls"` selection requires a final shared ELF and the existing supplied-byte borrowed-word64 call model. It admits two to four reachable explicit primitive v9 unsigned/bool functions, straight-line acyclic calls and one unchanged borrowed range. The caller supplies `foreign_buffer_exports=((entry_name, maximum_bytes),)` as an exact immutable tuple; the builder infers neither the entry nor its maximum extent. The `none`, `safe-core`, `safe-core-scalar-calls` and `safe-core-checked-shifts` selections require an empty foreign-range manifest.

This selection binds the exact candidate, original emitted object, final ELF, entry, extent and function inventory to the independent model and all its declared obligations. A mismatched range, unsupported subject, incomplete result or expired total build deadline prevents publication. Structural resource equivalence alone does not select this final-image model.

The explicit `machine_validation="safe-core-checked-shifts"` selection requires a final shared ELF and the independent `hia.unsigned-checked-shift.elf.v1` model. It admits one primitive v8/v9 unsigned/bool scalar function with an acyclic CFG and at least one checked left or right shift. The full typed count is checked before shifting; left-shift high bits truncate to the result width. The independently decoded 64-bit CL instruction uses its hardware count mask, so the complete final-image relation must prove the native guard rather than assume it. Calls, loops, resources, signed shifts and borrowed ranges are rejected. This selection retains all five model obligations and requires the ordinary fresh `verified` Core proof. A `prefix_verified` receipt does not satisfy that requirement. See [the checked-shift contract](HIA_SAFE_CORE_CHECKED_SHIFTS.md).

The builder and live discovery share one closed selection declaration. `optimized_direct_build_profile()`, the language registry, CLI capabilities and the Agent language resource expose the same modes and output kinds. The two call descriptions reuse `scalar_call_validation_description()` and `borrowed_word64_call_validation_description()` respectively; the checked-shift selection uses `checked_shift_validation_description()`. Each description includes its exact source identities, limits and obligations. The generated reference keeps this finite machine scope separate from the wider structural CFG/resource profiles. The old `safe-core` builder passes no foreign-range manifest, so its discoverable API scope remains scalar even though the underlying checker has a separate borrowed-range profile.

No build selection loads or executes the result, or grants deployment authority. Its native_execution_qualified and loaded_bytes_bound claims remain false. The separate existing validate_loaded_scalar_call_artifact entry and the Agent's explicit scalar-call-loaded-execution-v1 profile perform fresh supplied-byte checks and bind actual sealed mappings/RX bytes around calls; a build receipt does not replace those checks. See [the loaded scalar-call contract](HIA_SCALAR_CALLS_LOADED_V1.md).

## Agent integration and trust

The existing structural-equivalence fallback may select this profile. The proof contract consumes the actual profile selection and preserves its scope. Returned-loan optimization, word-memory optimization, termination, machine refinement and whole-language soundness remain explicit unproved boundaries.

The trusted base includes Core admission, the symbolic encoder, pinned solver and bindings, Python execution, hashing/publication and any separately selected machine model. Direct emission removes an external compiler invocation; it is not a theorem that the emitter, ABI, loader or hardware is correct.

## Functional checks

tests/test_hia_optimization_scalar_cfg.py covers v8/v9 rewrites, signedness, overflow/traps, simultaneous loop edges, all-callee checking, distinct resource admission and unsupported scalar recursion, direct object/shared bindings and optional independent single-function or scalar-call final-image validation. The call selection also uses actual original object/final bytes, the existing sealed live observer before/after benign calls, and controls for wrong profiles, modified final bytes, incomplete obligations and the unchanged absolute deadline. This suite's native execution uses small pure arithmetic examples.

tests/test_hia_optimization_scalar_agent.py exercises real Agent storage, proof consumption and assumptions for modern scalar programs, calls and loops. Returned-loan interface tests keep the scalar/resource profiles separate; the resource suite additionally exercises actual loans and word memory.

These tests support the enumerated behavior. They are not whole-language safety, universal performance or cross-platform execution proofs.
