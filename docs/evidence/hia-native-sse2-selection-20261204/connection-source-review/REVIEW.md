# Independent selected-SSE2 connection review

This review covers six immutable files in source commit `1653b57c808afc73c4f641a6aa2d3f9031dde049`, against parent `2a03549ad6e9a6bf616a182b3888d10bdb2e134b`. It follows the earlier three-author review without reassigning that review to a different proof blob. All six complete candidate and parent Git blobs were read. The complete forward and inverse patch relations passed in a standalone Python/AST reader. No source author, HIA VM, compiler, native image, provider or model ran.

## Findings

No new blocking source finding was identified in this six-file scope.

1. `HIASMOC2` admits exactly profiles 65793 and 66561, meaning byte-tail SSE2 with unroll 1 or 4. It rejects an unknown selector before the machine block dispatch. The legacy query keeps unroll 4. The selected value reaches the separate block-table key; original blocks are inserted first and retain their identifiers.
2. The supplied verifier still hashes the complete Core, object, final artifact and binder-selected final text. It supplies the same complete binder reply to both the closed grammar validator and the machine data observer. The block decoder compares actual linked bytes at each exact role PC before its coefficient projection.
3. Unroll 1 skips only the absent bulk interval, bulk data and four-accumulator merge. Sum/zero roles are 1,2,3,5,6,31,32,43,47,52; copy roles are 1,2,3,5,6,31,32,43,52,53. Caller, abort stack, scalar exit, actual pointer/count advances, entry guards, initial registers, vector/scalar data and copy separation remain in their original bodies. Role 1 still requires SAT and every subsequent role requires UNSAT. Unknown or incomplete solver replies cannot finish a positive receipt.
4. `HIASIMR3` and `HIASIMR4` remain distinct summary/detail receipts. The build-report path only accepts a 464-byte positive summary with zero detailed-row count. It compares selected unroll to the independent build context, kind/ISA/lanes to that same context, final extent to the actual bound artifact, and all 32 final-artifact digest bytes. Detailed receipt counting remains owned by the verifier's unchanged receive loop.
5. The native entry admits only exact suffix `1a` or `1d` for this new profile. A selected profile cannot fall back to a register/scalar artifact. The same state word supplies the C2 object frame, HIASP003 profile, and report context. State slot 4032 fits the existing fresh 4096-byte arena; report slot 4288 is distinct from affinity width, probe digest and CPU rows in the existing 65536-byte context.
6. The original fresh anonymous zero-arena assumption is unchanged. The complete original abort relocation, stack/pointer obligations, binder, solver acceptance and report's current-affinity recheck remain. Selected reports explicitly mark requested SSE2 rather than inventing a prior scalar refusal.

## Actual relation checks and limits

`PURE-SOURCE-RELATIONS.json` contains all six full input pins and exact whole-file forward/inverse results, plus unchanged/changed function sets parsed from embedded source templates. The standalone reader does not import the generators. Its insertion-marker handling is only for template AST comparison and does not execute or qualify generated code.

The separate owner-reported source CI and reference-VM results are not claimed as this review's executions. The selected native build/proof pipeline and normal refreshed source identity remain separate gates. No same-package, performance, physical installation or whole-proof qualification is granted here.

To reproduce only the byte/AST relation check, put the exact six parent blobs under `base/<path>` and candidate blobs under `source/<path>` beside `INPUT.json`, then run `python3 -I -B review_source_relations.py`. The fixed input records include their complete Git identities and the original candidate commit patches.
