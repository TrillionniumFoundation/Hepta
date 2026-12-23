# Explicit native scalar-leaf immediate v2 delivery

This opt-in worker profile binds one primitive-v8 function with one u8 parameter and one u8 result, one straight-line block, at most 64 operations, and no imported calls or foreign buffers. It preserves the original scalar-leaf v1 selection and default worker behavior.

The administrator supplies the separately built native-v2 producer manifest and its exact SHA-256. The delivery selection is `selfhost-scalar-leaf-immediates-v2`; execution additionally requires `selfhost-scalar-leaf-immediates-execution-v2`. A v1 manifest, execution selection, or plan cannot stand in for its v2 counterpart. No Agent request chooses an executable path or changes the operator selection.

## Agent choices and the native author

Use the existing `hia_emit` operation with `codegen.kind=explicit_scalar_leaf`, the plan profile issued by this selected worker, and a complete `hepta.hia.scalar-leaf-plan.v2` value. The plan binds the admitted Core SHA and explicitly assigns every SSA value to r8, r9, or rdx. It also assigns every constant a `materialize64` or `embedded_only` form, and every operation a `register`, `rhs_simm8`, or `rhs_simm32` form. The host does not infer any missing choice.

The existing HIALFV02 HIA producer validates register lifetimes, constant uses and immediate widths, then writes the actual x86-64 ET_REL instruction and ELF bytes. The fixed linker creates the shared ELF. The independent supplied-byte checker consumes that exact Core, object and final image under `hia.safe-core.pure-u8-scalar-leaf.immediate-alu.supplied-elf.x86_64.v1`. Producer identity and successful compilation are not correctness proofs.

## Proof and execution boundaries

The existing context objective and checked-release requirements remain in force. Changed Core requires baseline-to-candidate behavioral equivalence. Final-byte refinement requires the exact retained object, final image and explicit v2 instruction policy. UNKNOWN, unsupported inputs, incomplete obligations or an expired original deadline cannot establish that claim or authorize adoption.

Each evaluation and future slot lease runs in the existing disposable execution child. That same child rechecks the supplied bytes using a fresh independent semantic proof before loading. It creates a sealed descriptor, inspects the complete loaded RX mapping and bytes before and after invocation, and observes complete RAX results for all original high-bit ABI probes. Retained proof or execution receipts cannot skip the fresh proof, loading checks, deadline or cleanup of a future invocation. Old leases and rollback retain their existing semantics.

This is a bounded u8/x86-64 SysV profile. It does not prove the whole compiler, general memory safety, arbitrary assembly, another target ABI, or the absence of defects in the solver, Python correspondence, loader, kernel or hardware. Selection of this profile is not a performance claim. The separate benchmark's hosted leaf path does not qualify this native producer or its MCP execution path.

## Public token and artifact boundaries

The catalog adds exactly three spellings while preserving every existing
request shape and v1 choice. Generated branches repeat the first two fields:
the proof method appears in three `hia_verify` branches, delivery appears in
three `hia_emit` branches, and execution appears once each in evaluation and
adoption. Unknown spellings and values from the other field remain rejected.

| Value | Public result or retained artifact | Admission |
| --- | --- | --- |
| `selfhost-scalar-leaf-immediates-v2` | `hia_emit.result.selfhost_delivery_profile`; backend profile and build/producer evidence | Exact closed delivery enum and selected native v2 producer. |
| `selfhost-scalar-leaf-immediates-execution-v2` | `hia_evaluate.result.selfhost_execution_profile`, `hia_adopt.result.selfhost_execution_profile`; lease result and execution evidence | Exact closed execution enum plus the v2 delivery/manifest pair. |
| `independent_selfhost_scalar_leaf_immediates_validation` | `hia_verify.result.checks[].checker.method`; discovered validation profile and retained proof evidence | Exact closed proof-method enum; the production consumer still checks the source, subject and conclusion. |
| `hia.agent.selfhost-pure-u8-scalar-leaf-immediates-shared.x86_64.v2` | Validation profile's `independent_native_refinement.profile`; retained proof's `service_profile` | Exact proof consumer equality. It is not a replacement for the public check's issued `profile` or `validator` reference. |
| `hia.safe-core.pure-u8-scalar-leaf.immediate-alu.supplied-elf.x86_64.v1` | Validation profile's `artifact_profile` and retained supplied-byte proof | Exact independent-checker input profile. |
| `hia.safe-core.pure-u8-scalar-leaf.immediate-alu.v1` | Build, input subject and supplied-byte proof `scalar_instruction_profile` | Exact immediate-instruction policy, separate from the v1 policy. |
| `hepta.hia.scalar-leaf-plan.v2` and `hepta.hia.pure-u8-sysv-leaf.x86_64.v2` | Discovered plan schema and the plan artifact sent to `hia_emit` | The selected v2 plan schema and actual native frame admission. |

`hia_describe` returns content-addressed profile/artifact references.
`hia_read` carries their bounded serialized content. The rich backend, plan,
producer and proof-service profile strings live in that content, rather than
new top-level catalog fields. The public proof check retains its issued
validation-profile reference in both `profile` and `validator`, and all
statuses retain exact subject, checker identity, assumptions and open
obligations. An UNKNOWN or unsupported wire response is observable but cannot
satisfy a required proof.

The separately closed retained schemas are
`hepta.hia.native-scalar-leaf-producer.v2`,
`hepta.hia.agent.scalar-leaf-immediates-producer.v2`,
`hepta.hia.native-scalar-leaf-emission.v2`,
`hepta.hia.native-scalar-leaf-immediates-shared-build.v2`,
`hepta.hia.agent.selfhost-leaf-immediates-build.v2`,
`hepta.hia.agent.selfhost-scalar-leaf-immediates-execution-subject.v2`,
`hepta.hia.agent.selfhost-scalar-leaf-immediates-execution-inputs.v2`, and
`hepta.hia.agent.selfhost-scalar-leaf-immediates-execution-observation.v1`.
Their existing exact consumers check the plan, retained object/final bytes,
installation, source identity and observation. They are transported through
artifact references or the fixed child channel, not accepted as a new public
caller authority.

`hia_slot_status` and `hia_rollback` keep the existing profile-neutral
generation/artifact fields. A slot snapshot remains non-authorizing.
`acquire_slot`, `invoke_lease` and `release_slot` are existing service APIs,
not additional MCP tools. Every v2 lease invocation routes the exact retained
v2 execution subject through the same fresh-proof execution owner; its result
and retained execution receipt carry the exact v2 execution profile. A schema
acceptance test is not an execution or adoption qualification.
