# Hosted macOS arm64 scalar object route

This component adds one explicit public Core API to the current source tree:

- Discovery: `hepta.hia_routes.route_inventory()`, backend
  `macos-arm64-scalar-object-hosted`.
- In-memory object: `hepta.hia_arm64_scalar.emit_macos_arm64_scalar_object`.
- New-path publication: `hepta.hia_arm64_scalar.build_macos_arm64_scalar_object`.

The default implementation is hosted Python. The hosted CLI and common Core
API explicitly select backend `macos-arm64-scalar-object-hosted` with target
`arm64-apple-macos13`:

```text
hia build source.core.json --backend macos-arm64-scalar-object-hosted --target arm64-apple-macos13 -o program.o
```

The equivalent API is
`hepta.hia_core_api.build_core(program, output, backend="macos-arm64-scalar-object-hosted", target="arm64-apple-macos13")`.
It accepts only object output, without linker or extra build options. Native
CLI/helper selections are refused before admitting the input. The default x86
route, operator selections, release pins and selfhost compiler retain their
existing contracts. The separately selected installed Agent object/proof route
is described in [HIA_AGENT_ARM64_OBJECT_V1.md](HIA_AGENT_ARM64_OBJECT_V1.md).
This API is not a claim of native execution, selfhosting, semantic
refinement, Android/iOS support or a common installation release.

## Closed input and output contract

The current `verify_program` first rechecks immutable primitive Core. This
route accepts exactly `hepta.hia.program.v8`, one function with one block, at
most six parameters, one scalar result, no effects, and at most 64 operations.
Types are `u8`, `u32`, `u64`. Operations are `const` and unsigned
`int.add.wrap`, `int.sub.wrap`, `int.mul.wrap`. The terminator is
`ret`. Nonempty native helper selections are explicitly rejected; this first
route does not silently disable or reinterpret operator-selected owners.

Arguments occupy x0 through x5. Incoming values, each operation result, and the
returned x0 are normalized to the declared unsigned width. The emitter keeps
a bounded, sixteen-byte-aligned stack frame, saves/restores x29/x30, and does not
write x18 or x19 through x28. Objects have exactly the admitted function export,
no undefined imports, and the explicit target `arm64-apple-macos13`.
The object is generated directly from numeric A64 instruction words and Mach-O
metadata. No LLVM IR, external compiler, assembler or linker generates it.

The API snapshots actual installed Python files before and after emission and
publication. A changed snapshot refuses. This is a file-identity contract;
CPython, its imports and the relationship between loaded Python and source
files remain trusted. It is explicitly not the stronger loaded-source
correspondence implementation from another branch, a proof receipt, or an
execution permit. Publication uses the existing exact-byte, new-path-only
mechanism and checks again before accepting the result.
Publication requires an ordinary canonical parent path. Resolve standard
macOS `/tmp` or `/var` aliases before calling the API; the qualifier does this
for its own fresh evidence directory without changing the producer's guard.

## Source provenance and difference from prior components

