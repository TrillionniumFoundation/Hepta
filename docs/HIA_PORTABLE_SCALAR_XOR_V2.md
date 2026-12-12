# Hosted unsigned scalar XOR v2 objects

This explicit API extends the existing finite macOS/Android scalar profile with
`bit.xor`. The original v1 entries still accept exactly `const`,
`int.add.wrap`, `int.sub.wrap`, and `int.mul.wrap`.

| Target | Discovery | Direct object producer | New-path builder |
| --- | --- | --- | --- |
| macOS arm64 | `macos_arm64_scalar_xor_v2_object_profile` | `emit_macos_arm64_scalar_xor_v2_object` | `build_macos_arm64_scalar_xor_v2_object` |
| Android arm64 | `android_arm64_scalar_xor_v2_object_profile` | `emit_android_arm64_scalar_xor_v2_object` | `build_android_arm64_scalar_xor_v2_object` |

The functions live in `hepta.hia_arm64_scalar` and
`hepta.hia_android_arm64_scalar`. Their profiles are respectively
`hepta.hia.program.macos-arm64-scalar-xor-object-hosted.v2` and
`hepta.hia.program.android-arm64-scalar-xor-object-hosted.v2`.
The returned immutable object and publication receipt carry that v2 identity.
The common `hepta.hia_core_api.build_core` API and the hosted `hia build`
entry expose the two explicit selectors
`macos-arm64-scalar-xor-object-hosted-v2` and
`android-arm64-scalar-xor-object-hosted-v2`. The original v1 names keep their
original admission and object bytes. The default backend/target are unchanged;
the CLI requires the matching explicit `--target`.

For example, the same checked-in Core source can be emitted through the
hosted command entry:

```sh
hia build examples/hia_portable_scalar_xor_v2/fresh_agent.core.hepta \
  --backend macos-arm64-scalar-xor-object-hosted-v2 \
  --target arm64-apple-macos13 --output /absolute/new-mac.o
hia build examples/hia_portable_scalar_xor_v2/fresh_agent.core.hepta \
  --backend android-arm64-scalar-xor-object-hosted-v2 \
  --target aarch64-linux-android --output /absolute/new-android.o
```

Both common routes admit object output without an external linker. Unsupported
plans, foreign buffers, conflicting compiler manifests and mismatched targets
remain rejected. They use the existing v2 producers and do not add linking,
target execution or native CLI selfhosting. The detached route inventory resolves the actual v2 builder functions.
The hosted capability response lists
the new selectors with their bounded domain and unproved refinement status.
The Agent catalog remains unchanged; the separately selected Agent worker route
is described in [HIA_AGENT_HOSTED_OBJECT_TARGETS.md](HIA_AGENT_HOSTED_OBJECT_TARGETS.md).

## Exact domain

Admission reverifies primitive Core v8. It requires one function, one straight
line block, at most six unsigned `u8`/`u32`/`u64` parameters, at most 64
operations, and one unsigned result. Effects, other scalar types, calls,
resources, extra blocks, machine plans, and public foreign buffers remain outside
this profile. No arbitrary opcode set or profile can be passed to a public entry.

The shared lowerer adds only A64 `EOR X9, X9, X10` (word `0xca0a0129`).
Parameter, operation-result, and return normalization stays in place. The frame,
fixed registers, x18 preservation, export/import checks, source snapshots, and
publication withdrawal checks are unchanged. Emission uses the direct Python
Mach-O/ELF writers and does not invoke an assembler, compiler, linker, or target.

## Fixed compatibility and new fixture

The original v1 Mac and Android 11-program / 868-case workload stays separate.
Source controls compare all 11 complete Mac objects against the existing frozen
Mac values and all 11 complete Android objects against the retained public
`6774d3f836d5b48f653fd31dee26d31c56e8c912` archive. The Android baseline and its
independent-review digest are in
`examples/hia_portable_scalar_xor_v2/android_v1_objects.json`.
A source change naturally changes the hosted source snapshot; compatibility here
means the v1 admission set and object/text bytes, not an unchanged receipt.

`fresh_agent.core.hepta` preserves the exact 637-byte public fresh-Agent program,
exporting `hia_audit_transform` with `((x XOR 90) + 17) modulo 256`.
Its original file SHA256 is
`5d2a4740f61d881aa90e4cbbaea25cecb60281242da9ef50ab22c33cc91cab00`.
The provenance file identifies the original Git blob. The source test evaluates
all 256 u8 inputs against independent arithmetic and inspects both emitted object
formats. It also checks the EOR encoding and normalization at u32/u64 widths.

## Qualification boundaries

The source controls run through:

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_arm64_scalar tests.test_hia_android_arm64_scalar tests.test_hia_arm64_scalar_xor_v2
```

They do not execute generated A64. New native qualification must bind the new
source, tools, original v1 workload, and a separately identified 256-case XOR
workload. Historical v1 execution does not qualify v2. Legal integer ABI inputs
are used; arbitrary dirty upper argument bits are not an additional qualified
ABI. Android's existing observer checks x18 and integer registers but does not
establish live RX mapping permissions.

Neither object emission nor these tests establish backend refinement,
selfhosting, target MCP delivery, application packaging, all-language
portability, execution authority, or a performance comparison.

## Separate finite native qualification

The v2 qualification entry points are
`tools/qualify_hia_macos_arm64_scalar_xor_v2.py` and
`tools/qualify_hia_android_arm64_scalar_xor_v2.py`.
They use a fixed inventory of 12 programs and 1,124 calls: the unchanged 11 v1
programs and 868 cases, followed by the original 637-byte fresh-agent Core
program and its 256 unsigned-byte inputs. Each legacy program still selects
the v1 producer, and its complete object is checked against retained original
native-qualification bytes for that target. Only the additional program selects
the explicit v2 producer. Both sets of object-profile identities are retained
in the report. The 24 fixture files contain the original 22 files unchanged.

The v2 C observers are separate files. The macOS observer adds a fixed
12/1,124 compile-time inventory assertion; the Android observer changes the
inventory assertion in its own v2 copy. The original v1 qualifiers, observers,
assembly callers, and Android linker script remain unchanged. The v2 paths
reuse those original assembly callers and the Android linker script.

The Android qualifier retains its original 240-second whole-run deadline,
45-second cleanup reserve within that deadline, three-second capture cleanup,
and 20-second native command limit. Its start clock is captured before the
additional helper imports. The macOS qualifier retains the original 10-, 30-,
and 20-second capture limits. The two native qualification runs are one v2
full-inventory run on each target; the old inventory is checked within those
runs rather than duplicated as additional v1 runs.

The golden-object records identify historical bytes, not an execution result
for new source. Source controls, fixture preparation, and object generation
also do not establish native qualification. A new-source qualification requires
the actual target report and its retained object, final image, and observation
bytes. The new u8 inventory is finite full-domain coverage for this function;
it does not establish all-program, u32/u64 full-domain, self-hosting, MCP,
performance, or execution-authorization claims.
