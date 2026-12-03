# Private cold decoder: original controls, fixed measurements, and independent readback

The qualified component source is **f053de4c188778484d1f7ca890c49f8186dab534**, tree **7d0909b46d22241972ed244d0f4aaccf1c9f3fb7**, sole parent b58405d7742b7f132a28ed4a63209724acd85dbc. This evidence successor changes no production source.

The optimization mechanically inlines one private LZ forward-copy call in the two cold actors. All original admission predicates, the general copy helper, SHA checks, independent physical decoding, back-reference cache rules, and complete journal/archive records remain. The original 180-second work and 3-second cleanup budgets are unchanged.

## Actual completed controls

Eight source/VM methods passed in H job 1a23de374bb-e37d-69be. The original complete authors reproduce the baseline actors, and the changed actors come from the normal author functions.

H job 1a23deb2459-e37d-69fd completed 32 fresh native construction calls using the four original pinned roots, then 2,225 cases across four actual native images: **8,900 native calls**. Each image covered 715 accepted inputs, 1,506 malformed/refused inputs, and four outer-view refusals. Every call compared the full 4,194,305-byte state, including the guard byte beyond the admitted 4 MiB, both source/output canaries, and every byte outside the decoder window. The complete observed output windows and encoded inputs are retained; the independent reader reconstructs and verifies each full observed state.

The original aggregate VM HOLD and fixture failures remain in the archive. The successor corrected only the test fixture and proved the original failure using the baseline fixture. No prior report was replaced.

## Frozen original-journal measurements

The plan, exact observer, actual source inventory and input manifest were published at **e1dd729a01bc14b7d46c6263274a9a34be022993 before timing**. The corpus deterministically selects 64 distinct chunks with high LZ-match work from the fully verified original 316,582,213-byte installed-CI ZIP. It is a stress subset, not a representative estimator of the complete cold wall clock.

The original H job **1a23df73aab-e37d-6a55** completed the fixed A/B/B/A sequence without interruption. Every slot used 64 rounds of the same 64 chunks, for 4,096 calls per slot and **16,384 total**. There was no warmup, adaptive repetition or result-dependent selection. Input and source bytes remained unchanged.

| Slot | Image | Summed observed native wall (s) | Loop, checks and START save (s) |
| --- | --- | ---: | ---: |
| 0 | Original | 0.133485161 | 0.434574059 |
| 1 | Inline | 0.107046424 | 0.397754965 |
| 2 | Inline | 0.108861071 | 0.426564839 |
| 3 | Original | 0.135664158 | 0.453433307 |

With two samples per arm, the mean observed native wall decreased **19.7815%** and process CPU decreased **19.6929%**. The loop/check mean decreased **7.1720%**. Per-call timer overhead was not subtracted.

The original field named `complete_slot_wall_ns` ends before final per-slot result serialization and fsync; it includes the loop, validation and START save only. The complete observer took **4.519288733 seconds**, including preparation and final serialization/fsync. These component numbers do not establish whole-cold performance or a successful complete 180+3 gate.

## Independent source and original-evidence verification

Review found that the original measurement observer accepted a source-inventory digest supplied by its caller. That observer, plan and results are retained unchanged. The separate data-only reader fixes the exact pre-measurement plan and inventory digests, checks every source leaf and reconstructs both complete Git trees: baseline 8,592 files/tree dc539c850b1f93a195c61864f49145c72d8df635 and candidate 8,594 files/tree 7d0909b46d22241972ed244d0f4aaccf1c9f3fb7. The physical source retained its baseline HEAD with the exact six-file patch; it is not mislabeled as a clean candidate checkout.

Mac H job **1a23e066abe-e37d-6aa4** independently verified all archive members, source trees, 32 native construction calls, eight resulting products, every original native case/state, every original measurement record, full final workspaces and aggregate arithmetic. It also re-read the complete original CI ZIP and the selected physical journal chunks. All **16 concrete negative controls** were refused, including simultaneous replacement of the plan and a reduced inventory, missing/duplicate/changed source entries, mode/owner/hardlink changes, and changed call/input/output/extent/clock/state-comparison fields. No native call was repeated.

Independent report: 9,103 bytes, SHA256 **95fa249e92f9f6f56c20b8466c5e214365bd8c9c13be98a7c5e3008002868609**. Reader: 29,448 bytes, SHA256 **2b0aa974379091180d05b343cc1eb8200809a36bb5edd0eb7961353af8467304**.

## Complete original archive

The six ordered files under `archive/` concatenate to `component-originals.tar.gz`, **9,864,404 bytes**, SHA256 **540ff6ece6faf857d85b86305e0c6410a153e39e6c1ce848ebd24f17811d4c01**. `PUBLICATION.json` fixes every part's offset, size and SHA. Its part paths are basenames relative to `archive/`.

The decoded tar is 126,341,120 bytes, SHA256 **35db0467d8e51a6f1effeefe92ce2d9ff1106c062e37569a23a591e2d59224e6**. The embedded INDEX describes 3,458 original nodes / 3,399 regular files / 121,170,950 logical bytes. Its complete 2,374,833 bytes hash to **3e2d8b6b587cb64e33bd3df1313f00b9acf348fa6b348b3cbe85c823a73bd2e4**.

The archive preserves the entire component directory except its Git-backed full source clone, the six actual changed source files, and all nine original durable ROG job directories. It includes the original failures, all captured stdin/stdout/stderr/receipts, 2,901 content-addressed state/input blobs, measurement call records and four final full workspaces. Complete gzip EOF/CRC, decoded tar SHA, each member's path/mode/bytes/SHA and unchanged original stat identities were verified on ROG and independently on Mac. Only atime is excluded from the unchanged-source check.

## Joint source review and scope

`reports/JOINT-F14-SOURCE-REVIEW.json` is a separate read-only Git comparison of normal-author F14 e3a964f1d7a31364f6966319336aa8162a7f6d5a. Both actual actor sources equal the component bytes. Its 1,881 non-self contract entries retain the exact set; with the contract itself, authority remains 1,882. Only these two actor digests changed from its precursor, and all other metadata, including the retained release DAG bindings, is equal.

This review does not execute the normal author or claim its native qualification. Joint author/derivation results have their own original evidence. The present source/VM/native and fixed-corpus qualification is limited to this private admitted decoder domain. It does not prove identical termination under arbitrarily exhausted VM call fuel, whole-cold 180+3 success, a complete installation, or AArch64 qualification. All prior R12 failures remain failures.
