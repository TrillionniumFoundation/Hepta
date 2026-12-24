# Explicit hosted ARM64 scalar modules (object-only)

The separately selected `macos-arm64-scalar-module-object-hosted` and
`android-arm64-scalar-module-object-hosted` routes do not widen the original
single-function hosted ARM64 scalar profiles or the administrator-selected
MCP scalar producer.

They accept an exact primitive-v8 Core module containing one to eight public,
independent effect-free leaves. Each has one block, at most six parameters,
one result and at most 64 operations. Values are u8/u32/u64/usize with 64-bit
unsigned usize under the target's LP64 ABI. Operations are const, wrapping
add/sub/mul and wrapping unsigned casts only. Private functions, calls,
resources, control edges, checked casts, imports, relocations, native helper
selection and external linkage remain refused.

For example, the unchanged source fixture `tests/fixtures/hia_host_region/scalars.hepta`
can produce one combined object per target:

```sh
hia build tests/fixtures/hia_host_region/scalars.hepta --backend macos-arm64-scalar-module-object-hosted --target arm64-apple-macos13 --kind object -o mac-module.o
hia build tests/fixtures/hia_host_region/scalars.hepta --backend android-arm64-scalar-module-object-hosted --target aarch64-linux-android --kind object -o android-module.o
```

Each object contains all actual function symbols in one complete text section.
The independent supplied-byte binder checks ELF or Mach-O structure, exact
public names and nonoverlapping aligned ranges partitioning all text with no
unbound bytes, imports or relocations. The emitter retains the whole object
and structure binding, and uses the existing create-only publication custody.

The separate explicit `hepta.hia_arm64_scalar_module_validation.validate_arm64_scalar_module_object`
API takes canonical primitive Core bytes and the actual combined object. It
checks the full object identity and derives every entry range independently
before applying the existing independent A64 integer/stack instruction model.
One shared deadline and retained-query cap cover the SAT caller precondition
and four UNSAT refinement counterexample obligations per entry. The
module verifier models unsigned wrapping casts independently. A missing,
inconclusive or refuted obligation cannot yield module success.

This is a finite hosted object-only profile, not a module linker for general
interfunction calls, a cross-target native compiler, a whole-ABI/ISA proof, a loaded/final
image check, device execution, Android application delivery, deployment,
or permission to execute/adopt a candidate. Independently verified object
semantics are separate from the producer's structure-only receipt.

## Explicit Agent Worker object-only selection

The hosted Worker candidate has its own administrator flag, not an alias of
`--hosted-scalar-object-profile`:

- `--hosted-scalar-module-object-profile hepta.hia.program.macos-arm64-scalar-module-object-hosted.v1`
- `--hosted-scalar-module-object-profile hepta.hia.program.android-arm64-scalar-module-object-hosted.v1`

No tool argument selects a target or a producer. These selections are exclusive
with all other producer, native helper, owner, old proof and execution
selections, including ambient native manifests. The Worker installation digest
binds the chosen profile and actual installed source. This is an Agent service
and Worker stdio route; external Runtime provider deployment and native MCP
transport must be paired and qualified separately.

The same twelve tool input schemas are retained; the new result selection is
a separate closed alternative, preserving the complete previous result schema
as its else branch. The new backend advertises up to eight public leaves, one
block per function, no runtime imports, no plans and no execution authority.
Discover via `hia_describe`, capture Core or assembly, freeze a
`hepta.hia.agent.compile-only-workload.v1` workload naming one public function
and an artifact-bytes objective requiring exactly `core_admission`, with no
baseline or net-benefit claim. All exported functions are emitted and checked,
not only the named entry. The issued Core candidate binds the context and the
selected module profile; arbitrary input bytes cannot impersonate a candidate.

`hia_verify` returns only Core admission under the separate
`hosted_scalar_module_object_profile` marker (no base program or old ARM64
machine-refinement claim). `hia_emit` produces one canonical object and,
**before any Agent build-object/native/receipt publication**, runs the
independent supplied-byte all-entry validation under the original context and
native build deadline, at most 15 seconds for the solver/checker. Both the
target/format and the new result field
`hosted_scalar_module_object_validation_profile =
hepta.hia.arm64-scalar-module-supplied-object-semantics.v1` identify the
completed validation gate. The original report with all per-entry solver
queries, outcomes, binding, claims and assumptions is retained inside the build
receipt. Refutation, unknown, budget exhaustion, or missing/mismatched evidence
cannot yield a successful emit. Replay checks those same retained original
bytes and report, without emitting or solving again. The report is a finite
supplied-object refinement check, not a global safety proof, whole ABI proof,
loaded-image correspondence, process isolation claim, or target execution.
Evaluation, adoption, rollback, slot observation/invocation, shared linkage and
legacy ARM refinement are explicitly unavailable.
