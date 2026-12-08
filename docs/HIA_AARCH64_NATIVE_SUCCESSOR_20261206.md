# Direct AArch64 development successor of D2

This branch contains an explicit development successor of Hepta D2
`e108c77b530e675364b7f11319d86b83ade7bfec`
(tree `b1fc58ed414737109340bd1595a925f2dcdec637`).
It does not change the selected common D2 / Runtime R3 release tuple.

## Implementation

The HIA selfhost author now has an AArch64 machine encoder. The existing native
bootstrap executes that author to construct an x86-64-hosted compiler which
accepts Core JSON and produces AArch64 objects. Core instruction encoding,
semantic checking and object construction occur in the selected native compiler;
this construction does not use a Python machine emitter, LLVM, an assembler or a
linker for the Core object. The compiler host and the output target remain
different identities.

The selected compiler uses a separate closed manifest profile,
`hepta.hia.program.selfhost-elf-linux-aarch64.v1`, with exact source, executable,
frontend, encoder and packer digests. Its matching-source cold receipt is
explicitly absent. The original x86-64 selection remains unchanged.
The CLI admits AArch64 only with the explicit selfhost backend. Native control
and formatting companions are regenerated together, including the closed reason
12 rejection; reason 13 remains invalid.

The hosted direct AArch64 backend also has explicit AAPCS64 borrowed-byte exports.
It saves register arguments before using scratch registers, obtains further
arguments from the caller stack, preserves a 16-byte frame, admits readonly
overlap, rejects mutable overlap, and checks pointer and length arithmetic before
entering Core. These hosted buffer exports do not imply that the new selected
native compiler accepts foreign-buffer export declarations: its public object
interface still admits scalar exports only.

A typed readonly-call extension validates the complete callee, arity and all
formal types before checking aliases. A repeated mutable parent can serve
multiple readonly formals; any mutable formal in that same-root group is
rejected. Loan production and release retain the original child identities.

## Actual development observations

All rows below describe separately recorded executions. Their denominators are
not combined into a release, installation or hardware qualification.

| Control | Actual outcome | Scope |
| --- | --- | --- |
| Original direct AArch64 development and resource controls | 21 passed | Hosted direct backend and emulator |
| AAPCS64 borrowed-byte controls | 14 passed | Wrapper admission and emulator |
| Original native execution matrix through the HIA A64 encoder | 11 methods passed; 1,964 calls and 317 expected traps | Actual native compilation; A64 instruction emulator |
| Typed readonly-call boundary queue | Same 18 inputs passed | Original native compiler/refusal counters and A64 instruction execution |
| Selected native API / CLI interface | 11 passed, zero errors or skips | Actual sealed native compiler and control/format companions; A64 output execution in emulator |

The final development source inventory contains 8,969 files and 591,743,879 bytes.
Its canonical whole-source digest before and after the native component build is
`63a35bd75c4ae014b46c4a58092c8c3bc727b5db4ed7e2a2f1cd56425853728b`.
The source delta archive is 217,800 bytes,
SHA-256 `9dc63e32716dfdedb221fcb014c3bb3dd6cda798c0052fce8f6e2c00f6d31fc5`.
These counts precede this document and the restored workflow.

The independent development evidence archive contains 1,323 original members,
316,601,944 uncompressed bytes. The compressed archive is 7,091,164 bytes,
SHA-256 `04d04b487deeaa59be99246709c0f5279a8352dad1f4fb2c537fc0f31cdf0615`.
It preserves request identities, stdout/stderr, native images, complete source
inventories, original failures and successor results. Evidence publication is
separate from the source commit.

## Retained failures and explicit limits

The first author launch remains unknown and was not replayed. Its identity and
original acknowledgement are retained; missing remote metadata is not proof that
it did not execute. An earlier generated author exceeded the unchanged 8,192
operation bound and was rejected. A subsequent semantics-preserving literal
folding reduced the author to fit the existing limits. The current typed author
uses 8,178 operations, 1,524 blocks and 127 functions under the unchanged
8,192 / 1,536 / 128 bounds.

The original bootstrap and the first A64 encoder both rejected the shared
readonly-call case. The explicit typed-call extension is a new compiler
capability, not retrospective qualification of either original. Two boundary
fixtures initially asserted incorrect internal counter states; all 18 original
inputs and terminal semantic expectations were retained when those observation
assertions were corrected. Declared SSA roots are distinguished from produced
borrowed children.

The first interface run passed 9 of 10 controls and exposed a real formatter
reason-range defect. The v6 formatter admits the implemented reason 12 and
continues rejecting unimplemented reason 13. The final run executes all original
ten controls plus a direct closed-reason protocol control.

The restored PR1212 workflow retains its original 21 development controls and
native finite Linux AArch64 caller gate on `ubuntu-24.04-arm`. That gate exercises
the hosted direct emitter. It is distinct from native-HIA-produced object
execution and records runner/ISA identity without asserting a physical board.
A later, explicitly pinned consume stage is required for the HIA encoder's own
objects.

This branch does not yet establish an AArch64-hosted native compiler, an ordinary
installed AArch64 package, installed MCP target admission, Android service
ownership, disconnect/recovery, iOS execution, whole-backend refinement or
performance superiority. Those claims require their own unchanged source-bound
gates. Existing D2 release qualifications remain attached to D2.
