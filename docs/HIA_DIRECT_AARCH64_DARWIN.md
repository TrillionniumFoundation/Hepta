# Direct AArch64 Darwin owned-memory component

This independent lane emits the same shipping SHA Core as the direct Linux
owned-memory lane into a closed arm64 Mach-O **object**. It replaces Linux raw
memory syscalls with explicit Darwin C-ABI imports. Apple clang and ld still
build the independent caller, UIKit shell and final platform container.

It does not qualify the complete Hepta delivery, self-host the ARM compiler, or
close iOS signing, installation, device execution or LAN-disconnection recovery.

## Source and target boundary

- The Linux scalar and owned-memory backends and their budgets remain unchanged.
- The Darwin emitter reuses the reviewed scalar/owned-buffer lowering: two-word
  buffer/loan descriptors, checked memory, v8 byte/bulk operations, v9 u64
  little-/big-endian operations, internal calls and parallel block edges.
- Public functions admit eight scalar register arguments and one scalar return.
  This excludes Apple's different stack-argument layout; the original Linux
  profile still admits sixteen scalar arguments.
- Memory allocation calls mmap(NULL, n, PROT_READ|PROT_WRITE,
  MAP_PRIVATE|MAP_ANON, -1, 0) through the Darwin C ABI. Zero-size requests
  retain the zero descriptor. MAP_FAILED is checked exactly. Ownership drop
  calls munmap and rejects failure. Traps call abort.
- No raw svc, LLVM code generation, assembler, external linker or Core
  evaluator creates the business instructions. The source test actively forbids
  these fallbacks while emitting all four shipping objects.
- The closed object admits only arm64, one __TEXT,__text section, explicit
  macOS 13 / iOS 16 build metadata, ordinary symbols and exact external
  ARM64_RELOC_BRANCH26 fixups to mmap, munmap, and abort. Every fixup
  starts at a BL #0 placeholder. There are no implicit symbol subsections;
  complete begin/end anchors span the entire emitted payload.
- The independent assembler control checks the actual A64 words and Mach-O
  external-call relocation against clang. That control is an oracle; its output
  never substitutes for an emitted business object.

