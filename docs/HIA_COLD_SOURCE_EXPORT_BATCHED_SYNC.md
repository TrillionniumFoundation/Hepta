# Batched source-export durability profile

This is an explicit component candidate, `current-source-export-batched-sync-v1`.
The retained `cold_source_export.hepta`, its author, the normal source selector,
and every original 60-second export and 180+3-second cold gate remain unchanged.

The complete predecessor has 30 functions, 489 blocks and 1,974 operations.
The candidate has the same 30 functions, 493 blocks and 1,989 operations.
Only `files` and `walk` change. Three exact source substitutions reconstruct
the complete original pseudo source, Core document and HIA assembly. All other
28 complete functions retain their original bytes and Core objects.

## Completion and recovery boundary

The original exporter accepts a sealed `HIASXQ01` request. Mode 0 requires a
new private `source/home/tmp` tree. It has no per-file success receipt, journal,
checkpoint token or resume operation. Starting mode 0 against an interrupted
tree is refused at the existing `mkdirat(source)` step. Mode 1 verifies the
entire requested source domain; a partial tree is not a completed source export.

The only successful public export receipt is the full 128-byte `HIASXR01`.
The native CLI waits for that complete receipt before starting its qualification
clock. Its later full source/export revalidation remains required. The separate
toolchain construction's stage receipts and installed-publication fsync sequence
are unaffected by this component.

The candidate retains every per-file fsync, the complete final traversal,
all directory fsync calls, source and exported-content hashes, no-follow
resolution, owner/mode checks, source stat checks, and final count guards.
For mode 0 it moves a file fsync from immediately after copying to immediately
before closing that file during the final traversal. Every file is synced before
its containing directory is synced, and the output root is synced before the
first receipt byte is written. Mode 1's existing file-close transitions are exact.

An error or interruption before completion still has no successful receipt.
Partial unpublished files must never be accepted as recovery authority.
This candidate makes no guarantee that partial file durability, intermediate
syscall timing or incomplete output directories match the predecessor after a
crash. A caller requiring such a separate per-file recovery contract must retain
the predecessor until that contract is independently qualified.

## Evidence and required next gates

The source controls execute authored transitions without native syscalls.
They check complete source/Core reconstruction, unrelated function preservation,
same-mode audit behavior, fsync and directory failure refusal, count/owner/mode
guards, full sync ordering before any receipt write, and occupied partial-tree
refusal. They do not prove native execution or power-loss behavior.

A recorded unmodified d39 export failed at its original 60-second mode-0 limit.
A separate same-budget trace retained 811 completed file fsync calls taking
29.855037 seconds; the native process accumulated about 25.05 user CPU seconds.
That instrumented failure remains a failure. It motivates this component and
does not establish a candidate speedup.

Before selection, the candidate must be independently compiled from its complete
source, compared with the retained exporter on complete valid/refusal inputs,
and exercise the full current source domain under the original 60-second limits.
A same-source normal preparation, seven-stage reconstruction and full sixty-stage
cold qualification are still required. No component pass transfers a whole cold,
installed rebuild, public default or whole-repository qualification.
