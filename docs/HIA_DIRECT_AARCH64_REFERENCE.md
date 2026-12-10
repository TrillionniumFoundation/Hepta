# Direct Linux AArch64 reference backend

## Current Core integration

This source integrates the retained A64 reference backend from
`7c8ab109a90ef91361fef325013355bfa8e96462` with the current common Core checkout.
The instruction encoder, scalar lowering, object writer, 21 development controls and
34 native scenarios retain their original complete source. The two shared
object checkers retain the same passive executing-source registration used by
that reference backend.

Both architectures use this checkout's primitive Core verifier, ownership
rules, input identity and fixture authors. The AArch64 workflow therefore also
triggers when shared Python, Core fixtures, finite target C runtimes or project
metadata change. Its original development and native run bodies, 15/20-minute
job limits and per-command native limits remain unchanged.

The explicit Python API remains a hosted reference route. Current-source
development controls and object preparation are recorded separately from the
historical observations below. Actual target execution still requires a new
receipt on the selected immutable revision.

### Current integration observations, 2026-12-05

The integration starts at common Core commit
`f6acf5aa334bfe6d1559974fd4249819c4142932`. The complete original two-module
command passed all 21 test methods with zero skips in 17.964 seconds. The
standalone owner observed exit zero, no timeout, no remaining children, ECHILD
and an absent process group. All 8,915 source files retained identical bytes
and modes across the run. The first execution also passed its 21 methods, but
its audit wrapper failed during the final process readback; that failure is
retained separately and is not used as the completed owner receipt.

The original qualifier with `--prepare-only` then constructed all 34 objects
in 21.338 seconds. It retained the 354 positive-call expectations, 25 trap
scenarios and two negative scenarios; all 34 fresh emitter commands completed
under their original 30-second limits. Full source inventories again matched.
The qualifier explicitly returned `status: prepared-only`,
`preparation_controls_passed: true`, `passed: false` and
`native_linux_execution: false`. These observations do not record native ARM
execution. Documentation was subsequently updated to record these results;
the tested implementation, fixtures and test bodies were unchanged.

The retained native CI job remains required on the new commit. Native CLI/MCP
target advertisement, a self-hosted ARM compiler and mobile installation are
separate release gates.

## Explicit reference API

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
functions. Machine plans and nominal structured input remain explicit refusals.
The current emitter additionally admits explicitly declared immutable borrowed
byte exports through the separately checked AArch64 byte ABI profile. That
profile has bounded extents and ranges, requires a closed ABI, and refuses
mixed nominal or scalar export declarations. These source extensions do not
transfer the historical native qualification to the current revision. A caller-owned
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

## Historical development controls

The original result is retained in the
[historical reference source](https://github.com/TrillionniumFoundation/Hepta/tree/7c8ab109a90ef91361fef325013355bfa8e96462/docs/evidence/hia-direct-aarch64-reference-20261204).
The recovered exact base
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

This current integration needs an actual target C ABI caller, final linked ELF
inspection and target execution tied to the same frozen source. Physical Linux AArch64,
Android arm64 and iOS installation and disconnected-LAN recovery are separate
device gates. Current x86 compiler, package and runtime qualifications retain
their own source identities and budgets. This AArch64 development qualification
does not close those release or device gates.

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


## Historical branch consolidation, 2026-12-10

The complete original branch
[e79fb8b4c35cb6f5e3459cdf888c1dad0b1958e3](https://github.com/TrillionniumFoundation/Hepta/tree/e79fb8b4c35cb6f5e3459cdf888c1dad0b1958e3)
is retained as a real merge parent. Its 30 changed paths were reviewed in full.
Nine implementation, object-checker, fixture and qualifier files already have
exactly the original bytes. Current workflow triggers and the current verified
byte-export and atomic object-publication extensions remain in place.

The original native evidence is available at its immutable
[evidence directory](https://github.com/TrillionniumFoundation/Hepta/tree/e79fb8b4c35cb6f5e3459cdf888c1dad0b1958e3/docs/evidence/hia-direct-aarch64-native-20261204).
The complete original archive, all 904 regular files, and 3,920 original Git
source blobs were read again. The complete original inspection program was
executed with only its working-root constant relocated; its full AST inverse
was checked. Its 101,925-byte independent readback was byte-identical, with
SHA-256 aba65d69addd4b3e9840d657a5a7bb696d700299cd2649786dc67e06f825a85f.

That historical readback retains all 140 commands, 34 native scenarios,
354 successful ABI expectations, 25 traps and two observer negatives from
source 7c8ab109a90ef91361fef325013355bfa8e96462. The original failed preparation,
workflow-syntax failure and development records remain in the merged history.
The current tree uses this consolidated reference instead of copying those
18 historical process artifacts into the active release sources.

This consolidation executed zero new native ARM processes. Current-source
native ARM, installed-release, mobile and physical-device qualification remain
open. The complete source-path dispositions, exact emitter forward/inverse
splices and historical reinspection identity are in
[HIA_AARCH64_HISTORY_MERGE_20261210.json](HIA_AARCH64_HISTORY_MERGE_20261210.json).


## Retained native HIA AArch64 finite execution

A second original evidence branch records native HIA Core objects executed on
Linux AArch64 in Actions run 47636312293 on 2026-12-06. The immutable
[complete evidence](https://github.com/TrillionniumFoundation/Hepta/tree/ef25e30aa5ac86329804ece762384a460569d744/docs/evidence/hia-aarch64-linux-original-run-47636312293)
and its exact workflow are preserved by a real merge of that branch.

The target consumed the original batch of 34 Core objects. It compiled the
finite C callers and linked them to those objects, then observed all 354
positive calls, 25 expected traps and two refusal controls. It ran 106 commands
under the original per-command and 20-minute workflow limits. It did not
recompile Core on the target.

The complete original independent reader has now been rerun unchanged against
the full retained archive. All 23 outer archive members, the complete original
ZIP and tar, 414 prepared files, 424 raw command records, and all 34 ELF
relationships passed. Both complete CSVs are byte-identical. The report is
identical apart from the reader's newly measured elapsed time.

This reread checks all 4,028 recorded source-input projections and the complete
8,976-row historical before/after source inventory. It does not newly read the
original 591,800,546 source bytes or execute target code. The current source
does not inherit installed-release, MCP, LAN, mobile, physical-board or general
backend qualification from that historical run.

The one added workflow is a historical consumer fixed to source
f1defcc186dbc44e87307be0b6e5a3b75ca95f68 and the original prepared object archive.
It remains available in the merged history alongside all 13 evidence paths;
the active workflow tree is kept for current-source gates. Its complete
review and the new retained-byte reinspection are indexed in
[HIA_AARCH64_NATIVE_FINITE_HISTORY_MERGE_20261210.json](HIA_AARCH64_NATIVE_FINITE_HISTORY_MERGE_20261210.json).