The platform ABI and constants come from Apple's
[arm64 ABI documentation](https://developer.apple.com/documentation/xcode/writing-arm64-code-for-apple-platforms)
and the installed Xcode SDK's mach-o/loader.h, mach-o/nlist.h,
mach-o/arm64/reloc.h, and sys/mman.h.

## Same shipping business

Both variants come from sha256_project in
tests/test_hia_core_workspace_pipeline.py: three source modules with function
counts 1, 1 and 4. The front end combines the verified modules into the same
Core used by the Linux native gate.

| Version | Complete Core SHA-256 |
| --- | --- |
| v8 byte/bulk | 35543618e7c184bd77b017c8eb8c465439939faa848e0139555861be40257e8e |
| v9 word memory | fdb35ac9cef2c712bb74cce47a76fbabf3d3523bf17d91fee2b52bed7789c4cd |

Each target exposes digest(byte, length, word). Four ABI calls reconstruct all
32 digest bytes. The saved request inventory covers lengths 0, 3, 55, 56, 64,
119, 120, 127, 128, 129 and 1024, including SHA padding boundaries. Expected
results come from Python's independent SHA-256 oracle. Mac and iOS objects for
one variant contain identical business text and explicit different platform
metadata.

This does not claim a self-hosted ARM module linker. The separate x86 workspace
lane proves the native B3 module/code-generation/shared-linker path.

## Reproducible preparation

From a clean exact Git checkout, outside-tree evidence directory:

    python -B tools/run_hia_unittest_gate.py tests.test_hia_program_aarch64_darwin
    python -B tools/qualify_hia_direct_aarch64_darwin.py prepare --output /absolute/new/bundle

Preparation binds the commit, tree, complete source inputs, Core, workspaces,
four direct objects, metadata, saved requests, C caller, execution reader and
iOS packager. It checks the Git identity and every captured source byte again
before publishing the manifest. It refuses a dirty checkout or output inside
the source tree. The manifest SHA-256 is an explicit input to both consumers.

The dedicated workflow runs source controls and creates this bundle from the
exact pull-request head. Its successful result means **prepared**, not native
Mac or iOS execution. The scalar Linux workflow remains independently active.

## Physical Mac execution component

Copy the complete prepared artifact to a named arm64 Mac and use the exact
manifest digest reported by preparation:

    python3 -B /absolute/bundle/run_darwin.py run-component \
      --bundle /absolute/bundle --manifest-sha256 <exact-sha256> \
      --output /absolute/new/mac-component

The consumer checks every bundled input and its own executing source. Apple
clang builds the C caller and final executable with the direct object; local
signature verification must succeed. Before any SHA entry, the caller checks
the actual dyld mapping and Mach VM permissions, reads the exact executable
file, and compares **every payload byte** with the live RX mapping. Inspection
retains the full byte readback and actual image mapping.

An independent final-file reader then verifies:

1. arm64 executable, exact target platform/minimum version and RX text segment;
2. complete anchored payload extent and original object/text identities;
3. each non-relocation instruction remains byte-for-byte unchanged;
4. each changed call remains a BL and reaches the correct complete import
   stub, resolved through the actual indirect-symbol table;
5. the complete live readback equals the linked file before entry.

Refusal controls include writable mappings, missing before-entry evidence,
short readbacks, a different original object, coherent changes to a
non-relocation instruction and a call redirected to a different valid import.
Separate controls reject a foreign final platform, writable final segment and
incomplete relocation inventory.

Execution reuses saved requests in the sequence v8, v8, v9, v9, v8, with a
fresh target process for each request: 55 full digest processes plus two
inspection processes. This is a component replay through the recorded
selection; it is not a claim that the full MCP controller was cold-restarted.
The frozen files and request bytes are checked across the sequence.

### Budget boundary remains open

The original Linux limits remain **2 seconds CPU, 256 MiB address space,
3 seconds wall**. On the observed Mac, setting RLIMIT_AS to 256 MiB fails with
ValueError: current limit exceeds maximum limit. The Darwin component does
not hide this failure or call RSS an enforced address-space limit.

Its actual target children retain the 2-second CPU and 3-second wall controls.
Exact per-child peak RSS is measured via wait4 and checked against 256 MiB.
Every report explicitly sets address_space_limit_enforced=false and can only
return PASS_EXECUTION_COMPONENT_WITH_ADDRESS_SPACE_LIMIT_HOLD. Closing the
original hard memory bound needs a separate enforceable Darwin control.

### Retained physical evidence

The checked-in physical-mac-reader.json fixture contains the original object,
final executable and complete actual live observation from physical Mac17,2,
macOS 26.6.2, Apple clang 21.0.0 / Xcode 27.2. It is a historical reader-control
fixture, not current-source native qualification.

The actual original component job 1a237cb5f2e-e37d-db6 completed with durable
exit 0. It ran 22 full saved SHA requests, two live readbacks and all seven
import-site checks per variant. Report SHA-256:
4fad02e1c13a42e794b87c4775383d16a0539dfebb22a1c145f237bd99f65561.

- v8 final executable:
  1159b9ab1d0545ea1b719727b80cf66595b3a1688f915f56420f32e54f6b568e.
- v8 complete loaded payload:
  b4b5f2ac57373f6774a236f23ef421ec25e89e71c4b954463b417538a8629438.
- v9 final executable:
  60d5cbe477954c5afc470110ee28c8f7045e86d6826095b1fbdb738b3e1af82f.
- v9 complete loaded payload:
  a15558dd2cc1d7abcb7c1c63bffa541d6fedbf90e4c1998fbf1090c5b0cbdc79.

The peak measured target RSS was 1,458,176 bytes. This is neither a general
memory bound nor a controlled performance comparison. The earlier failed
attempt to apply the Linux AS limit remains retained separately.

## Unsigned iOS device package

On a Mac with the installed iPhoneOS SDK:

    python3 -B /absolute/bundle/build_ios_app.py \
      --bundle /absolute/bundle --manifest-sha256 <exact-sha256> \
      --output /absolute/new/ios-build

The packager verifies the manifest and helper bytes **before executing helper
code**. It builds two device-only .app directories from the pinned direct
objects plus the C caller and UIKit shell. Final files must identify the iOS
device platform and have no code-signature command. It independently checks
the complete linked payload and all imports. File inspection explicitly sets
complete_loaded_bytes_equal_final_file=false.

The prepared app retains the same eleven requests in Documents, compares old
saved bytes on later launches, writes full digest results and a complete
before-entry readback, and records launch count and actual device model. Both
variants use one bundle identifier so a future authorized device update can
test v8/v9 adoption and preserved requests. These are prepared execution paths,
not observations that the app has run.

The builder never signs, provisions, installs or launches. The observed Mac
has zero valid code-signing identities and no provisioning profiles. A paired
iPhone is therefore not installation evidence. Local Mac ad-hoc signature
acceptance does not grant iOS signing capability.

The iOS build report remains
UNSIGNED_DEVICE_PACKAGES_PREPARED_NOT_EXECUTED; signing/provisioning,
physical installation, process relaunch, rollback and LAN-disconnection
recovery all require their own actual device evidence.
