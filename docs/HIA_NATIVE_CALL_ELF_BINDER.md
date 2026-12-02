# Native binding of a pure call closure's complete ELF bytes

The pure-call native verifier now requires a fourth source-bound HIA component:
`safe_core_call_binder.hepta`. This component consumes the complete retained
relocatable object and final ELF shared image. It validates their binding before
the native instruction decoder or call projector can use any function or call
target. The native path has no hosted ELF fallback.

This is a bounded development profile, not installation or adoption authority.
The package recipe, HIA Core-closure subject wire, complete native proof
coordinator and worker replay must still be connected in one newly derived
release before the workspace MCP milestone closes.

## The admitted profile

The profile is
`hia.safe-core.pure-acyclic-calls.native-canonical-elf.x86_64.v1`.
It admits little-endian ELF64 for AMD64, 2–8 Core functions plus one public
wrapper, up to 65,536 text bytes, 128 object relocations, and 8 MiB per complete
ELF. Every private function has an explicit, nonempty symbol extent. The ordered
extents partition the entire text exactly.

The new profile requires canonical section and symbol order. This restriction
is explicit and does not widen or replace the existing scalar ELF wire. The
object has exactly seven sections; the final image exactly eleven. Every section
type, flag, link, info, alignment and entry size is checked independently.
Payloads must be bounded, correctly aligned and nonoverlapping. The complete
section table must end at the end of the supplied file. There are no NOBITS
sections or extra program headers.

The final image has exactly six program headers: read-only metadata, RX text,
one RW page, PT_DYNAMIC, a nonexecutable GNU stack, and GNU RELRO. File offsets
equal virtual addresses in this profile. The read-only segment covers the
header and metadata, the RX segment covers all text, its zero alignment gap and
the complete 16-byte abort PLT, and the RW page contains only the fixed dynamic
table plus one GOT word before its zero-fill tail.

The dynamic authority is closed. There are exactly twelve unique tags and one
terminal null; the only needed library is `libc.so.6`; binding is immediate.
The dynsym has only a null row, the undefined abort symbol, and the exact public
wrapper address and size. The HIA code validates the SysV hash, computes the
export's GNU hash, checks the fixed GLOB_DAT relocation, requires an initially
zero GOT, and validates every byte of the indirect PLT. Startup hooks, additional
dependencies, lazy binding and unreviewed tags are refused.

## Binding actual instructions

The HIA binder does not emit product instructions or accept a producer symbol
map. It copies the actual unresolved object text into its own bounded scratch
buffer. Each relocation must be an E8 call with a zero rel32 field, the admitted
PC-relative relocation type, addend -4, and an exact internal symbol start or
the single abort import. Relocation offsets must be unique and bounded.

It applies the independently calculated displacement to that scratch copy,
then compares every text byte with the supplied final image. A nonrelocated
byte must match too. The resulting inventory contains the complete actual text,
all function extents, every call target, the entry, RX geometry and GOT address.

A consistent change to both the object and final private function can pass this
structural binding. It still has to pass the separate semantic proof. The
controls deliberately bind such a wrong callee and then show the HIA native SAT
proof refuting the original Core-to-machine claim. Structural binding is never
reported as all-input semantic equivalence.

## Native proof and actual loading

`validate_native_call_artifact` now requires this exact native binder type in
addition to the native decoder, machine call projector and CNF/SAT component.
Its source identity includes the binder's adapter and native source/image.
Its role inventory reports complete ELF binding as native; Core admission and
closure transport, image selection, obligation orchestration, evidence
retention and the loading/mapping observer are still hosted.

With `native=True`, the loaded-byte observer performs a fresh native proof and
fresh native ELF binding, compares those bindings, then reads the sealed file,
actual executable mappings, every function, full RX extent and resolved abort
GOT. The hosted observer still performs those OS reads; this change does not
mislabel it as an HIA loader.

All native controls install a profile guard that raises if the hosted
`hia_safe_core_calls_elf` parser or binder runs during the actual native
operation. The prior guards against Z3, hosted symbolic execution and hosted
Core execution remain active. Fixture creation and independent comparison are
explicitly outside that guard: they use the reference object emitter and the
retained actual HIA linker in its VM. These are development fixtures, not a
claim that the production emitter/installer has become native.

## Physical component evidence

The retained report is
[hia-native-call-elf-binder-rog-20261202.json](receipts/hia-native-call-elf-binder-rog-20261202.json).

ROG ran system Python with `-I -S -B`; all 19 controls passed with no skips and
no Z3 imports. The new binder's generated HIA source is 157,292 bytes, SHA-256
`da94352228c4aa6e91552c7f13c961f104adb29168cb8e374d7f8b71b875adb3`.
Its native image is 232,826 bytes, SHA-256
`27065f162ec6a3fdbeb4efca8004e8fa9e20db9d8d8315baeee0641e4b5c213b`.
The compiler is the separately admitted original-83 B3, SHA-256
`acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`;
this is not a D2/common-release qualification.

The suite covers real repeated and nested calls, all four unsigned widths,
callee branch/abort behavior, and the eight-Core-function binder bound.
Negative controls mutate the full ELF headers and extents, section alignment
and authority aliases, every function extent and symbol role, wrapper dynsym,
hashes, GOT, PLT, dependencies and dynamic tags, each program header's memory
authority, every relocation and nonrelocated text, and native request bounds.
An absent native binder fails closed.

The existing native proof suite retains all 195 semantic queries, three native
SAT refutations, wrong-target, return-slot, saved-register, alignment, vector
alias, recursion and cycle refusals, actual 256 ABI calls, full RX comparison
and private-callee COW refusal. Ten additional raw native-frame controls reject
invalid executed register operands or opcode selectors. The frame layout is
pc, opcode, size, a, b, c. These tests do not grant third-party decoded frames
authority; the product proof always consumes a fresh native decoder frame over
the independently bound actual bytes.

Intermediate failures remain in the report. The first section-overlap guard
accidentally reused the outer section counter and refused positive inputs; a
distinct local fixed it without removing checks. The new operand test initially
used the size field as the opcode field; reading an actual native frame located
and fixed that fixture bug. No budget, original obligation or refusal gate was
relaxed.

## Reproduction and service boundary

The existing component qualifier now builds all four HIA images and requires
all 19 controls. It still requires exact clean checker and compiler checkouts,
the original native cold report and generation index, original compiler custody
admission, the original 20-second native compile deadline, and complete
before/after source/compiler checks.

The CI workflow still runs the exact D2 compiler source through its original
180+3 cold gate before these controls. The predecessor's native CI run
46942364931 failed at that original native-owner gate and skipped component
execution; its complete artifact 15638529146 has SHA-256
`eae7e9646b06a03c66b94bf1a1db7fbda2725369c32a2ccf8a517a1fc2fb17be`.
A physical component pass does not erase that failure.

The next service integration must derive Core closure metadata inside HIA,
marshal all function and relocation rows, retain and replay all five obligations
for every internal function and wrapper, bind those exact source/image members
into the same installed distribution, and then run the actual workspace
consumer through all MCP tools, conditional adoption, restart, old-request
recovery and rollback. The existing required-proof HOLD remains until that
installed chain succeeds.
