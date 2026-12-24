# Exact Hepta #1549 whole tracked HIA source inventory

Source-only experiment on immutable Hepta commit
`50fa70272c8f5528172b644b21d3d5630890e451`, tree
`7525e5bbc2edd81efe5c127950244954aa06df04`. Both Git's tracked-file list and
tree inventory agree: 458 regular `.hepta` paths (57,485,743 bytes; 451 unique
source blobs). Every actual worktree source digest is compared with its Git
blob, and the original stock hosted intake is called for every path. Text
assembly uses `assemble_program` (including original Core verification).
JSON primitive/composite uses `verify_program`; no format is reclassified as
a successful parse using static text inspection. The exact original source
guard runs before and after.

**Actual outcome:** all 458 sources stock verified; no original intake
refusals, timeouts or unexpected exceptions. There are 399 hia-asm.v1, six
hia-asm.v2 and 53 JSON files. There are no unidentified fragments or
non-program documents among these exact tracked `.hepta` files; the four
files in docs are historical executable-source evidence, not prose-only
documents. The documented `negative.hepta` is intentionally behaviorally
different from its intended baseline, while its Core/type admission is
explicitly expected to pass in the original README; this is **not** a proof
of equivalence or functional correctness. No source is edited.

Actual checked Core counts: v1=7, v3=1, v5=1, v6=14, v7=3, v8=342, v9=90.
Five composite inputs actually undergo the stock elaboration/admission
(v1→v6: 3; v2/v3→v7: 2), and 451 distinct canonical Core digests occur.
The 458 path occurrences contain 12,043 verified functions, 174,103 blocks
and 1,017,680 operation occurrences (not unique semantic instructions and
not machine-code counts).

| Tracked class | Files | Verified functions | Blocks | Operations | Bounded pure emit eligible |
|---|---:|---:|---:|---:|---:|
| Current bootstrap sources | 316 | 9,436 | 139,994 | 824,326 | 0 |
| Experimental/historical | 71 | 2,188 | 30,841 | 177,078 | 0 |
| Ordinary examples | 26 | 110 | 232 | 914 | 10 |
| Test fixtures | 24 | 192 | 1,757 | 9,180 | 3 |
| Formal fixtures | 13 | 20 | 34 | 213 | 3 |
| Benchmark fixtures | 4 | 4 | 44 | 128 | 3 |
| Historical docs evidence | 4 | 93 | 1,201 | 5,841 | 0 |

Three actually admitted hosted source programs exceed 8,192 operations:
`agent_response_schema.hepta` (10,514), `agent_verify_response_schema.hepta`
(8,597) and `mcp_input_diagnostic.hepta` (8,425), all under
`examples/hia_bootstrap/`. This confirms a hosted-source inventory
boundary, not native selfhost compilation or installed service acceptance.

**Bounded direct object-only generation:** 19 eligible ordinary scalar
source files satisfy the explicit pure operation/type allowlist, at most 64
total Core operations, and no external effects (pure trap is allowed). The
stock x86-64 and Linux AArch64 direct emitters each successfully generate 19
objects in memory, with independent ELF64 ET_REL architecture and exact
machine text verification (38 objects total). Exact object/text SHA-256,
extent, symbol export names and relocation-section byte counts are recorded.
There are zero target invocations and no emitted object files persisted.
Bootstrap, owner, resource, loan, install, historical and experiment
paths are deliberately excluded from machine emission even if structurally
small. All were still checked through the bounded source parser/verifier.

This is not complete native language implementation coverage, formal
semantic soundness, NDU performance, universal Rust/C++ superiority, full
AArch64/Windows/mobile ABI qualification, production install, or absolute
safety. Source verifier acceptance is not execution or behavioral validation.
The 38 finite object outputs are not loaded and do not establish target
runtime behavior.

Reproduce in a clean exact source checkout with a fresh external output path:

```sh
python3 -I -B audit_tracked_hia.py --hepta <exact-clean-Hepta-1549> \
  --output <fresh-external-output>
```

The report is actual deterministic path-level observations compressed
losslessly, not a source snapshot or generated object bundle. The summary
records its exact extent and digest. Any future source pin mismatch is a
refusal, not permission to widen this audit.
