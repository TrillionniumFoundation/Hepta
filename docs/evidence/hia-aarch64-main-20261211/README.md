# Bounded AArch64 qualification, 2026-12-11

This directory retains the final successful observations for the explicit Linux AArch64 hosted object profile and a read-only review of existing exact-source Mac/Android scalar evidence. These are finite observations, not whole-language, ABI, backend-refinement, hardware-attestation, or self-hosting proofs.

## Linux AArch64

The six positive finite fixture groups executed under QEMU Linux user emulation, totaling 467 cases. The independent Clang assembler comparison checked 34 instruction/relocation groups. COMMANDS.json retains the actual argv including caller compile and linker flags. The HIA object producer ran in a fresh process with external assemblers/compilers and unrelated LLVM/x64 imports blocked. Clang only built the independent caller and encoding control. SOURCE_IDENTITY.json names the declared source closure; every listed current production file was rehashed and matched before publication. The full original external report digest is in OBSERVED.json.

SOURCE_TERMINAL.json and source-tests.stderr retain the authoritative final successful 71-test source/integration gate. Earlier development attempts are not represented as passes. The production source closure had not changed since the successful QEMU run. The source gate includes the public API and CLI selections for all three explicit profiles while preserving the x64 default. No physical ARM execution of the wider Linux profile is claimed.

## Existing common-source Mac and Android scalar observations

The PR1265 reviews are bound to e500b0d063e21947c757659761c9358dfc338571 and Git tree 7da616f0498e5f88f5fe4c6da640acf0777b7339. An independent git archive SHA256 map matched all 2952 source files on each retained host. Both raw archives were read to EOF with gzip CRC validation and every regular member was checked against its retained inventory. The original durable native jobs were confirmed successful and complete. This review did not rerun either consumer or modify the phone.

For each platform, the review independently recomputed all 868 scalar results with modular arithmetic and checked the complete raw return/register records for 11 programs, the object and linked text, and before/after actual loaded text. Mac observed RX mapping permissions; Android did not observe loaded mapping permissions. FP/SIMD preservation and the whole ABI remain unproved. The Android observation was one phone executable invocation with cleanup of its own temporary directory, not an application deployment.

These retained hardware observations belong to the unchanged narrow scalar producers at the exact PR1265 source tree. They do not qualify the broader Linux v1-v8 lowering, a full installed release, this candidate's entire source tree, a general device fleet, or universal machine-code portability.
