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
