# Explicit Android static scalar execution owner

This opt-in qualification connects the existing finite AArch64 Core/object/final-function proof to a live Android execution. It does not enable an Agent build, evaluation, adoption, or slot profile. Existing unsupported ARM release paths continue to refuse. It consumes existing canonical Core, including Core produced by the assembly-v2 frontend, and adds no syntax.

## Exact scope

The only accepted target is **aarch64-linux-android** and the only execution profile is **hepta.hia.android-arm64-static-sealed-scalar-execution.v1**.

The existing hia_arm64_linked_validation and hia_arm64_object_validation restrictions remain: one finite straight-line effect-free unsigned scalar function, at most six parameters and 64 supported operations, u8/u32/u64 inputs and one result. The new owner accepts 1–64 explicit cases. Expected values must agree with freshly verified Core execution.

The supplied final file must be ordinary ELF64 little-endian AArch64 static ET_EXEC. Its selected RX segment must begin at file offset zero and virtual address 0x400000, have 64 KiB alignment, and equal file/memory extents. At most 256 KiB of complete final file and 128 KiB of complete mapped RX pages are accepted. Every rounded RX page must exist in the file. The retained scalar final image has a 66,248-byte RX segment; this owner checks all 131,072 mapped bytes, including padding.

This is a function invocation from the supplied final artifact. It does not run its ELF entry point or prove startup, arbitrary other sections, PIE/load bias, Mach-O, Bionic, JNI, Android apps, borrowed memory, FP/SIMD, concurrency, or the whole compiler/ISA/ABI. Linux ARM, Android and macOS evidence are not interchangeable.

## Two actual execution subjects

Fresh SMT validation runs on the Linux operator host with the original pinned Z3 implementation. A separate freestanding Android child owns the final-file descriptor and mapping. This is not the existing x86 same-child release gate.

1. The host owns a new adb shell-v2 process/session and creates a fresh private 32-byte nonce. No API accepts a retained proof as execution authority.
2. The Android child reads the bounded request, creates an explicit executable memfd, writes the whole final file, requires the kernel-created anonymous mode 0777 and all six seals (63), and maps the full RX interval at its declared address with MAP_FIXED_NOREPLACE.
3. The child reads back the whole sealed file, statx identity, kernel maps and every actual RX byte. READY includes the complete request: nonce, final bytes, entry and cases.
4. The host compares READY with its private original request and runs the original five fresh SMT obligations. UNKNOWN, unsupported, missing obligations, source drift, changed objects, wrong entry and wrong final bytes refuse before GO.
5. Only this same owned pipe receives GO. It contains the fixed phase prefix followed by a byte-for-byte echo of the complete READY record: its header, request, kernel maps and RX readback. The child checks nonce, final bytes, entry, cases and actual mapping/stack identities, requires EOF, and repeats loaded checks immediately before calls.
6. A small wrapper switches to a new fixed 64 KiB private anonymous RW, nonexecutable stack. The unchanged original AArch64 assembly observer then records full x0, SP, x18 and x19–x29. After all cases, the child repeats loaded checks, unmaps/closes its resources and emits DONE. The host requires a successful shell-v2 terminal status and reaps its original child before success.

The five original outcomes are caller-precondition SAT, then four UNSAT results for owned initialized stack accesses, integer callee state/SP, return through restored LR, and full zero-extended x0/Core-result equivalence. These are conditional finite-model claims. They do not prove the observer, Python, Z3, C toolchain, adb, OS/kernel or device firmware. Those implementations and the pre-observed tool/device manifest remain in the trusted base.

READY and DONE bind the complete 64 KiB caller-stack mapping. Its address must be aligned, nonzero and nonwrapping, and every covered kernel range must be anonymous/private/RW/nonexecutable. The owner initializes this fixed region before each call. Actual target-entry and return SP must equal its top minus the original 96-byte observer frame, which places the original 576-byte proof footprint strictly inside this live region. This bounded allocation does not raise the original process stack, wall, CPU or cleanup limits.

This Android-specific descriptor has no filesystem link, is not exported, is CLOEXEC, and belongs to the nondumpable child. Its exact regular-file mode is 0100777. The required seals are SEAL, SHRINK, GROW, WRITE, FUTURE_WRITE and EXEC (63), read back from the same live descriptor. EXEC freezes execution bits; it does not freeze every permission bit. The mode and ctime/mtime must still match their original sealed values. This new opt-in contract does not alter x86 or default release requirements.

