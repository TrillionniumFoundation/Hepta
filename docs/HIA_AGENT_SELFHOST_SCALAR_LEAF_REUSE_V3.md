# Explicit HIA-owned ABI/reuse leaf Agent profile

The administrator selects delivery `selfhost-scalar-leaf-reuse-v3` with a native
v3 producer manifest and its exact SHA256. Its manifest schema is
`hepta.hia.native-scalar-leaf-producer.v3`. The separate execution selector is
`selfhost-scalar-leaf-reuse-execution-v3`; it requires the matching delivery.
Delivery alone enables emission and independent verification. It does not
enable evaluation, adoption or lease calls. Agent requests cannot select an
executable, manifest path, pin, delivery profile or execution profile.

The previous v1 and v2 plans and producer manifests remain separate. The new
route uses the existing Agent tools and the existing `explicit_scalar_leaf`
codegen request. Read the actual issued catalog and selected discovery
resources rather than assuming a tool count or reusing old profile references.

## Complete plans

The admitted program has one explicit primitive-v8 function, one pure u8
parameter and u8 result, one straight-line block, and at most 64 const,
wrapping add/sub/mul or bitwise operations. Every SSA definition has an explicit
register assignment from `r8`, `r9`, `rdx`, `rdi` and `rax`. The public SysV
parameter and result registers are explicitly `rdi` and `rax`.

Every constant has a `materialize64` or `embedded_only` form. Every nonconstant
operation has a `register`, `rhs_simm8` or `rhs_simm32` form and a `copy_lhs` or
`reuse_dying_lhs` choice. Immediate forms apply only to add/sub/and/or/xor with
an actual RHS constant. The admitted unsigned literal ranges are 0..127 for
`rhs_simm8` and 0..255 for `rhs_simm32`.

The HIA producer independently checks frame fields, limits, the exact ABI,
definition references, every embedded use and all register lifetime overlaps.
`reuse_dying_lhs` requires the destination to equal the LHS register and the
current operation to be the LHS's actual final use. A later use or return keeps
the LHS live. RHS-only reuse is refused. These checks run in the selected HIA
executable before it writes the object; the host does not allocate registers or
repair the plan. The resulting function always masks the complete RAX result
to u8 immediately before returning.

Read `plan_schema` and retain the complete plan through `hia_artifact`. Bind
`core_sha256` to the actual admitted candidate. For an identity function whose
only SSA name is `x`, this is the entire plan shape:

```json
{
  "schema": "hepta.hia.scalar-leaf-plan.v3",
  "profile": "hepta.hia.pure-u8-sysv-leaf.x86_64.v3",
  "core_sha256": "<actual admitted Core SHA256>",
  "value_registers": {"x": "rdi"},
  "constant_forms": {},
  "operation_forms": {},
  "operand_reuse": {},
  "abi_registers": {"parameter": "rdi", "result": "rax"}
}
```

Use the candidate's actual names and issued digest. A function with more
definitions must map every definition and every applicable form/reuse choice.
Call `hia_emit` with `output_kind: "shared"` and this codegen shape:

```json
{
  "kind": "explicit_scalar_leaf",
  "plan_profile": "<complete discovered plan profile reference>",
  "plan": "<complete issued plan artifact reference>"
}
```

The placeholders above are explanatory. Actual requests use the complete
reference objects returned by discovery and artifact tools.

## Actual bytes, proof and execution

The pinned HIA executable emits the actual ET_REL object. The host retains
Core admission, representation serialization, source/file custody and process
limits. A separately identified GNU ld links the zero-import shared object.
Publication requires a fresh independent supplied-byte proof with both
`hia.safe-core.pure-u8-scalar-leaf.elf.x86_64.v1` layout and
`hia.safe-core.pure-u8-scalar-leaf.abi-reuse.v1` instruction policy.

After emission, request `lowering_refinement` for the exact `native_artifact`
and original build receipt. The checker method is
`independent_selfhost_scalar_leaf_reuse_validation`; its artifact profile is
`hia.safe-core.pure-u8-scalar-leaf.abi-reuse.supplied-elf.x86_64.v1`.
The retained proof binds the policy, original Core, plan digest, actual object,
final image, producer/source/cold pins, installation and context. A v1 proof
cannot be consumed as a v3 proof. Re-emitting matching bytes remains a separate
encoding check and does not replace independent semantic validation.

With the separate execution selection, both baseline and candidate must retain
their own immutable execution subjects. Each disposable child proves its
supplied object and final bytes afresh before loading, then observes the sealed
image and complete live RX mapping before and after calls. Results use complete
64-bit RAX, including four argument high-word patterns. Retained proof data
never authorizes a later load or skips that later child's proof.

Evaluate the whole frozen workload, then conditionally adopt against the exact
slot generation and epoch. Existing leases retain their own artifact through
rollback; subsequent leases use the current generation and prove again.
Unknown interrupted requests retain their original identity and budget fence.

All admission, emission, linking, proof, loading, measurement and cleanup stay
inside the original budgets. Missing model and discovery costs remain null.
Strict net-benefit adoption still requires the complete cost ledger. A smaller
artifact alone establishes neither a runtime speedup nor a positive economic
benefit. This finite profile does not prove whole-language/checker soundness,
absolute safety, a complete self-hosted worker, universal platform support or
production activation.
