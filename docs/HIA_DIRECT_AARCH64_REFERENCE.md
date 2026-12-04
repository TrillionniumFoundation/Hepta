# Direct Linux AArch64 reference backend

This candidate adds an explicit hosted reference emitter for primitive Core v1–v9:
`hepta.hia_program_aarch64_direct.emit_program_aarch64_direct(verify_program(core))`.
The target is `aarch64-unknown-linux-gnu`; the profile is
`hepta.hia.program.direct-linux-aarch64-reference.v1`. Existing backend selection
and the current x86 release/common-candidate pair are not changed by this branch.

The emitter writes A64 instructions and ELF64 ET_REL bytes directly. LLVM, an
assembler and a source compiler do not generate its Core object. It retains the
existing checked Core lowering and changes the machine interface: AAPCS64's eight
public argument registers, stack arguments, 16-byte frames, paired FP/LR save,
A64 arithmetic flags and explicit R_AARCH64_CALL26 relocations. The object writer
checks alignment, distinct call sites, exact symbols, bounded sections and a
nonexecuting-stack declaration. The reference emitter does not use x18 or the
callee-saved x19–x28 registers.

## Identity and verification boundary

Every call independently rechecks all Core functions, including unused private
functions. Machine plans, nominal structured input and foreign-buffer public
wrappers are explicit refusals in this initial profile. A caller-owned
`_VERIFIED_ADMISSION` callable is refused because this profile has no source
binding for that arbitrary replacement.

`implementation_sha256` identifies the declared primitive input policies, A64
lowering/emission, object writer and object checkers using the existing
executed-source binding. The source identity mechanism, Python interpreter,
standard library, import machinery and POSIX I/O remain the stated host trust
boundary; this field is not a claim to identify every byte in the interpreter.

`input_execution_bytes` is a separate immutable canonical report from the
existing primitive input execution scope. It retains selected policies and
actual native helper identities. The scope spans current verification through
the final object and input digest. Package-default checker selection is observed
before admission as well as explicit/pinned selection. The original
`native_semantic_refinement_proved: false` meaning is retained for selected
helpers. Mapping identity does not imply a new all-input semantic proof.

Object symbol and structure checkers now register their executing source
passively. Fresh-process controls modify each checker after the first admitted
object and require the second emission to refuse the drift. Equivalent drift
controls cover JSON decoding and package-default selection.

## Observed development controls

The complete result is retained under
`docs/evidence/hia-direct-aarch64-reference-20261204/`. The recovered exact base
was 2a03549ad6e9a6bf616a182b3888d10bdb2e134b, tree
b18e30cf14f211b24b94ae4122ca40c3ac5132d8: all 8,643 original files, bytes and modes
were checked before new source was applied. The new run observed 8,649 source
files before and after, with identical full inventories.

- 21 test methods passed; zero failures, errors or skipped methods.
- 1,964 returning instruction-emulator calls and 317 expected traps.
- Retained scalar cases, integer widths and overflow, all word orders and
  unaligned offsets, eight-register/stack calls, and hostile caller-register
  clobbers at foreign runtime calls.
- Recursive ownership, each tested payload/header refusal, iterative destruction
  through 4,097 nodes, returned loans across CFG edges and recursive calls.
- The shipping SHA-256 body in bytewise and word-memory forms, all 256 output
  bits for nine inputs in each form (72 scalar digest-word calls).
- Fresh object emission refuses LLVM/x86 emitter imports and process launches.

The emulator is Unicorn 2.1.4; the independent instruction decoder is Capstone
5.0.6. These are development controls, not Linux process execution. No physical
device, installed-release/MCP path, loaded-machine-code proof, LAN recovery,
self-hosted ARM compiler, whole-backend refinement, or performance advantage is
claimed by this evidence.

## Remaining release gates

AArch64 Linux needs an actual target C ABI caller, final linked ELF inspection
and target execution tied to the same frozen source. Physical Linux AArch64,
Android arm64 and iOS installation and disconnected-LAN recovery are separate
device gates. The common d749/2a x86 package qualification continues independently
under its original job ID and budgets. A source-only AArch64 candidate cannot
close those release or device gates.

## Native Linux finite gate

`tools/qualify_hia_aarch64_direct_linux.py` freezes 34 scenarios before emitting
objects: the retained 17-case ABI values plus register/stack and parallel-edge
calls, all 162 word-value cases, 24 word traps, eight-slot chain/returned-loan
cases and both shipping SHA-256 forms. Two additional negatives require wrong
results and unreleased owners to be detected. There are 354 expected successful
ABI calls. Every target object is emitted in a fresh process that forbids LLVM,
the x86 emitter and external tool launches.

GCC is used only for finite C callers/runtime and GNU ld only for final linking.
The workflow `hia-aarch64-direct-linux.yml` runs the native gate on
`ubuntu-24.04-arm` and preserves the complete commands, Core/object bytes,
C caller, final ELF and source inventories. This is a hosted virtual target,
not the physical-board gate. Local `--prepare-only` produced all 34 objects and
left the native PASS flags false. A real target result is required separately.
