# Compiler branch consolidation

## Cached-only eight-register edge candidate

The original candidate is retained by the merge parent
0865da40559bb5ce8c9ac9dd31a96c4910d2c18f. Its four source tests and complete
512 native cases, 18 exact uncached fallback checks, 13 refusals and seven
word-store trap checks were executed again without changing their assertions.
Its generated source and all original 57 parent functions were recovered in
full; the complete original and current author byte relations were checked.

The selected production source keeps the current direct parallel-copy
strategy. Its five original source tests and three complete native profiles
(endian-shift, bulk-word and cached bulk-word) passed: each profile exercised
475 cases, 13 refusals and five traps, with B2 equal to B3. The cached-only
eight-register candidate and the current strategy are alternative code
generators. Their uncached machine-byte promises differ; neither set of
component results establishes a general performance ordering or transfers a
whole-cold or installed qualification.

A separate common 840-byte aliased-buffer frame was executed through the
baseline, cached-register candidate and current direct backend. Full input,
output, workspace and canary checks agreed. For that one frame only, the
cached candidate emitted 535 bytes and the baseline/current-direct pair
emitted the same 619 bytes. These sizes are not a whole-program speed claim.

The four candidate-only development files and its two original source changes
remain complete in the original Git parent. The active tree keeps one
production policy and its existing tests. Exact file identities, complete
source inverses, current test reports and the original reproduction commands
are in HIA_CACHED_EDGE_HISTORY_MERGE_20261210.json.
