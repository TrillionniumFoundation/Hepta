# Direct AArch64 Linux scalar backend

The new development entry point is
**hepta.hia_program_aarch64_native.emit_aarch64_executable**.
It takes an immutable, independently reverified VerifiedProgram, an explicit
public entrypoint, and an exactly typed argument tuple. It emits a complete
AArch64 Linux ELF64 executable and its exact text bytes.

The encoder, Core lowering and ELF writer are new implementations. They invoke
no LLVM code generation, assembler, external linker, C source generator, libc
runtime or hosted evaluator. Clang is used only as an independent test oracle
for instruction bytes.

## Implemented domain

The profile is **hepta.hia.program.direct-aarch64-linux-scalar.v1**.
Primitive Core v1 through v9 use the same existing semantic verifier. Integer
types i8/u8 through i64/u64, isize/usize, booleans and unit are implemented.
The closed scalar opcode inventory includes checked and wrapping arithmetic,
division/remainder, shifts, casts, bit operations, comparisons, booleans,
selection and calls. Blocks use staged parallel argument transfers so that
backedge permutations retain SSA meaning. Internal functions can return multiple
scalar values. Explicitly exported Linux AAPCS64 wrappers accept at most sixteen
scalar arguments and one scalar or unit result.

The backend uses fixed stack slots, preserves x29/x30, never touches the
platform register x18, probes frames in 4 KiB steps and caps each frame at 32752
bytes. Public entrypoints supply a finite internal-call-depth counter. Local
branches are resolved after the complete text is known; unresolved or
out-of-range targets fail admission. Text is bounded to 16 MiB, subject also to
the existing complete ELF byte bound.

The executable contains a read-only header segment, a read/execute text segment,
a nonexecuting stack declaration, and complete static symbols. It has no dynamic
loader, shared-library imports or writable executable segment. The entry stub
calls the selected wrapper, writes the full result as one little-endian 64-bit
word, and exits zero. Checked failures and explicit Core traps deliver Linux
SIGABRT. Failure to write the complete result exits 74.

    from hepta.hia_program import verify_program
    from hepta.hia_program_aarch64_native import emit_aarch64_executable

    core = verify_program(core_document)
    image = emit_aarch64_executable(core, entrypoint="answer", arguments=(35,))
    # image.elf_bytes is the complete static Linux executable.
    # core_sha256 and input_sha256 bind the admitted Core inputs.

This API is separate from the existing installed x86-64 MCP target contract.
It does not silently add ARM support to that contract.

## Qualification

Run on native Linux AArch64 from a clean source checkout:

    python -B tools/qualify_hia_direct_aarch64.py \
      --executor native --output /absolute/new/evidence-directory

The command checks both the OS/ISA observation and the executing Python ELF's
machine field. It has no emulator fallback. Skipped controls prevent a passing
receipt. Every generated Core input, executable, per-call observation, unittest
log, implementation digest, source commit and tree identity is retained.

The tests compare actual AArch64 ABI calls against the existing independent
Core interpreter across all integer widths, boundary values and traps. They
also execute complete ELF files through the kernel with an empty PATH, check
sixteen-argument/dirty-high-bit ABI behavior, exercise tuples, recursive calls
and parallel backedges, and compile the same scalar program as primitive Core
v1 and as HIA assembly v6/v7/v8/v9. Child execution limits are two CPU seconds, 256 MiB address space and
three wall-clock seconds.

A separate ptrace control stops a newly exec'd ELF before its first instruction.
The parent reads every file-backed PT_LOAD byte from the child's procfs memory,
compares it with the exact emitted file, checks mapped permissions and file
inode, resumes that same process, and verifies its result. This is actual kernel
loading evidence, separate from ELF structure inspection and the callable text
mapping controls.

The workflow uses GitHub's **ubuntu-24.04-arm** label, documented as an ARM64 Linux
hosted runner. This is an actual AArch64 Linux virtual machine, not evidence of
an owned bare-metal device. The receipt names the observed host and GitHub run.
A workflow in queued or failed state is not a qualification pass.
References: [GitHub hosted runner inventory](https://docs.github.com/en/actions/reference/runners/github-hosted-runners),
[Arm A64 instruction reference](https://support.arm.com/documentation/111108/2025-12/Base-Instructions).

## Existing Darwin instruction observation

The separately retained
**evidence/hia-direct-aarch64-darwin-20261202/encoder-diagnostic.json**
records 4,655 successful native instruction cases on the configured
MacBook-Pro, plus sixty instruction words matching an independent AArch64 Clang
assembler. The encoder source digest is included. The corresponding diagnostic
script is retained unchanged; to replay, copy that script and
**hepta/hia_machine_aarch64.py** into the same fresh directory and execute the
script with native Darwin arm64 Python.

That observation validates instruction encoding on Darwin. It does not qualify
a Linux ELF, a Core lowering, an Android application, an iOS application or
network recovery.

## Remaining target work

This is a hosted scalar backend with an explicit closed domain. Owned buffers,
borrowed memory, fixed-width memory operations, recursive owner chains,
composite lowering, public foreign-byte ABI, machine plans and a native ARM
self-host compiler remain outside it. An unsupported operation anywhere in the
program is rejected before an image is returned, including private functions.

Android and iOS need their own runtime/ABI/container integration, installation
and actual named-device evidence. They also need independent LAN disconnect and
recovery tests. This change does not close those gates, establish complete
Core-to-machine refinement, or claim a performance advantage.

The older saved HIA numeric-owner/cross-object author scripts are being assessed
as a later self-hosting path; they are not used as an unverified fallback by this
implementation.