WRITE and FUTURE_WRITE protect the file and shared writes; they do not forbid private copy-on-write pages. The complete actual RX bytes and mappings are therefore read before READY, again at the actual invocation boundary, and after return. Successful sealing alone cannot authorize GO or establish that the bytes executed match the file.

The seal semantics are defined by the original [Linux v6.6 memfd implementation](https://github.com/torvalds/linux/blob/v6.6/mm/memfd.c) and [UAPI seal definitions](https://github.com/torvalds/linux/blob/v6.6/include/uapi/linux/fcntl.h). An executable file with EXEC also acquires SHRINK, GROW, WRITE and FUTURE_WRITE in that implementation; this owner requests and requires the complete exact mask explicitly.

Descriptor checks require known TYPE/MODE/NLINK/UID/GID/CTIME/MTIME/INO/SIZE statx fields, original physical identity and complete contents. Kernel maps must be complete, ordered, nonoverlapping, RX/private/nonwritable, contiguous over the entire interval and bound to the same device/inode/file offsets. Extra executable aliases of this sealed file refuse. A stat-only check or cached digest cannot replace live bytes.

An absent or denied MFD_EXEC, seal, statx, fixed-no-replace mapping, complete maps inventory or source check produces HOLD. There is no disk, unsealed, writable-executable or relaxed-policy fallback.

## Explicit inputs and command

The qualification tool accepts a complete source manifest and its actual Git tree, a freshly observed tool/device manifest and a supplied subject manifest. It builds only its trusted independent observer. It does not re-emit or relink the target object/final file.

The subject manifest has exactly these fields:

~~~json
{
  "schema": "hepta.hia.android-arm64-static-execution-subject.v1",
  "profile": "hepta.hia.android-arm64-static-sealed-scalar-execution.v1",
  "target": "aarch64-linux-android",
  "source": {"path": "/absolute/program.core.json", "sha256": "<actual SHA256>"},
  "object": {"path": "/absolute/program.o", "sha256": "<actual SHA256>"},
  "final_image": {"path": "/absolute/final.elf", "sha256": "<actual SHA256>"},
  "cases": {"path": "/absolute/cases.json", "sha256": "<actual SHA256>"}
}
~~~

Each case row contains exactly "arguments" (a list of unsigned 64-bit transport words) and "expected" (an unsigned value in the result width). Booleans, negative values, overflow, additional fields and unexpected collection types refuse. Narrow arguments retain their transport words; their original typed Core interpretation is checked independently.

~~~sh
python -B tools/qualify_hia_android_arm64_static_execution.py \
  --source-manifest /absolute/complete-source-manifest.json \
  --source-tree ACTUAL_GIT_TREE \
  --tool-device-manifest /absolute/fresh-tool-device-manifest.json \
  --subject-manifest /absolute/subject.json \
  --subject-manifest-sha256 ACTUAL_SUBJECT_MANIFEST_SHA256 \
  --device-directory /data/local/tmp/hia-static-final-unique-lowercase-task-id \
  --output /absolute/new-external-evidence
~~~

The complete source manifest is the original path-to-SHA256 mapping. Device binding checks the same unique online device, current transport, boot ID, build fingerprint and selected tool bytes as the existing Android qualification. A historical transport number alone is insufficient. The observer's exact on-device bytes and physical inode/mode/extent are checked before and after. Only its newly created file and directory are removed.

The original 240-second whole budget includes source, tools, device, build, execution, collection and cleanup, with a 45-second cleanup reserve. The Android child retains 20 seconds wall, 10 seconds CPU, an 8 MiB stack and zero core dumps. Fresh proof uses the original 15,000 ms bound. Local child cleanup retains three seconds. No successful diagnostic alone grants execution or implies detached-descendant containment.

## Source and actual-device evidence

Run source controls with the original zero-skip runner:

~~~sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_arm64_static_execution
~~~

Controls include actual host C parser execution and actual owned local pipes with fabricated ARM frames clearly identified as source controls. They exercise nonce/entry/final rebinding, unknown/missing proofs, complete RX and maps, source/input inode replacement, partial GO and constructor failure cleanup. These are not Android execution evidence. The formal workflow runs this source selector separately.

Only a new physical-device invocation with the exact candidate source, observer/tool/device bindings, original budgets, fresh proof and complete raw READY/DONE records may set physical_device_qualified true. QEMU and earlier source SHAs cannot substitute.
