# Selfhost capacity: minimal next module candidate

**Status: read-only proposal. Nothing in frozen Hepta 89028d51 was changed or newly qualified.**

## What actually limits growth

Fresh native B1/B2/B3 and a separate static inventory agree: 125 functions, 1470 blocks, 8136 instructions. The profile admits 128 / 1536 / 8192, leaving 3 / 66 / 56. These are compiler-input limits applied to the compiler's own HIA source. Dividing the Python authoring files does not help: generate_hia_selfhost.py concatenates SOURCE fragments and lowers one document.

The workspace is densely laid out. Function records end exactly at the block table; block records end exactly at the SSA table; the 12000-entry relocation table ends at the 128x128 call graph. Names and exports occupy later regions through byte1016592. Merely changing MAX_FUNCTIONS/MAX_BLOCKS also misses native-source literals128/1536 and narrow private-state invariants. Current support remains bounded per compiled image; workspace module materialization does not remove the final compiler's limits.

Sources: tools/generate_hia_selfhost.py:38-54,140-150,254-267,391-394,810-842,973-1000,1777-1812,1826-1857,2224-2240; tools/hia_selfhost_limits.py; docs/HIA_CORE_WORKSPACE_PIPELINE.md.

## Smallest concrete first module: keyword data

The exact f33 keyword function occupies **584 instructions and49 blocks**, has no direct callees, and is called only by f30/next_token. Its static keyword inventory has98 entries, IDs300..397. Its generated comparison ladder grows whenever the inventory grows.

Move the inventory into a separately compiled **HIA initializer image**, and replace f33 in a new semantic-core variant with a compact length-bucket/full-byte lookup. Pass the already-live workspace from f30; use the existing get/f37 helper. Keep next_token, decimal, identifier/name checking, CFG replay, effect/loan checks and original source lengths unchanged. Keep f34/match: it has other callers and is not owned by the keyword function.

Use the currently unassigned workspace tail, not larger compiler limits:

- Existing explicit-export region ends at1016592.
- A64-byte version header,33 length-bucket descriptors of16 bytes, and98 records of48 bytes occupy5296 bytes.
- Each record preserves length, token ID and four complete little-endian64-bit keyword words.
- Proposed region: [1016592,1021888), inside the existing1048576-byte workspace;26688 bytes remain after it.
- Keep the existing32-byte keyword length policy, even though the longest current keyword is20 bytes.

The initializer must emit only this region and use bounded helper chunks so it also respects the existing2048 SSA-names-per-function limit. These are proposed layout/data counts, not claimed compiled component sizes.

A new explicit HIA packer/controller makes two fixed native calls: table initializer, then semantic compiler on the same private workspace. Clear scratch before initialization and preserve the table between these two calls. Existing packers already provide source-pinned multi-image composition and native relative-call fixups; their default profiles should not be changed. The current core-json adapter's scratch clear between stages must not be copied unchanged after the initializer.

Before adding the generic lookup and entry checks, the accounting is7552 instructions /1421 blocks; replacing the same function can keep125 semantic functions by reusing get. The concrete acceptance equations are:

- 7552 + new lookup/entry/call-site instructions <=8192.
- 1421 + new lookup/entry blocks <=1536.
- 125 + extra semantic functions <=128.

The584 transferred instructions are not a measured net saving. Actual lowered counts must establish the new reserve. This first step primarily releases instruction and block budget; it does not abolish the per-image function ceiling.

Suggested new files, in a separate next candidate:
selfhost_keyword_table.hepta, selfhost_keyword_core.hepta, selfhost_keyword_bundle_packer.hepta under examples/hia_bootstrap; generate_hia_selfhost_keyword_modules.py, build_hia_selfhost_keyword_bundle.py and qualify_hia_selfhost_keyword_bundle.py under tools.

## Three semantic risks that must be qualified

1. **Exact lookup semantics.** Preserve token IDs, full-byte/length matching, unknown inputs, quoted and contextual names, and all source offsets. Retain existing keyword fixtures and the independent Core reference. A table/version identity is not permission to skip semantic checks.

2. **Workspace ownership and lifetime.** Check maximal export/name/loan/relocation extents against the reserved region. Keep input, output and workspace disjoint; verify initializer writes and subsequent table preservation. Reject absent/wrong initialization. Existing multi-image adapters clear scratch between stages, so this new shared-region initialization protocol must be explicit.

3. **First refusal and replay.** Preserve scanner state words0/8/16/24/32/40/120, original first-error behavior and repeated CFG scans. discover_blocks intentionally skips operand lines; moving all lexing ahead of it can change which error appears first. For this reason the initial proposal only moves immutable keyword data and keeps the current scanner/control flow.

## Admission and claims

Bootstrap all new components from a fresh matching-source cold compiler for the independent candidate, not a renamed890 receipt. Retain source/image/packer manifests and original owned-process budgets. Run real native successor compilations of initializer, semantic compiler and packer, requiring stable second/third-generation component and bundle bytes plus the modified-source witness. Preserve the original semantic/capacity/refusal matrix and180+3 qualification budget.

This proposal does not create an arbitrary-module linker, expand user-program limits, qualify a release, complete whole-product selfhosting or prove compiler correctness.

Existing mechanisms to reuse:
tools/generate_hia_core_json_cli.py (two-image packer);
tools/generate_hia_core_workspace_pipeline.py (explicit image caps/call fixups);
tools/build_hia_core_workspace_pipeline.py (matching-source cold and image custody);
tools/hia_selfhost_keywords.py (exact keyword fixture and independent reference).
