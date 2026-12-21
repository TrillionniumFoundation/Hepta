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

## Direct machine output

build_optimized_direct(base, candidate, output, ...) and the Core API alias build_optimized_core_direct re-admit frozen inputs, require fresh equivalence and pass the exact candidate to the existing direct x86-64 emitter. This route supports x86_64-unknown-linux-gnu object or shared output. Objects use no external compiler or assembler. Shared output uses the selected linker.

Publication binds both Core inputs, optimization report, emitted object, final artifact, target, backend implementation and linker identity. Source, solver and tool identity are rechecked before and after publication. Output must be a new path. A failed required check publishes no artifact.

Default machine_validation="none" checks Core equivalence and exact build bindings while leaving backend refinement open. Optional machine_validation="safe-core" requires shared output and the existing independent unsigned, acyclic, single-function final-ELF model. Unsupported profiles fail that requested build. Exact final bytes and candidate Core must match the independent result. v9 uses the existing v3 Safe Core semantics profile.

Neither mode loads or executes the result, or grants deployment authority.

## Agent integration and trust

The existing structural-equivalence fallback may select this profile. The proof contract consumes the actual profile selection and preserves its scope. Returned-loan optimization, word-memory optimization, termination, machine refinement and whole-language soundness remain explicit unproved boundaries.

The trusted base includes Core admission, the symbolic encoder, pinned solver and bindings, Python execution, hashing/publication and any separately selected machine model. Direct emission removes an external compiler invocation; it is not a theorem that the emitter, ABI, loader or hardware is correct.

## Functional checks

tests/test_hia_optimization_scalar_cfg.py covers v8/v9 rewrites, signedness, overflow/traps, simultaneous loop edges, all-callee checking, distinct resource admission and unsupported scalar recursion, direct object/shared bindings and optional independent final-image validation. This suite's native execution uses small pure arithmetic examples.

tests/test_hia_optimization_scalar_agent.py exercises real Agent storage, proof consumption and assumptions for modern scalar programs, calls and loops. Returned-loan interface tests keep the scalar/resource profiles separate; the resource suite additionally exercises actual loans and word memory.

These tests support the enumerated behavior. They are not whole-language safety, universal performance or cross-platform execution proofs.
