# Exact ca4f338b source and original qualification receipts

This directory records source `ca4f338b45fec53168f32181b95f82ca24041c8f`, tree `7e4dcf625f0da118b48c56ac08faec4ebb1d0e41`, parent `208aaa493ddcb8f29aa8d2e64afe989eec9fd631`. Its 3,342 tracked files have the same complete before/after SHA256 map `42f84d666c0b71e4d1076976e9429035fe66bf59b24c751780e5ff3967595f8e`. It is separate from the larger native/main composition.

## Result and scope

| Original gate | Observed result | Original owner |
| --- | --- | --- |
| Normal source controls | 58 passed, 0 skipped | `1a273a84f3d-10ced-1773e` |
| New matching classic cold | 11/11 outer checks; 5,049/5,049 nested checks | `1a273b8178d-10ced-1787d` |
| Complete keyword module gate | 5/5 outer checks; 5,163/5,163 nested checks; 19 families in 38 fresh processes | `1a273bc2055-10ced-178c9` |
| Original keyword delivery controls | 4 passed, 0 skipped, in the same keyword owner | `1a273bc2055-10ced-178c9` |
| Three public builders and actual ELF bytesum | flat, ELF object and executable builder returns 0; actual 1,024-byte input yields the independently expected full u32 value 2,733,176,069 | `1a273c1185d-10ced-17944` |

These are separate checks with overlapping coverage, not an additive count of independent cases. The classic cold exports 1,142 compiler input files; that input set is distinct from the 3,342-file complete Git source custody map.

The cold's observed inner wall time was 137.052345437 seconds. The keyword command took 80.142295368 seconds; its nested report records 78.625037750 seconds. The original 180-second deadline and 3-second cleanup, complete families, two native workers, one archive worker and bounded pending work were retained. This observation on one host does not identify the four reads as the sole cause of the historical timeout or establish a general performance guarantee.

The original keyword owner accidentally stores `initialization_observations: 10` by taking the length of a dictionary. That is its number of keys, **not its test count**. The original file remains unchanged. Its actual initialization report contains 4,681 observer cases, 4,560 native keyword calls, 45 scanner pairs and 7 ABI invalid-length pairs; the original public builder report and SUMMARY contain the explicit clarification.

Official ca4f PR/push Core, formal, NDU and analysis jobs were still queued at the recorded snapshot. This local evidence does not mark official gates complete, activate a deployment, authorize new Agent execution, prove all accepted inputs, or claim whole-product self-hosting.

## Exact change and source reasoning

The source author changes four reads in `read_value_name` from general 64-bit `get` to existing `state_get32`: the identifier hash at 472, intern counter at 480, identifier cursor at 456, and intern record index at base+16. Full writers, zero initialization, table limits, probing, comparisons, failure ordering, generic get/put and all capacity bounds remain unchanged. The author grows by 32 bytes; each generated HIA file has four instruction-selection substitutions without changing its length. Normal generation produced the two HIA files and source contract.

SOURCE.diff, SOURCE_FREEZE.json and READ32_SOURCE_REVIEW.md preserve the exact source, inverse reconstruction and bounded reasoning. WRITE_INVENTORY.json alone is not an exhaustive alias proof: the review separately discusses dynamic-region writes and initialization dominance. Finite tests and this source review are not a formal all-input correctness proof.

## Preserved failures and previous source

The first preparation used the nonexistent name `state_get` and failed during generation, before native execution: original job `1a2739efb58-10ced-17663`. Its stderr and result remain in the capsule. The corrected author explicitly uses `state_get32`; the earlier mistaken draft is not qualified by these results.

The former source `208aaa493ddcb8f29aa8d2e64afe989eec9fd631` retains its original official Core failure at the 180-second keyword-module gate. Its source, formal and NDU successes do not change that failure. The full original failure evidence is in commit `9ef52037e20eb4fe6b00091b0438108afd101525`, directory `docs/audit/evidence/pr1306-keyword-original-failure-208aaa49`. No original gate was replayed or relabeled. The earlier B07 55/55 focused result remains bound to its own b140/208 source and is not silently transferred to ca4f.

## Original files and lossless transport

SUMMARY.json and the named *_ORIGINAL files are exact original bytes. CAPSULE_FILES.json indexes every one of the 1,793 included original files, totaling 207,793,960 bytes. The capsule includes complete original cold and keyword qualification reports, logs, source maps, author preparation failures/successes, relevant image bytes and all three public builder records.

The original ZIP is 20,285,930 bytes, SHA256 `c74ca8ec2ef6d3bbf0b9e8f685f1e760bef03c6ccc682ab66a4e2d68a46de787`, retained at its recorded remote path. Publication uses a lossless 4,451,856-byte tar.xz transport, SHA256 `524c76e03dc5e1d645094acd7f5a867b31443b8b8efd7d673ec2fc0e086afb23`. Reassemble the numbered parts in TRANSPORT.json order. The tar container is different from the original ZIP; every contained original filename and byte string was matched against the same full member index, and the original ZIP was rehashed unchanged. Remote filesystem metadata is not recreated by tar transport.

The archive owner `1a273caed06-10ced-179f2` and lossless transport owner `1a273d23f88-10ced-17a7d` both completed with exit 0. They did not execute or rerun qualification. Public transport chunks and the complete tar.xz were independently rehashed after retrieval.

The full retained-file index covers 3,487 original regular files. Large raw phase archives and some exported evidence remain at their original remote paths, indexed by size/SHA, rather than being duplicated in this public capsule. Therefore SUMMARY explicitly keeps `all_original_bytes_in_public_capsule: false`; no full raw-archive readback claim is made here.

All public metadata and binary parts are listed in PUBLIC_FILES.json. No source file or original receipt is modified by this evidence-only publication.
