# Explicit HIA-owned scalar leaf Agent profile

This opt-in profile exposes the native HIA scalar leaf producer through the existing eleven Agent tools. The administrator selects delivery `selfhost-scalar-leaf-v1` with the native leaf producer manifest and its exact SHA256. The manifest schema is `hepta.hia.native-scalar-leaf-producer.v1`. A compiler-object or canonical body/wrapper manifest is not interchangeable with it.

The separate execution selection `selfhost-scalar-leaf-execution-v1` requires that leaf delivery selection. Delivery alone does not enable evaluation, adoption or lease calls. The Agent cannot choose either selector, an executable, manifest path or pin.

## Admitted programs and plans

The Agent delivery admits one explicit primitive-v8 function, one pure u8 parameter and u8 result, one straight-line block, and at most 64 const, wrapping add/sub/mul or bitwise operations. Every SSA value receives an explicit r8, r9 or rdx assignment. Inclusive lifetimes must not overlap in the same register. The HIA producer independently checks the serialized frame, references, resource limits and interference before writing instructions or ELF bytes. No plan search, immediate forms or implicit register allocation is performed.

Read `plan_schema` from discovery, retain the complete plan through `hia_artifact`, and bind `core_sha256` to the candidate's actual admitted Core digest. The plan format is:

```json
{
  "schema": "hepta.hia.scalar-leaf-plan.v1",
  "profile": "hepta.hia.pure-u8-sysv-leaf.x86_64.v1",
  "core_sha256": "<actual candidate Core SHA256>",
  "value_registers": {"x": "r8"}
}
```

For an identity function whose sole SSA name is x, this is the complete mapping. A program with more definitions must map every actual definition; never reuse this example's names or digest without reading the admitted candidate.

Call `hia_emit` with `output_kind: "shared"` and:

```json
{
  "kind": "explicit_scalar_leaf",
  "plan_profile": "<complete discovered plan profile reference>",
  "plan": "<complete issued plan artifact reference>"
}
```

These placeholders are not issued references. Use the complete real objects returned by discovery/artifact tools and validate the request against the retained catalog.

## What emission and proof establish

The pinned HIA executable produces the actual ET_REL object. The host owns Core admission and serialization, file custody and process limits. A separately identified GNU ld links the zero-import object. Publication requires a fresh independent proof of the supplied complete object and final ELF under `hia.safe-core.pure-u8-scalar-leaf.elf.x86_64.v1`. The old canonical body/wrapper layout is rejected here.

After emission, request `lowering_refinement` for the exact `native_artifact` subject and original build receipt. Its checker method is `independent_selfhost_scalar_leaf_validation`. Complete byte re-emission is a different check. There is no pre-emission semantic proof merely from supplying a register plan.

The retained subject binds Core, plan hash, object, final bytes, producer/source/cold pins, installation, context and build evidence. A later execution repeats proof in its own disposable process, binds the sealed image and all live RX bytes, and observes complete RAX with four high-word argument patterns. A retained delivery or verification receipt alone is never a loading permit.

## Lifecycle and cost

With the separate execution selection, emit both baseline and candidate using explicit plans, verify the frozen acceptance claims, evaluate the entire frozen workload, then conditionally adopt against the expected slot generation/epoch. Old leases retain their old artifact through rollback; new leases use the current generation and prove afresh. Durable request ownership and unknown-result reconciliation remain unchanged.

All admission, generation, linking, proof, loading, measurement and cleanup consume the original budgets. Missing model/discovery costs remain null. Strict net-benefit adoption still requires complete costs and expected future invocation counts. An unchanged artifact-size result is not a runtime speedup or economic benefit.

This profile does not establish whole-language or checker soundness, a security sandbox, absolute safety, a full HIA worker, broader platforms, or production activation.
