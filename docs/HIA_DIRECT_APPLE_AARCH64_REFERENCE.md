# Direct Apple arm64 reference backend

This explicit hosted API constructs ordinary arm64 Mach-O objects for
`aarch64-apple-darwin` (macOS 11+) and `aarch64-apple-ios` (iOS 15+).
It reuses primitive Core v1–v9 lowering from the direct AArch64 reference backend.
No assembler, LLVM backend or C implementation of the business program produces
these objects. The existing Linux selector and complete Linux product are
unchanged.

## ABI and object ownership

Apple's nonvariadic scalar stack arguments use natural widths and alignment,
including adjacent one-byte arguments. The wrapper reads each argument using
its exact 1/2/4/8-byte width. The first eight arguments use x0–x7; all scalar
values are normalized into the internal 64-bit representation. Every nonleaf
frame preserves FP/LR in an aligned frame record; x18 and x19–x28 are untouched.
Frames retain the existing 64 KiB bound and 4 KiB stack probing.

The object has one indivisible `__TEXT,__text` atom. It deliberately omits
`MH_SUBSECTIONS_VIA_SYMBOLS`; directly resolved internal branches therefore
remain valid when the linker places the atom. External calls are aligned BL
placeholders with zero-addend ARM64_RELOC_BRANCH26, PC-relative, four-byte,
external-symbol relocations. Symbol and relocation inputs are bounded and
checked for duplicate ranges, bad call sites and incorrect types.

macOS and iOS have distinct LC_BUILD_VERSION platform records. Ordinary arm64,
arm64e and simulator platforms are not conflated. Runtime imports are named
`hia_apple_rt_abort/calloc/malloc/free/memset/memcpy/memmove`. A finite caller
can supply those symbols without replacing dyld's or the process C library's
allocator. This reference has no variadic, aggregate, TLS, initializer,
authenticated-pointer, foreign-buffer wrapper or machine-plan ABI.

The emitted artifact records the complete Core hash, input hash, selected
input-helper identity, declared source identity and object/text hashes.
Declared identity covers the Apple and base A64 emitters, primitive policies
and both object checkers. The Python interpreter, standard library, import and
filesystem mechanisms remain a trusted host boundary. An input helper's
identity does not establish its semantic refinement.

## Actual controls and native gates

Seven explicit development methods passed, with zero skips, after correcting
two authoring mistakes in the new fixture generator (missing module and an
incorrect helper call). The original refusals and 1-failure/3-error run remain
evidence. The successful run covered 447 returned values and 25 expected traps.
A deliberately widened final-byte stack load crosses an unmapped guard page,
so the width regression is observed independently of the emitter.

The 34 Linux business scenarios are retained at the Core/case level; two
additional Apple ABI scenarios exercise 93 mixed-width calls.
Preparation emits both platform objects in each of 36 fresh processes that
forbid LLVM/x86 backend imports and external compiler/assembler launches.
Each macOS/iOS pair must have identical Core and instruction-text hashes.
Preparation always reports native execution false and passed false.

The first local preparation completed all 36 commands with ECHILD; it retained
3,925 source files / 53,251,035 bytes unchanged. Its original report SHA-256 is
`e03b0a6a1a8ef0edaf36179e402ce648ab6e3c1207b04112c4c4124451c0d8a7`.
This is not an Apple execution receipt.

The target observer runs on an actual Darwin arm64 host with the existing
Darwin process-group guardian. It verifies the complete immutable prepared
bundle, compiles only the finite C caller, links the exact direct object and
executes the resulting Mach-O directly. Per-command budgets are 30 seconds
for discovery/emission, 35 for caller compilation, 45 for linking and 25 for
execution. The native executable is independently checked for ordinary arm64
Mach-O, the correct platform, PIE, nonexecuting stack and no writable/executable
segment. Every command retains its original intent, full bounded streams,
result and terminal ECHILD observation. Source/bundle/tool bytes and physical
identities are reread after all calls.

Native macOS, signed iOS installation, named-device execution, LAN recovery,
common installed-release/MCP qualification and actual mapped-byte proof remain
open until their own original results exist. The current iPhone signing
readiness check found zero valid identities; a simulator or unsigned object
does not close that gate.

## Primary format references

- [Apple arm64 ABI](https://developer.apple.com/documentation/xcode/writing-arm64-code-for-apple-platforms)
- [Apple Mach-O loader format](https://github.com/apple-oss-distributions/cctools/blob/main/include/mach-o/loader.h)
- [LLVM Mach-O format constants](https://github.com/llvm/llvm-project/blob/main/llvm/include/llvm/BinaryFormat/MachO.h)
- [Apple linker ARM64 relocations](https://github.com/apple-oss-distributions/ld64/blob/main/src/ld/LinkEditClassic.hpp)

