# Two-export ARM64 scalar module: retained-object physical execution (2026-12-24)

This is an **evidence-only** change based on the independently read-back remote
[combined source `41706aa3a3ff1665b0a1f3875c4fde8df2a0e5f7`](https://github.com/TrillionniumFoundation/Hepta/tree/41706aa3a3ff1665b0a1f3875c4fde8df2a0e5f7)
(Git tree `3a4386a77eb04e29cf11cbb0e7f5cace2740e664`, parent
`413712f873977aa8aa8fa5309c40ca6664c9f621`). Its explicit
`macos-arm64-scalar-module-object-hosted` and
`android-arm64-scalar-module-object-hosted` selectors are present in the
remote public Core API. Independent combined-source CLI reproduction produced
the **same complete two object files** identified below. The combined-source
strict source gate separately passed 83 tests. These physical observations
test the exact retained object bytes, not the entire installed combined source
on either device.

## Input and original candidate identity

The input is this repository's original
[`tests/fixtures/hia_host_region/scalars.hepta`](../../../tests/fixtures/hia_host_region/scalars.hepta),
not two separately constructed or emitted examples. The original source
fixture is 449 bytes, SHA-256
`cce35bb39f3fdb57da8304417ad3f5bde4efca3cfb465759f24cc91ef95277e9`;
assembled primitive Core v8 SHA-256
`be4acc7c336402aa2fa4727178ce5981adcedc870e95530bf64e3fa4f5ed83ee`.
The remote source fixture Git blob
`acf3bc039e841d969ac78df9050eb3314ef8d564` was verified unchanged.

The retained objects actually exercised on the devices were emitted from a
separately isolated **local candidate**, not an earlier installation of the
combined commit. Its base was `413712f873977aa8aa8fa5309c40ca6664c9f621`
(tree `265efccab20bec7d3fd8796f6dc6b45f9e2fd272`); its complete binary Git
diff SHA-256
`d2fbe39267fc4b7a66afda68d4f4f38d8651d531a3cf78fd298516bbd672c2cb`
and mechanically recomputed Python source-package snapshot SHA-256
`119ecfa52fdd7b88ece7ab3d64b99054b424376bf04f86f6945d053191310d39`
agreed with the candidate build receipts. All 16 changed-file hashes
and the original evidence manifest were independently verified. The local
candidate patch, source-package snapshot, original inputs, manifest and both
object identities remained unchanged on readback after the physical runs.
This local-candidate identity and the later combined Git commit/tree have
different scopes and are not conflated.

Each target object contains both public functions, exactly one complete
240-byte text partition and no imports or relocations:

| Export | Signature | Text range | Semantics |
| --- | --- | --- | --- |
| `hia_region_fold` | `(u64,u64) -> u64` | [0,84) | wrapping addition modulo 2^64 |
| `hia_region_byte` | `(u32,usize) -> u8`, LP64 | [84,240) | truncate index to u32, wrap-add seed, truncate to u8 |

| Retained target object | SHA-256 (same exact bytes reproduced by combined CLI) |
| --- | --- |
| macOS ARM64 Mach-O | `f1caeb3d139ba9bf76a20c27ac0a7212f345ca2978cbe0eb0ef6fee46612e5c3` |
| Android ARM64 ELF64 | `41f9c2adc13165eba8103bf51681a339284a2b8b41170428abd98113283ac9ce` |

Both complete text partitions have SHA-256
`5353deac3944d76a301b418c50714d895b3684da0857a4839dadf6710896ddca`.
The separate retained supplied-object semantic proof receipts had status
`smt_validated_not_executed`, with their exact original object and Core
bindings. Their selected obligations do not prove execution, final-image
refinement or an entire ABI. The physical observations below are separate
evidence.

## Actual target execution

The original reviewed independent AArch64 C/assembly test observer code from
`17a779bd834e64f50acdef296e2813e9d23daea1` was used with a new frozen,
mixed-signature two-export case table; no HIA instructions were regenerated
or split for linking. A normal platform compiler/linker produced only the
disposable independent observer and linked it against the **single retained
two-export object** for each target.

| Physical target | Fold calls | Byte calls | Integer ABI rows | Actual mapping records before/after | Result |
| --- | ---: | ---: | ---: | ---: | --- |
| Actual macOS ARM64 | 289 | 918 | 1,207 | 4 Mach RX | PASS |
| Actual Android ARM64 | 289 | 918 | 1,207 | 4 private RX | PASS |
| Total | 578 | 1,836 | 2,414 | 8 | PASS |

Each target ran one bounded native observer invocation; the same two complete
function extents were independently parsed from the retained object and final
linked artifact, and their exact bytes matched actual loaded text before
and after calls. The 289 fold cases include a 225-pair boundary Cartesian
product and 64 fixed arithmetic-generated pairs. The byte cases include 150
boundary pairs and 768 low-byte sweeps under high `usize` bits and seeds
exercising truncation/wrapping. The frozen 1,207-case table SHA-256 is
`c051e1b67e00498f347e50231e0a3d7173fefc00b18e682e699a5365f32aa485`.
Expected values were computed independently using modular arithmetic and
recomputed from persisted native observations on readback. Both targets'
raw full x0 return, aligned/restored SP and x18/x19–x29 observations matched
the independent checks. These are finite integer ABI observations;
FP/SIMD was not observed.

The original Android observer deliberately asserts the earlier 11-function,
868-case fixture denominator. It rejected the new corpus at operator compile
time, without a target request. A separate **disposable C caller copy**
changed exactly that guard to require 2 targets and 1,207 cases. Independent
readback proved the one-line exact substitution; the original C SHA-256 was
`230f72bae0ecec54b6860563a1752a29105cc8e2a5ed4ee723a9486dc14e0b7d`
and the adapted disposable copy SHA-256 was
`0e6e79e49489d430bbb769daa9789f39a6cdc70c0d86b88740ca0a39ef46c192`.
The original observer/candidate production source was not changed; the
new fixture denominator is enforced, not weakened.

An earlier bounded operator compiler-version probe also timed out before a
device request. Both pre-call failures are preserved and not counted as
native attempts. The successful alternate Linux x86-64 operator built the
independent observer, passed all 24 existing operator-host mapping-parser
controls and independently matched the two whole linked text spans. After an
authenticated LAN transfer, the final observer executable was rehashed at the
target operator, and the exact object/linked extents were checked again. Its
complete executable hash
`dcd8fbfa9898e54a881e9a3c7f1ca769a067d5fea54f31fbdeaecb1df448c85a`
matched on the device before and after the single native invocation. Native
terminal status and cleanup of only the owned device temporary directory were
confirmed. The map parser controls are operator-host controls, not additional
device calls.

No new App, device settings, UI operation, installed runtimes or unrelated
processes were modified. No target execution was repeated after a submitted
native request. The result is evidence for the retained two-export scalar
objects and this finite candidate corpus, not a whole-language, whole-ABI,
complete ARM self-hosting, Bionic/JNI/APK delivery, GPU/NPU, hardware attestation,
complete installed release/restart/rollback, formal final-image refinement
or performance benchmark.

## Public custody

[`OBSERVATIONS.json`](OBSERVATIONS.json) holds the sanitized scope, exact
source/object identifiers, independent case counts and digest identifiers of
the original **privately retained** native records, objects, compiled observer
executables, source/build/proof manifests, frozen cases, original failures and
independent readbacks. The actual private raw/binary evidence is not included
in this public commit, and digest identifiers of private originals are
not hashes of the public summary. No private paths, endpoint identifiers,
account details or raw loaded addresses are published. Independent byte-for-byte
reproduction requires the original inputs and recorded qualification procedures.
