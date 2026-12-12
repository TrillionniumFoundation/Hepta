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
`object_format`, with `codegen_backend: "hia-direct"`, no linker, and no
observed target execution. Those three selection fields are absent from the
default producer's result.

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
