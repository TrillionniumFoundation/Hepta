# Hosted ARM64 scalar objects through the Agent worker

This is an administrator-selected object producer within the existing eleven
Agent tools. The worker remains a hosted Python program on Linux. It emits an
object for one fixed target without linking it or executing target instructions.
It is not an ARM selfhost compiler, target-device service, or deployment path.

| `--hosted-scalar-object-profile` | Target | Object format |
| --- | --- | --- |
| `hepta.hia.program.macos-arm64-scalar-object-hosted.v1` | `arm64-apple-macos13` | `MACHO64` |
| `hepta.hia.program.android-arm64-scalar-object-hosted.v1` | `aarch64-linux-android` | `ELF64` |

The administrator must select the same option for installation-manifest queries
and every request. The worker/backend identity binds the installed source and
selected producer, including its target. Tool arguments cannot select an
executable, target, device, or additional backend. The default omits this option
and retains the existing x86-64 producer. Native-helper and selfhost selections
are mutually exclusive with this option; a selected helper environment is
rejected, never cleared to permit a fallback.

## Finite admission and discovery

Use `hia_describe` and read the actual profile manifests and examples. The
accepted Core is primitive `hepta.hia.program.v8`: one function, one block,
zero through six unsigned scalar parameters, one unsigned scalar result, and
at most 64 operations. Types are `u8`, `u32`, and `u64`; operations are `const`,
`int.add.wrap`, `int.sub.wrap`, and `int.mul.wrap`. The existing verifier and
target API enforce type widths, each wrapping operation, return normalization,
export restrictions, and finite bounds. Effects, calls, buffers, structured
input, and machine plans are unsupported.

Create a context using these discovered profiles. Import a supported Core
candidate and request `core_admission` on the Core subject. Emit only
`output_kind: "object"` with canonical lowering. The result includes exactly
the selected `hosted_scalar_object_profile`, `target_triple`, and
`object_format`, with no linker or observed target execution. The original
hosted producer reports `codegen_backend: "hia-direct"`. The separate native
owner option below reports `"hia-native-arm64"`. ARM selection fields are
absent from the default x86-64 producer's result.

## Explicit HIA lowerer and container owners

An administrator can additionally select the existing finite HIA whole-function
lowerer and HIA object container. This requires one of the two ARM object
profiles above and all five worker options below. Supply all five or omit all
five; absent values are omitted rather than serialized as null.

| Worker option | Required value |
| --- | --- |
| `--hosted-scalar-object-owner-profile` | `hepta.hia.program.arm64-scalar-hia-lowering-object.v1` |
| `--hosted-scalar-object-lowering-manifest` | Absolute local lowerer manifest path |
| `--hosted-scalar-object-lowering-manifest-sha256` | SHA256 of the complete lowerer manifest bytes |
| `--hosted-scalar-object-container-manifest` | Absolute local container manifest path |
| `--hosted-scalar-object-container-manifest-sha256` | SHA256 of the complete container manifest bytes |

Use the same options for installation queries and every worker request. The
existing native selections check manifest, source and image custody. Both
manifests must identify the same compiler SHA256 before either component
produces bytes. A selection or invocation failure rejects the request; it
does not select the Python emitter. Native-helper, selfhost, shared-delivery
and execution selections remain mutually exclusive.

The lowerer resolves the original SSA names, allocates slots and frames,
traverses the function and writes all A64 instructions. The second HIA image
writes the complete finite ELF64 or Mach-O64 container. The adapter calls the
existing public dual-owner builder and keeps its actual receipt. Core admission,
packet marshalling, the Agent service and publication remain hosted Python.
The native owner images execute on Linux x86-64; the emitted ARM object is
not executed. This selection does not establish a whole compiler selfhost,
an ARM-hosted compiler, or a new target-execution profile.

Selected-owner `hia_emit` and `hia_verify` results include the exact
`hosted_scalar_object_owner_profile`, `target_triple` and `object_format`.
An emit result also has `codegen_backend: "hia-native-arm64"`. A Core-admission
result's marker records the administrator's selection only: it does not mean
either owner ran or machine code was proved. The independent supplied-object
proof still requires the separate `--hosted-scalar-object-proof-profile`
option. Without that option, only Core admission is available.

The new agent build, retained-object and producer schemas identify this native
owner route separately from the original hosted route. Their records retain
both complete owner identities, the shared compiler SHA256, actual Core/text/
object hashes and the original
`hepta.hia.arm64-scalar-native-lowering-object-build.v1` receipt. Independent
object proof binds those exact retained bytes and both identities. Completed
replay checks the same selection and receipt and does not rerun either owner.
The eleven tool names and their caller arguments do not change.

Read `HIA_ARM64_NATIVE_SCALAR_LOWERING.md` for the fixed packet, bounds,
native loader assumptions and official matching-source build commands.
Its standalone profile retains its standalone scope; MCP availability belongs
to this explicit Agent adapter.

## Evidence and limits

The retained build receipt binds the Core, context, selected producer, installed
source, actual object bytes, object header, and export/import inventory. It
retains the original public builder receipt and checks source stability.
Ordinary request replay returns the same retained object after checking its
identity; it does not execute or recompile target code. Reusing a request key
under another selected producer is a conflict.

Only Core admission is available as a verification claim. ARM encoding checks,
behavior equivalence, and machine-code refinement are explicitly refused.
This is the default without a separate proof selection. Administrators can
explicitly select the independent supplied-object proof option documented in
`HIA_AGENT_ARM64_OBJECT_PROOF_V1.md`; its distinct backend/validation identity
permits a single finite `lowering_refinement` request after object emission.
The producer option alone and its original qualifications do not enable it.
Neither object inventory nor source-file hashes prove instruction semantics or
the correspondence of CPython's loaded modules. The low-level public API receipt
retains its own API scope; the selected Agent adapter separately describes MCP
availability. No old machine-code proof is relabeled as an ARM proof.

Evaluation, adoption, rollback, and slot execution are unavailable in this
profile. Consuming the emitted object requires a separately authorized native
toolchain and execution procedure. Existing finite platform qualification does
not prove this entire interface, all ARM64 instructions, FP/SIMD, a complete ABI,
Android app delivery, arbitrary devices, or general memory and execution safety.
