# Direct AArch64 Linux owned memory

## Scope and entrypoint

The hosted development backend in
`hepta/hia_program_aarch64_memory.py` lowers verified Core v1–v9 directly
to A64 instructions and a static Linux ELF. The profile is
`hepta.hia.program.direct-aarch64-linux-owned-memory.v1`.
It extends the retained scalar implementation from
`ea7267ecb04888a06ce5de16ff251bc8de6081d7` without changing those ten files,
their ten tests, or their original child limits.

```python
from hepta.hia_program import verify_program
from hepta.hia_program_aarch64_memory import emit_aarch64_memory_executable

core = verify_program(core_bytes)
image = emit_aarch64_memory_executable(
    core, entrypoint="digest", arguments=(97, 3, 0))
```

The emitter consumes immutable verified Core, rechecks its complete identity,
and binds the generated ELF to the Core, inputs and implementation sources.
It implements instruction selection, stack layout, internal calls, scalar
AAPCS64 entry wrappers, startup, abort and ELF layout in Python. Target emission
does not call LLVM, an assembler, a linker, libc or a Core evaluator.

## Owned memory

A buffer or loan descriptor has two machine words: address and byte length.
Internal call arguments, results and parallel block transfers stage both words.
Public entrypoints retain the scalar ABI; foreign borrowed resource entrypoints
remain rejected by Core verification. Each function keeps the original
32752-byte frame ceiling and calls retain the 256-depth bound.

The runtime operations use direct Linux AArch64 system calls:

- Empty allocation returns an empty descriptor and performs no mapping.
- Positive allocation checks the signed object-size ceiling, invokes anonymous
  private read/write mmap, and tests the kernel error range. New memory is zeroed
  by the kernel. A failed optional allocation returns an empty owner and false;
  ordinary allocation aborts.
- Dropping a nonempty owner invokes munmap with its original address and length.
  A nonzero kernel result aborts.
- Byte access checks the index before address formation. Bulk operations check
  offset and count using subtraction to avoid unsigned wrap. Empty spans skip
  pointer formation and all memory writes.
- Copy and move use direction-correct loops. Fill and swap use explicit byte
  loads/stores. All source and destination bounds are checked before a write.
- The four Core v9 u64 little/big-endian load/store operations check all eight
  bytes first. Their bytewise lowering supports unaligned addresses and does
  not assume host endianness.

Borrow and move operations transport the descriptors already checked by the
Core ownership verifier. The backend does not replace that verifier.

## Business workload and independent controls

The qualification consumes the same shipping SHA-256 program and app/engine/
helper module fixture as the native x86 workspace witness. The app owns input,
digest and workspace buffers. Four scalar requests expose every one of the
32 digest bytes. The v9 maintenance edit changes only the existing word-memory
helpers. Both exact Core programs and their three-module source workspaces are
retained in the artifact.

The twelve additional controls cover:

| Control | Actual observation required |
| --- | --- |
| Exact source and encoder | Immutable Core binding, deterministic ELF, independent AArch64 assembler comparison, invalid encoder fields and unsupported domain refusals |
| Host dependencies | Shipping SHA emission with LLVM imports, external processes and VM payload evaluation disabled |
| Complete SHA | Eleven message lengths per version; all 32 bytes compared with Python hashlib after real kernel ELF execution |
| v9 memory | Both byte orders, unaligned words, exact last valid word, short buffers, overflow offsets and SIGABRT refusals |
| Bulk memory | Independent bytearray/VM results, overlap in both directions, zero spans, wraparound offsets and invalid probes |
| Allocation and calls | Real mmap failure under the existing address-space limit, empty/zeroed storage, owner moves, multiword internal returns and parallel owner edges |
| Fresh installed processes | Five isolated processes execute v8, restart v8, v9, restart v9 and rollback v8 against the same eleven saved requests; a corrupted image is refused before entry |
| Actual mappings | Both SHA variants show exactly three mmap/munmap pairs, with no target openat or child process |
| Kernel byte custody | Ptrace stops each real SHA executable before entry, reads every file-backed PT_LOAD byte from its live address, checks permissions and inode, then resumes that same process to its expected result |

Installed replay uses an explicit stdlib loader, anonymous RW-to-RX mapping and
the platform cache-maintenance helper. It hashes the complete stored ELF,
checks all loaded text bytes and executes the real A64 scalar ABI. File custody,
metadata selection and replay framing remain host responsibilities. The
separate kernel-exec and ptrace controls exercise the static ELF loader itself.

## Reproduction

Run on native Linux AArch64 with Python 3.14, jsonschema 4.26.0, clang (only for
the independent encoder oracle) and strace:

```sh
PYTHONDONTWRITEBYTECODE=1 python -B tools/qualify_hia_direct_aarch64.py \
  --executor native --output /absolute/fresh/scalar-evidence
PYTHONDONTWRITEBYTECODE=1 python -B tools/qualify_hia_direct_aarch64_memory.py \
  --executor native --output /absolute/fresh/owned-evidence
```

Each output path must be new and outside the checkout. Both commands require
clean, exact Git source before and after qualification. Native target children
keep 2 CPU seconds, 256 MiB address space and 3 wall seconds. The memory workflow
runs on GitHub's native ARM runner; the retained scalar workflow independently
runs the original ten controls on the same branch. Both preserve complete failed
observations and enforce zero skipped controls.

An x86 source-only check can execute the two source test classes. It cannot
qualify native execution; the full qualifier refuses a foreign host.

## Remaining boundaries

This is a hosted owned-buffer profile. Recursive chains, composites, foreign
borrowed public ABIs, ARM self-hosting, mobile containers and mobile installation
need separate implementation and verification. A GitHub ARM VM identifies an
actual Linux ISA executor, not a named physical board or phone. This lane does
not qualify network disconnect recovery, the final common installation, whole
backend refinement or a performance advantage.

The common x86 release/cold source gate remains separate and unchanged. New ARM
source is not presented as inheriting an older cold campaign's authority.
