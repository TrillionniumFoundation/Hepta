# Put compaction: original capacity failure and finite successor controls

This capsule preserves the original acac capacity failure, the independent 098 source/Core VM run, and the eeb9 persistent regression run. It does not qualify the complete native selfhost or Worker pipeline.

| Exact source | Original outcome | Scope |
|---|---|---|
| acac3d05 | HOLD, 8,226 instructions exceed the unchanged 8,192 limit | Normal author/render count; original failure retained |
| 098aade8 | PASS, 127 functions / 1,526 blocks / 8,185 instructions | Normal document/render/roundtrip, 2,744 put comparisons, 702 comparisons at the 13 fixed emit sites, four original Core VM methods |
| eeb959a4 | PASS, six methods / zero skipped | Two persistent VM regressions plus the same four original methods; all seven original test methods remain unchanged |

The remaining source-author capacity is one function, ten blocks and seven instructions. The VM comparisons use sufficient evaluator budgets. They establish observed complete-byte, ordered-prefix and first-fault agreement in the recorded cases, not identical step counts or arbitrary small-budget behavior. No native image or Worker was executed in these gates. Root's independent SMT model is separate.

## Complete originals

ARCHIVES.json records 65 acac/098 parts and 27 eeb9 parts. Each part is standard base64 with one trailing newline; decode parts in offset order for each archive. Verify every encoded and decoded byte count/SHA256, then the full archive SHA256. Parts are stored under parts/.

- acac/098: 2,899,624 compressed bytes, SHA256 0bda6ba59414430cb5d3d9f35de4f1ee6ec1868d87faec0980b7715fca9eec91; 123 original files / 48,820,244 expanded bytes.
- eeb9: 1,206,692 compressed bytes, SHA256 c6b152ee533fa2316fb1c7de9ab6e0fb4ec6f704f84f898bfde9d759423549fb; 59 original files / 16,732,872 expanded bytes.

ACAC-098-MEMBERS.json and EEB9-MEMBERS.json contain every archived name, original locator, mode, byte count and SHA256. The original preservation jobs read back all members. This publication fetched all 92 parts from Git, verified them, reassembled both archives and matched the complete original hashes. Small result/terminal/log originals are also available directly in acac-hold/, 098-success/ and eeb9-success/.

PUBLICATION-RESULT.json is the original archive preparation result; SUMMARY.json is a convenience projection. The complete originals remain authoritative. Transient file-read/SSH failures and original failed attempts are retained, and none were relabelled as successful execution.

KEYWORD-REGISTRATION-REVIEW.json is a subsequent read-only registration plan against eeb9 and the unfinished 9ab keyword checkpoint. It does not grant authoring, packaging or native qualification to that checkpoint.

This evidence commit retains eeb9 as its parent and changes only this evidence directory. The source/test qualifications above remain attached to their original commits; the evidence commit is not a new execution qualification.
