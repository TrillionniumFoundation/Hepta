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

The original CI preparation at commit
`cc2a72a4e8f91c1330ed2e67a2398b52f16309b5` completed the seven controls
and all 36 emitter children in run
[47341563417](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47341563417).
Its entire original artifact was read independently: 4,396 files /
61,413,631 bytes, including 3,926 source files / 53,264,476 bytes, all matching
the selected Git blobs and modes. All 72 objects were read and every platform
pair retained identical Core and text hashes. This preparation is not a native
Apple qualification.

The first actual macOS arm64 native gate for that exact prepared bundle failed
after discovery, successful caller compilation and successful native linking.
The sixth command reached dyld and exited with signal 6 before any HIA call.
Its complete stderr reports `missing LC_UUID load command`; independent parsing
of the original 94,040-byte final image confirms that no LC_UUID exists.
The observer had passed `-Wl,-no_uuid` and had not checked UUID presence.

The correction removes that linker option and requires exactly one nonzero
16-byte LC_UUID before direct execution. The original failed image is now
rejected by that check without execution. All original command budgets,
business Core programs, finite callers, direct emitter code and admission
checks remain unchanged. The complete failed run, including all 27 original
files / 2,583,144 bytes, is retained under
`docs/evidence/hia-apple-native-original-failure-20261204/`.
A revised source must create its own immutable prepared bundle and actual
native receipt; the original failed run is never relabeled or overwritten.

The next original native attempt at `7a6cb89` passed both complete ABI
scenarios: 54 returned values through real Mach-O execution. Its third target
was the intentionally wrong-sum program. The process correctly returned 11
and emitted `HIA_DIRECT_AARCH64 case 0 113`, matching the unchanged Linux
negative contract. The Apple stream observer had mistakenly expected 112.
That observer typo is corrected to 113; correct-sum output 112 must be refused
for this negative control.

The complete failed observation remains preserved under
`docs/evidence/hia-apple-native-uuid-observer-failure-20261204/`:
55 original files / 2,814,672 bytes, including all 12 completed commands and
their ECHILD receipts. Independent full-byte/mode/CRC readback confirmed all
three actual final images have a valid nonzero UUID. Five file-only regressions
using those exact originals reproduced one failure and one error in the old
observer, then passed in 1.426 seconds with zero skips after the one-byte fix.
They make no new target-process or full native qualification claim.

The target observer runs on an actual Darwin arm64 host with the existing
Darwin process-group guardian. It verifies the complete immutable prepared
bundle, compiles only the finite C caller, links the exact direct object and
executes the resulting Mach-O directly. Per-command budgets are 30 seconds
for discovery/emission, 35 for caller compilation, 45 for linking and 25 for
execution. The native executable is independently checked for ordinary arm64
Mach-O, the correct platform, exactly one nonzero UUID, PIE, nonexecuting stack
and no writable/executable segment. Every command retains its original intent, full bounded streams,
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
