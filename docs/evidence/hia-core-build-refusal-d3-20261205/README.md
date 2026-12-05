# Preserve native Core build refusal diagnostics and exit status

This evidence accompanies a source-only child of D3
`c86e82fc60fc5d9676541b012d08cf9b8cfc761d`, tree
`260d666109eba89507c12b5a8b4a8eb923852a7e`. It fixes two production rejection
paths and records their normal generated outputs. It does not qualify a new
cold build, release, installed package, Worker, or MCP campaign.

## Original failure and first cause

Original D2 Core run **47453318091**, job **145460377429**, reached
`tests/test_hia_core_edit_runtime.py:294` after 56 installed native Core
edit/impact comparisons. The final invalid object-build case reused input
`5.hepta` and changed its final function's entry to `absent`. The installed
`hia build` returned **4**, with empty stdout and stderr; the unchanged public
test requires **2**. The full original 520,949-byte log is preserved in the
archive and already exists as Git blob
`465fa6166afc48d748a0e1a726e529d48f298874` (SHA-256
`22ec1ae595b8a78db321a88569edcbb03e1f4c5e34cf92604aac4344a84ffdc8`).

The absent block produces function-admission status 15. The nominal
constructor's retained outer-function diagnostic adds 65700 and sends status
**65715** through mode **HIAODR01**. Object builds had embedded the private
hash-only presentation module. That module accepted HIAONH01 but rejected
HIAODR01 with ABI status `0xfffffffd`. The constructor consequently took its
I/O failure path and exited 4 before publishing the expected diagnostic.

There is a second independent source defect: the generic `native_status`
label in `hia_core_edit_build_object.S` falls into the special
`source_stat_refused` classifier after checking capacity and ABI errors. This
misclassifies ordinary semantic refusals as I/O failures or filesystem
diagnostics. A single jump to the existing `invalid` label restores exit 2.
The direct filesystem-status entry and its original diagnostics stay intact.

## Product changes

- The private nominal build presentation accepts exactly its two actual
  caller modes: HIAONH01 and HIAODR01. It reuses the original public hash
  helpers, driver-report implementation, and diagnostic tables. Other report
  modes remain rejected before writing buffers.
- The generic native-status branch jumps to the existing semantic-refusal
  path. Success, capacity, ABI, high-word, and direct filesystem status paths
  preserve their original distinct contracts.
- The normal Core adapter author additionally refreshes the existing role-0
  policy pin from the same expanded assembler source and complete object as
  the template. Only the eight existing SHA-256 words change. All original
  author function texts and all other policy instructions remain unchanged.
- Three generated HIA files come from these normal authors. A second run
  produced no changes. The original installed test and its exit-2 assertion
  are unchanged.

The fixed private report is 260,399 bytes of HIA source and compiled to
289,691 bytes with the retained B3 compiler (28 functions, 657 blocks). This
is larger than the old hash-only projection. No source, compiler, node,
memory, time, or admission limit was enlarged; the effect on a complete new
cold and release build still needs its own normal qualification.

## Actual observations

| Observation | Actual outcome | Scope |
| --- | --- | --- |
| Original private / original public / fixed private reference VM | Original private returned ABI refusal; public and fixed returned the same 203-byte diagnostic and identical full output/workspace buffers | Existing VM, actual status 65715 |
| Two new regression methods against original sources | Exit 1; 18 failed subcases, 0 errors | Original failure preserved |
| Fixed source regression suite | 9 methods passed, 0 skipped; 58.279 s | Complete-buffer VM plus literal production assembly status labels |
| Original B3 compile_stage | All three report modules compiled under unchanged 20 s wall / 10 s CPU / 256 MiB bounds | Retained compiler development components |
| Native ABI comparison | 68 actual calls; full input/output/workspace bytes, guard regions and RX mapping before/after preserved; all three mappings closed | Same three compiled report modules |
| Native component process owner | Exit 0, no timeout, leader reaped, ECHILD, no remaining children or cleanup errors | Original owner, 20 + 3 s; child 10 s CPU / 256 MiB |
| Normal role-0 template | Actual reference VM materialized the complete 26,752-byte source/object record, equal to normal assembler output and headers | Generated adapter component |
| Source relation | 2,736 unchanged captured author sources match D3 full Git blobs and modes; original affected inputs also match D3 | Finite author-source closure, not a complete qualified checkout |

The assembly status probe uses the literal production status and exit block
with an explicitly labelled diagnostic stub. It does not run the complete
installed Core checker. Neither the probe nor the retained-B3 component
tests are reported as the original installed build gate passing.

## Files and reproducible readback

`READBACK.json` contains the original and candidate pins, source relationships,
actual observations, and explicit false whole-product qualification fields.
`SOURCE.patch` contains the complete seven-file diff, including generated
outputs. `INVENTORY.json` lists every original archived member's byte count,
SHA-256 and Git blob hash. `freeze_evidence.py` performs a read-only check of
the captured outputs, compiles no code, and executes no native image.

`COMPONENT-ORIGINALS.zip` preserves complete original logs, before/after
streams, all three compile-stage requests/receipts/input/output/image files,
the retained B3 bytes, the complete 68-call raw report, actual owner result,
normal-author readback, original source captures and the candidate sources.
`ARCHIVE.json` pins the full ZIP and all 63 members; every member was read
back with CRC and full-byte equality. Original large CI ZIPs remain separate,
identified by their full-file pins and complete member inventories.

The component owner's original request inherited the local environment.
Its exact bytes remain in private evidence and are hash-bound by the actual
owner result. The public archive deliberately contains a labelled projection
with the environment omitted, not a replacement original request. No public
claim relies on treating that projection as complete original bytes.

All earlier D2 failures remain failures. New source requires normal source
contract and delivery derivation, the unchanged complete cold/release gates,
and the actual installed object-build regression before release qualification.
