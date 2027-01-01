# Exact-source physical platform observations — 2026-12-24

This is an **evidence-only** addition. It is scoped to
[`17a779bd834e64f50acdef296e2813e9d23daea1`](https://github.com/TrillionniumFoundation/Hepta/tree/17a779bd834e64f50acdef296e2813e9d23daea1),
Git tree `5c61af28b883324441b7e6c49193c3396ab68c61`. All seven physical-host
observations bound the same 4,452 ordinary tracked source files, SHA-256 map
digest `ed7eda6c4fcfa287371e063e8ed3eff24734999dab554527073cf5ed8d9029fd`,
and the same 22 canonical scalar fixture files, SHA-256 map digest
`7daf9dff3dfe8728d45de51a3f2c89cf018c959606ebf46096a909ea25071e16`.
The source and fixture digests are those of the tested commit, **not this
evidence-only commit's tree**.

## Actual results

| Physical sample | Existing qualifier | Function calls | Status | Observation scope |
| --- | --- | ---: | --- | --- |
| Linux x86-64 samples 01–05 (five distinct configured LAN hosts) | `linux-x86_64-reference` | 868 each | PASS | Functional result only |
| macOS ARM64 | `macos-arm64-scalar-object-hosted` | 868 | PASS | Integer return/register observation, 11 full Mach-O object/final/loaded function texts, 22 before/after actual Mach RX region records |
| Android ARM64, SDK 36, 4 KiB page size | `android-arm64-scalar-object-hosted` | 868 | PASS | One actual device invocation, integer return/register observation, 11 full ELF object/final/loaded function texts, 22 before/after private RX range observations and verified own-directory cleanup |

All 6,076 observed scalar results were recomputed independently using modular
arithmetic, rather than accepting the original qualifier's expected values by
assertion alone. The Mac and Android readbacks additionally parsed the exact
object and linked symbol extents and matched actual loaded-function text and
all 1,736 integer ABI observation records. The Android version 2 observer
passed the original 24 **operator-host C parser** controls before its native
device invocation. No FP/SIMD or whole ABI proof is inferred. In the Linux
x86-64 scalar reference mode the observer reports only functional results; it
does not claim the ARM loaded bytes or register observations. Wall times in the
receipts are whole qualifier wall times, not machine-code benchmarks.

The current hosted producer emits the HIA object instructions directly; C and
assembly compiler invocations produce the independent test caller/observer,
and the platform link step combines the caller with those exact HIA objects.
The original validators check the selected bytes. No external C/Rust compiler
was substituted for the HIA producer. This is not a compiler-self-hosting test,
a hardware attestation, or a whole-backend formal refinement.

The five Linux samples are physical machines running Linux, not Windows or
Android guest executables. One disk-constrained sample used its own temporary
RAM-filesystem source checkout; the original reports, source manifest, fixtures
and readback were retained, and cleanup of only the owned temporary source was
confirmed. A slow direct network fetch on the Mac was not counted as a pass;
the successful exact detached checkout was separately transferred through an
existing authenticated LAN route and verified against the same commit/tree/map.

## Hosted CI is a separate gate

The exact-main [platform execution run 51352420155](https://github.com/TrillionniumFoundation/Hepta/actions/runs/51352420155)
attempt 1 completed with Linux x86-64 scalar, Linux ARM64 same-source scalar,
and Linux ARM64 direct ELF resource/ABI jobs successful. The broader Linux
ARM64 job is the existing distinct 467-call resource/ABI workload with its
34 encoding controls, not the scalar comparison. The Mac job was cancelled
with no runner assigned and no executed steps. Its log blob was unavailable;
this is missing hosted execution, not a demonstrated backend semantic failure.
A targeted retry was accepted, and attempt 2's Mac job was queued at the last
check. The physical Mac observation above does not convert the hosted job to
PASS. Hosted artifact ZIP digest in the JSON is API metadata, not a claim that
the entire hosted ZIP was independently read back here.

## Portability and remaining blockers

The tested common source is Portable Scalar Core v8: 11 programs with unsigned
u8/u32/u64 types, const and wrapping add/sub/mul, one function/block per program,
0–6 parameters and the existing finite operation bound. It is portable *source*
compiled into different target-specific objects, not one universal executable.
The broader production profiles are distinctly scoped:

| Explicit target/profile | Scope at reviewed source | What has not been established |
| --- | --- | --- |
| Linux x86-64, native | ELF64 direct machine instructions; object/shared output, external link for shared kind | Whole-language refinement, installed release on every machine |
| Linux x86-64, selfhost | Bounded Core v8/v9 scalar-export object, explicit pinned compiler manifest | Entire self-host toolchain, all target backends |
| Linux AArch64, direct | Hosted direct ELF64 object, admitted primitive Core v1-v8 scalar/control/resource operations | ARM-native self-host core, all v9/ABI/system effects and full installed release |
| macOS ARM64, scalar object | Hosted Mach-O, finite Core v8 scalar one-function/one-block route | Broader control/resource and FFI domain, whole Darwin ABI, installed native release |
| Android ARM64, scalar object | Hosted freestanding ELF64; actual device shell CPU observer | Bionic/JNI/APK, app sandbox delivery, ARM-native self-host core, GPU/NPU and complete ABI |
| Windows x86-64 or ARM64, macOS x86-64 | No supported public direct target on the reviewed source | Target-native emitter/container, calling conventions, link/load, installed runtime and actual target execution |

The actual public Core API and CLI additionally rejected four unsupported
targets without creating an output: Windows x86-64 MSVC, Windows x86-64 GNU,
Windows AArch64 MSVC, and macOS x86-64. The CLI returned 2; these are
fail-closed target selection **negative controls**, not a Windows execution
test. No Windows OS installation, PE/COFF artifact or Windows execution was
produced. The Linux compatibility observations cannot be relabelled as
Windows, Android x86-64 guest, or accelerator execution.

Next qualification work must keep these gates separate: (1) common canonical
Core and per-target manifest/ABI contracts, (2) ARM direct lowering and
independent final-image refinement beyond the scalar intersection including
FP/SIMD and complex FFI, (3) ARM-native self-host and installed release
lifecycle, (4) Windows PE/COFF and target-native execution with the relevant
calling convention and loader/unwind rules, (5) Android Bionic/JNI/APK and
application sandbox integration, (6) distinct GPU/NPU target lowering,
execution and validation, (7) source-bound installed deployment, restart,
upgrade/rollback on each admitted LAN device. A universal speed or safety
claim is not justified by the bounded scalar evidence.

## Public custody and reproduction

[`OBSERVATIONS.json`](OBSERVATIONS.json) is a sanitized, scoped summary with
anonymous sample labels and exact digest identifiers of the retained **private**
original qualification reports, native outputs, executables and independent
readbacks. Original raw bytes are not included in this public evidence commit.
The digest identifiers are not hashes of the sanitized JSON and cannot replace
the retained originals in independent replay. They do not expose paths,
hostnames, serials, boot identities, account details or raw loaded addresses.
The independent arithmetic/text/readback checks were performed on the original
host-side records, not merely on a public manifest of expected values.

Reproduction begins with the exact commit/tree above and an independent source
map comparison. Use the unchanged
[`tools/hia_platform_evidence.py`](../../../tools/hia_platform_evidence.py)
and its existing same-source scalar modes on the actual target CPU/OS;
`--prepare-fixtures` in
[`tools/qualify_hia_macos_arm64_scalar.py`](../../../tools/qualify_hia_macos_arm64_scalar.py)
freezes the canonical 22 inputs.
The separate
[`tools/qualify_hia_android_arm64_scalar.py`](../../../tools/qualify_hia_android_arm64_scalar.py)
requires an existing operator-authorized physical Android device, explicit
unique transport and pre-observed tool/device hashes, the complete source
manifest, the pinned Git tree and a newly owned bounded private device
directory. Follow that original qualification and cleanup contract; no emulator,
untrusted transport, App installation or unrelated device changes may be
substituted. Do not carry observations to a new source or target without the
corresponding qualification.