The finite seed at
[21e1f87c](https://github.com/TrillionniumFoundation/Hepta/tree/21e1f87c47f5f8675aba8efb1ac80557e3f7779a)
and Darwin observer at
[a699bd03](https://github.com/TrillionniumFoundation/Hepta/tree/a699bd035ec66bb185f4975e9060b19835649ded)
consume the HIAERW02 seed wire and its six-word compiler ABI. They are not this
current Core route.

Numeric encodings and the pure Mach-O writer come from the same repository at
[a4bc3058](https://github.com/TrillionniumFoundation/Hepta/tree/a4bc3058714120355fa18611cf9f041c92edc416),
the actual backend source of the prior three-platform scalar experiment.
The writer's pure body is retained from blob
`5f12545446a98b4e785c7f6ab7222db942bbcb2c`; its old branch-specific
loaded-module registration is not imported or claimed. No copyright/license
notice was removed and no new license grant is asserted. The older full
v1–v9 lowerer and its absent admission/loaded-source framework were not
substituted with stubs. This module has a new, narrower profile and newly
reviewed lowering against the current checker.

## Acceptance gates

Source controls use actual route discovery, current Core admission, direct
object construction, the existing independent Mach-O symbol/shape reader,
parameter and operation boundaries, malformed/out-of-profile refusals,
source-change rejection and exact no-overwrite publication. They do not
execute arm64 instructions or count as native qualification:

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_arm64_scalar
```

Native acceptance is separate and must use the current candidate source bytes.
The same immutable portable Core and logical case files must be built on
Linux x86-64 and macOS arm64. The Mac observer must compare actual linked and
loaded target bytes, capture the complete return register, and check x18,
x19–x29 and aligned/restored SP. Include the complete u8 domain for a unary
fixture, explicit u32/u64 boundary samples, six-register arguments and a
constant zero-argument fixture. The C/assembly observer may use the ordinary
platform compiler and linker; those tools do not generate HIA instructions.
Retain exact inputs, full outputs, source/tool/object/executable hashes and
ordinary bounded command cleanup. No old branch result qualifies this route.

The dedicated `tools/qualify_hia_macos_arm64_scalar.py` freezes eleven Core
programs and 868 logical calls: three intermediate arithmetic results at each
of the three widths, a six-parameter u64 function, and a zero-parameter u64
constant. Its 22 Core/case files are the same on both hosts. All 256 u8 inputs
are checked for each of the three stages; u32/u64 use explicit boundary
samples, not exhaustive domains. The current independent Core interpreter is
also checked against the per-operation modular arithmetic expectations.

The qualifier requires a reviewed relative-path/source-SHA256 map. It checks
that map before and after the run, and separately binds its own observer
sources, compiler, generated harness, object files and final executable. A
caller-supplied manifest by itself is not proof of trusted source provenance.
Linux mode uses the original x86 public builder and ordinary typed C calls;
it does not claim the stronger Mac loaded-byte/register observations. Mac
mode uses the new public hosted route, normal Apple linking, whole object /
linked / pre-call loaded / post-call loaded byte comparisons, and the explicit
assembly ABI observer from `a699bd03`, blob
`206f32fb2f4ed535eb234fd434b6d54a82474395`. The observed integer register set is
x0, x18, x19 through x29, and SP. FP/SIMD registers are not observed, and this
finite observation is not a formal proof of the whole ABI. The observer source body and its
provenance are retained. Native observer CPU is bounded at 10 seconds, stack
at 8 MiB and core dumps at zero; original command budgets are 30 seconds for
linking and 20 seconds for execution. The existing Darwin guardian-backed
capture is retained, including its Python 3.13+ waitid requirement. No
detached-descendant containment or general machine-code safety is asserted.

### Darwin mapping facts in qualification v2

The original v1 observer already used `mach_vm_region` to check that each
whole function lay in a current read/execute, nonwritable region, before and
after the calls. Qualification v2 retains that check and records the additional
Darwin facts needed to describe the mapping precisely. It reads
`VM_REGION_BASIC_INFO_64` and `VM_REGION_EXTENDED_INFO` from the actual running
process for each function in each phase. Both calls must return their complete
SDK-defined structures and the same region extent and current protection.
The whole function must fit in that observed region; a split region is refused.

The basic entry must report `shared == 0` and `inheritance == VM_INHERIT_COPY`.
The parser binds the function address, loaded image base, region address and
size, current and maximum protection, basic shared flag, inheritance and
object offset across the before/after observations. It also requires the
complete original order: each mapping and text observation, all calls, then
each mapping and text observation again. Missing, reordered, duplicate,
legacy-format or changed-region observations refuse qualification.

These are platform-specific observations. The basic entry's shared flag and
copy inheritance do not prove exclusive ownership of physical pages. Darwin's
extended `share_mode` describes backing objects/pages and can change with VM
internals; both actual values and their SDK names are retained separately.
They are not substituted for the basic shared flag or asserted equivalent to
Linux `/proc/self/maps` private mappings. The report therefore uses the
structured `mac_mapping_observation` fields and explicitly leaves physical-page
exclusivity and Linux private-mapping equivalence unproved. Current protection
must be RX; a maximum protection that also permits write is reported, so the
result does not imply that permission can never be changed later. Inheritance
is an observed kernel attribute; this qualification does not perform a fork.

The API fields and constants are defined by Apple's
[vm_region.h](https://github.com/apple-oss-distributions/xnu/blob/main/osfmk/mach/vm_region.h)
and [vm_inherit.h](https://github.com/apple-oss-distributions/xnu/blob/main/osfmk/mach/vm_inherit.h).
Actual qualification compiles against the selected installed SDK. Source
controls mutate complete synthetic observations to test refusal boundaries;
they cannot establish native execution. Existing v1 raw reports retain their
original schema and scope and are not upgraded to v2 by reinterpretation.

Prepare fixtures once, then transfer those exact files and use distinct fresh
output directories with the two explicit modes:

```sh
python -B tools/qualify_hia_macos_arm64_scalar.py --prepare-fixtures /tmp/hia-portable-fixtures
python -B tools/qualify_hia_macos_arm64_scalar.py --mode linux-x86_64-reference --fixtures /tmp/hia-portable-fixtures --source-root /path/to/exact-d03 --source-manifest /tmp/d03-source-hashes.json --output /tmp/hia-linux-reference
python -B tools/qualify_hia_macos_arm64_scalar.py --mode macos-arm64-scalar-object-hosted --fixtures /tmp/hia-portable-fixtures --source-manifest /tmp/candidate-source-hashes.json --output /tmp/hia-macos-scalar
```

The new production Python files are automatically included by the existing
source-contract scanner. The source test, qualifier, two
`tools/macos_arm64_scalar_observer` C/assembly files and this document are
explicitly included in `tools/hia_selfhost_contract.py:SOURCE_FILES`. The source
workflow runs the new source-only strict gate separately from its original
reference suite. Regenerate the contract normally after source changes and
run the required candidate-source gates. Current release pins and old cold
results do not qualify a changed candidate source tree.
