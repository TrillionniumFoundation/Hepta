# Separate hosted ARM64 borrowed-byte object profiles

This explicit API extends a bounded subset of the existing primitive Core
borrowed-buffer semantics to two separately named object targets:

| Target | Profile | Object |
| --- | --- | --- |
| arm64-apple-macos13 | hepta.hia.program.macos-arm64-borrowed-bytes-object-hosted.v1 | Mach-O64 |
| aarch64-linux-android | hepta.hia.program.android-arm64-borrowed-bytes-object-hosted.v1 | ELF64 |

The ordinary macOS and Android scalar profiles keep their original input and
foreign-buffer refusals. This API does not select a default installation, an
installed MCP producer, a selfhost compiler, a linker or a native executor.

## Exact supported input

The current Core checker re-verifies immutable primitive v8 input. This
additional profile requires one function returning one u32, one or two readbuf
or mutbuf parameters, and at most six expanded native argument words. Each
loan expands in place to a pointer and a u64 length. Other admitted parameters
are u8, u32, u64, usize and bool. Inputs must have at most 16 blocks and 128
operations with an acyclic control-flow graph. Calls, allocation, chains, owned
buffers, resource returns, machine plans and selected native helpers refuse.

Supported operations are scalar constants, wrapping arithmetic/casts,
comparisons, booleans, bit operations, select, buffer length, single-byte
load/store/swap and loan.end. Core retains authority over types, effects and
loan permissions. The new profile checks its smaller domain after admission.

The caller explicitly supplies one immutable export manifest. Its extent is in
1..4096 bytes. Selection does not infer a target from the current host:

    from hepta.hia_arm64_borrowed import build_arm64_borrowed_object

    receipt = build_arm64_borrowed_object(
        exact_core_bytes,
        "/absolute/existing-parent/new-object.o",
        target="arm64-apple-macos13",
        foreign_buffer_exports=(("hia_borrowed_copy_one", 4096),),
    )

The output parent must already be ordinary and the output must not exist.
Publication independently regenerates the object from the same verified Core,
target, export and source identities. This new API is independent of the
existing build_core and hia build backend selections.

## Native boundary and error semantics

The shared wrapper retains existing direct A64 guards. The public u64 result
contains the ABI status in the upper 32 bits and the Core u32 result in the
lower 32 bits:

| ABI status | Meaning | Entry to Core |
| --- | --- | --- |
| 0 | Arguments passed the numeric borrowed-range checks | Yes |
| 1 | A length exceeds the explicit export extent | No |
| 2 | A nonempty range has a null pointer | No |
| 3 | Pointer plus nonempty length overflows the address word | No |
| 4 | Two ranges overlap and at least one is mutable | No |

Zero-length ranges require no access. Shared read-only ranges may overlap.
Guard refusals enter no Core body and leave caller memory untouched. A Core
return such as 7 or 0xffffffff remains a low-word language result; it does not
become an ABI refusal. A generic Core error result need not imply rollback.
The finite observation fixtures separately check their specific error paths
for no writes.

Every nonempty pointer must refer to a live, correctly sized caller allocation
for the entire synchronous call. Mutable access must be exclusive and shared
ranges must not be concurrently mutated. Numeric guards cannot establish
pointer provenance, actual allocation liveness or arbitrary foreign memory
permissions. No foreign resource may escape through the single u32 result.

The profile creates no allocator or memory-library import. It uses the
existing A64 Core lowering and borrowed wrapper, resolves its closed private
calls, and emits one public text extent containing the entry, private body and
local trap. Core traps use a local BRK and a nonreturning fallback branch;
they do not become catchable language errors. Host signal handling remains
outside the profile.

The platform writers directly construct object metadata without an external
assembler. Every generated text byte is identical across the two targets for
the same Core and export manifest. Object bytes differ because the two OS
object formats differ. This property is covered by source controls; actual
linked and loaded byte identity requires the separate native qualifiers.

Source identity uses the existing hosted Python package snapshot. Trusted
CPython, source-to-loaded-code correspondence, the existing checker, ISA
encoding, native loader and OS remain assumptions. No formal backend refinement
or whole-language memory-safety proof is claimed by an object receipt.

## Finite native observation

The shared corpus contains five Core functions and 23 calls. It exercises
guarded reads, wrapping byte updates, a one-byte copy between buffers, shared
overlap, all four ABI refusals, application error returns and dirty upper
register bits. Its ten canonical Core/case files are identical on both OSes.
The new corpus supplements the original eleven scalar programs / 868 calls.

Each invocation owns two real 4096-byte arrays with a 16-byte prefix and suffix
canary. The observer reports all actual array bytes before and after every
call, actual base addresses and extents, all six materialized argument words,
the complete return/register observation and the original whole-text mapping
observations. Acceptance rechecks all bytes, canaries, permitted mutations and
immutable regions. Forged null/overflow inputs appear only in cases whose
numeric wrapper must reject them before any dereference.

Both targets reuse the original assembly observer unchanged: x18 is read
without assignment; x19-x29 must retain their sentinels; SP must be aligned
and restored. FP/SIMD coverage remains outside this observation. The complete
public HIA text includes the private Core body and failure target, and it must
remain identical in the object, linked executable and pre/post loaded memory.

macOS keeps its exact Mach RX, nonshared-entry and copy-inheritance observations.
Android keeps its complete bounded /proc/self/maps r-xp observations. These are
distinct OS contracts; Darwin extended sharing facts are not converted into
Linux private-mapping claims.

The native qualifiers preserve the original scalar experiment limits:
macOS's 180-second external whole envelope, 30-second compile/link command and
20-second target command; Android's 240-second whole deadline, 45-second
internal cleanup reserve, original 35/35/45-second compile/assembly/link limits
and one 20-second device invocation. Original CPU 10 seconds, stack 8 MiB and
zero core-dump limits remain. Android set/readback, shell-v2 status, exact
preselected device boot/build identity, executable hashes and known-created
directory cleanup remain required. No uncertain invocation is retried.

Prepare the same immutable fixtures without native execution:

    python -B tools/qualify_hia_macos_arm64_borrowed.py \
      --prepare-fixtures /absolute/new/borrowed-fixtures

On the intended Mac, using the exact published candidate checkout:

    python -B tools/qualify_hia_macos_arm64_borrowed.py \
      --expected-commit <exact-candidate-commit> \
      --fixtures /absolute/borrowed-fixtures \
      --output /absolute/new/macos-borrowed-evidence

The Android qualifier additionally requires the original complete source
manifest/tree, pinned existing compiler/linker/ADB and authorized single-device
manifest, and a fresh directory under /data/local/tmp/hepta-hia-android-a6095-<suffix>.
It compiles only the independent observer in freestanding C/assembly. HIA
business instructions come from the direct object producer. This syscall-based
experiment establishes no Android App/JNI/Bionic integration.

Run source controls independently:

    python -B tools/run_hia_unittest_gate.py tests.test_hia_arm64_borrowed

Synthetic protocol controls are never physical-device evidence. Native
receipts identify the exact candidate SHA/tree and preserve failures. The
existing Linux/QEMU result is six semantic scenarios across five layouts:
30 objects and 2335 cases. Its emulation observations and this new physical
borrowed subset remain separate qualifications.
