# Explicit x86-64 public scalar-leaf module machine plan (candidate)

The standalone opt-in plan schema
`hepta.hia.agent.x86_64.scalar-leaf-module-plan.v1`
and object profile
`hepta.hia.program.x86_64-scalar-leaf-module-hosted.v1`
are separate from the original generic direct machine plans v1–v5 and from the
existing one-u8-input/one-u8-result scalar-leaf producer. The ordinary direct
backend, old plan acceptance, old object bytes and Agent/Runtime execution
authority are unchanged. This profile is intentionally not advertised as an
installed MCP producer.

The model or agent explicitly authors a bounded physical instruction list for
every public leaf, bound to the same exact canonical Core SHA256. The encoder
does not allocate registers, search plans, rewrite Core or choose an instruction
form implicitly. The direct object contains no general SysV wrapper calling a
second stack-frame body. Every public symbol enters its own register-only code.
For the unchanged `tests/fixtures/hia_host_region/scalars.hepta`, the plan is:

```json
{
  "schema": "hepta.hia.agent.x86_64.scalar-leaf-module-plan.v1",
  "profile": "hepta.hia.program.x86_64-scalar-leaf-module-hosted.v1",
  "core_sha256": "be4acc7c336402aa2fa4727178ce5981adcedc870e95530bf64e3fa4f5ed83ee",
  "functions": {
    "hia_region_fold": [
      {"op":"lea64","dst":"rax","base":"rdi","index":"rsi"},
      {"op":"ret"}
    ],
    "hia_region_byte": [
      {"op":"lea32","dst":"rax","base":"rdi","index":"rsi"},
      {"op":"zext8","dst":"rax","src":"rax"},
      {"op":"ret"}
    ]
  }
}
```

The API is `hepta.hia_x64_scalar_leaf_module_plan.build_verified_x64_leaf_module_object`.
Pass the immutable verified Core, exact plan and a new destination within an
ordinary existing parent. It creates only one ELF64 ET_REL object. All code
bytes and lengths are emitted directly; no LLVM, compiler, assembler or linker
is required for object production. The explicit unverified emission API never
publishes. The verified builder publishes only after a successful independent
supplied-object validation with a bounded deadline and exact source and solver
identities. Source/metadata/proof mismatch, inability to prove, or an existing
output path cannot produce publication success.

The admitted Core is primitive v8 with one to eight independent public
functions. Each is effect-free, has a single straight-line block, up to six
u8/u32/u64/usize arguments and one such result, at most 64 unsigned constant,
wrapping add/sub/mul or wrapping unsigned cast operations. No private functions,
calls, imports, resources, conditionals, checked arithmetic/casts, memory ABI,
branches, native helper owners or preselected execution providers are admitted.
The explicit machine list is at most 64 instructions per entry, using only
caller-clobbered rax/rcx/rdx/rsi/rdi/r8/r9/r10/r11. Reviewed encodings are:

- `mov32/64`, `add32/64`, `sub32/64`, `mul32/64` (register forms).
- `imm32/64` with an exact unsigned immediate.
- `lea32/64` base + index, scale one, no displacement. This is integer
  address arithmetic, not a memory read.
- `zext8` (MOVZX into a 32-bit destination, which zero-extends complete RAX
  when RAX is the destination).
- One final `ret`, no other control transfer or explicit memory/stack access.

The independent validator imports no emitter or plan author. It binds the
entire supplied ELF section/string/symbol metadata, exact contiguous public
symbol ranges, all text and padding, and no relocations/imports. It independently
decodes every byte, models the closed register forms, and separately derives
the Core bit-vector result. For each public entry it retains a SAT caller-stack
alignment/nonwrapping precondition and UNSAT counterexample obligations for
integer callee-saved state/pre-return SP preservation and complete RAX equal
to the zero-extended Core result for every logical input and arbitrary high
entry register bits. Terminal RET is admitted structurally with a valid
caller-provided return-address word. Z3 4.15.4 and the identified independent
Python checker and Core admission are part of the trust base.

The fixture's actual two functions have 5 and 7 bytes (12-byte complete text),
respectively. The second function deliberately zero-extends its entire result
register, rather than relying on the C ABI's low-byte result convention.
Requiring one extra normalization instruction may cost time relative to a
compiler that returns only the low byte. The candidate tests verify the
unchanged previous default/v5 object digests, every supplied leaf check and
adversarial metadata/byte/plan refusals, and 8,290 actual full-RAX, dirty-high-
argument, callee-save and stack-pointer observations under a separate SysV
caller. Those tests are finite native evidence, not authority.

The result is an object-only research candidate. The separate object validation
does not prove the encoder correct for all programs; it proves the specified
integer behavior of each supplied byte image within the model. It does not
verify a final linked or loaded mapping, whole ABI, ISA, interrupts/faults,
performance, platform process safety, or grant evaluation/adoption/rollback/
execution/deployment capability. Native HIA ownership of this new encoder and
validator, linked/load custody and production integration remain future gates.


### Explicit Agent Worker access

An administrator can select the exact hosted x86-64 module plan profile with
`--hosted-x64-scalar-leaf-module-plan-profile hepta.hia.program.x86_64-scalar-leaf-module-hosted.v1`.
An Agent discovers the selected plan schema and backend through `hia_describe`,
freezes `hepta.hia.agent.compile-only-workload.v1` with an exported entry and an
artifact-byte/Core-admission objective (no baseline), imports exact primitive-v8
Core, and obtains one Core-admission verification receipt. It then uploads the
explicit plan artifact and uses `hia_emit` with `output_kind=object`,
`codegen.kind=explicit_x64_scalar_leaf_module_plan`, the issued plan profile,
and the plan artifact reference. No v1–v5 plan is reinterpreted. The service
publishes neither native/build artifacts nor success if any public entry is
refuted or unknown. The result binds the exact Core, context, plan reference and
canonical plan hash, actual object, original complete SMT obligations, and
selected source identities. Same-key restart replay checks those retained
bytes, queries, installed checker and solver identity without re-emitting or
re-solving. This is a hosted Worker-only object profile, not a Runtime MCP,
native HIA encoder owner, installed release or execution qualification.
