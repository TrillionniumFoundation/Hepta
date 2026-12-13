# HIA: current implementation and acceptance

HIA has an independent typed abstract-assembly language, direct machine-code paths and a bounded selfhosting compiler. Whole backend/Core/product migration, unconditional safety and universal Rust/C++ performance superiority remain unestablished.

[Chinese architecture audit](audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md) · [Current blockers and evidence](audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.json)

Snapshot: **2026-12-13T03:32:44Z**. This page and audit section18 are the latest state. Each original run keeps its own source, result and readback boundary.

## Published products

| Source | Actual evidence | Remaining gates |
| --- | --- | --- |
| Keyword bd2/ac7, [PR1296](https://github.com/TrillionniumFoundation/Hepta/pull/1296) | Both original Core runs passed their Source and Native workflow steps; Formal/NDU passed | General module/Core migration remains open |
| Typed 9e6ffec/aecd65, [PR1297](https://github.com/TrillionniumFoundation/Hepta/pull/1297) | All original metadata accepted and16 exact changed files published; its original NDU job now succeeded | Normal Core/Formal and separate Source32/cold/Native6 remain pending |
| Six native owners048/146b, [PR1295](https://github.com/TrillionniumFoundation/Hepta/pull/1295) | Original Source/cold/native passed; complete33,390,025-byte nested report read | Fresh platform objects/device acceptance pending |
| Runtime b5af/46cca9, [PR459](https://github.com/TrillionniumFoundation/hepta-runtime/pull/459) | Common/audited, both PR lanes and both feature modes/release passed | Its original push's one failed fixture is retained |
| Runtime23aa91f/fcbbc9, [PR460](https://github.com/TrillionniumFoundation/hepta-runtime/pull/460) | Its own original push and PR exact-head jobs each passed both feature modes and release checks | Prospective merge and audited jobs now running, not yet accepted |

## Actual Runtime repair results

Both original23aa jobs checked out23aa. Each passed CI-contract6, all-features2794/0failed/46skipped and no-default2749/0failed/34skipped. HIA95 and trust12 were checked by exact names in each mode. The formerly failed cancellation fixture passed in both modes of each job. Release cancellation/recovery and diagnostic backpressure passed; both release image hashes are c1f3a2379763c37624e5c54b18d6e9c1a7cd58c5a6bf8011bb7efd6a01d40d92.

[Push index](audit/evidence/runtime-successors/fixture-flush-push-original-index.json) · [Push semantic readback](audit/evidence/runtime-successors/fixture-flush-push-semantic.json) · [Push original log](audit/evidence/runtime-successors/fixture-flush-push-original.log) · [PR exact index](audit/evidence/runtime-successors/fixture-flush-pr-exact-index.json) · [PR exact readback](audit/evidence/runtime-successors/fixture-flush-pr-exact-semantic.json) · [PR exact original log](audit/evidence/runtime-successors/fixture-flush-pr-exact.log).

The fix still consists of an explicit Tokio flush before another FD reads the fixture. It does not weaken owner checks or assert crash durability. The older b5af push failure remains evidence. Neither successful exact-head job qualifies the separate merge/audited jobs or any new device. Release JSON nanosecond fields remain original strings, and artifact ZIPs were not downloaded.

The actual real-library parity result remains229 OPEN/0 qualified/NOT_REVERIFIED, exit3. [Original evidence](audit/evidence/runtime-successors/real-parity-cli-original.json).

## Typed qualification and proof boundary

Typed9e6 has3237 source files/85,070,975 bytes/1040 closure files. It is a bounded Linux x86-64 primitive scalar module profile; Python still owns admission, framing and publication. [Product acceptance](audit/evidence/module-successors/typed-product-root-acceptance.json) · [Original ZIP](audit/evidence/module-successors/typed-eof-original.zip).

Its original NDU run49055460836/job150894309230 succeeded with the exact9e6 checkout. The complete log supports the mechanism gates; it prints no new benchmark denominator or real-agent net-benefit result. The37-file artifact ZIP was not downloaded. [Original NDU index](audit/evidence/module-successors/typed-original-ndu-index.json) · [Original log](audit/evidence/module-successors/typed-original-ndu.log).

[Separate qualification49056849391](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49056849391) still awaits its unchanged Source32 → fresh matching-source cold → Native6. Normal Core Source remains independently required. Metadata/NDU success cannot substitute for those gates.

Actual9e6 Typed uses Core v8. The existing scalar translation validator's explicit qualified schemas are v1–v7; after both inputs pass full verify_program admission, a v8 schema still returns unknown with core_schema_outside_qualified_v1_v7_profile. Its scalar profile excludes calls/resources. No whitelist has been widened and no final linked-code or whole-input proof is claimed. [Exact validator](https://github.com/TrillionniumFoundation/Hepta/blob/9e6ffecbb022d18ebbacf97edbe96ec2878fb9f1/hepta/hia_translation_validation.py).

## Platform controller repair

The original consumer dc77 run49052079042 failed. Its retained receipt reports the intended same-UID single-link Python mode tightening0777→0755 succeeded with unchanged17,856-byte content identity. That environmental repair is not platform qualification. Preparation then failed on output name prepared_sha256 because the original guard accepts only [a-z_]+.

Seven original inline files/99,712 bytes and the complete210,479-byte log were read. The pre-output PREPARED summary does not override the later failed step. Generation was skipped; no seven-file final product,22 new target objects or new device executions were accepted. Original binary before/after bytes and42 command streams were not separately downloaded. [Original diagnosis and exact inline strings](audit/evidence/048744-six-owner/consumer-mode-original-output-key-failure.json) · [Original log](audit/evidence/048744-six-owner/consumer-mode-original-output-key-failure.log).

Repair7dd6391/tree543d2e, sole parentdc77, changes the producer/reader key to prepared_sha, updates the actual parent binding and refreshes the corresponding method pins. Original output guards, source payload, generators, collector and90/30/3 bounds remain unchanged. Five files/seven hunks were independently reviewed; the complete10-file tree and all changed blobs were read. [Root publication](audit/evidence/048744-six-owner/consumer-output-key-root-publication.json) · [Independent review](audit/evidence/048744-six-owner/consumer-output-key-independent.json) · [New original run49060029352](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49060029352).

The distinct Host048 successor647fb58/run49056982464 now has an original FAILURE. Actual preparation failed, producer_has_not_run is true and production was skipped; the prepare API success is due to continue-on-error. Its303,063-byte artifact was uploaded, but the8,073-byte preparation summary has not yet been read, so this new failure's exact cause remains UNKNOWN. The earlier f390 failure also lacks its original stat and cannot be diagnosed with the consumer's stat. [Host review](audit/evidence/048744-six-owner/hosted-producer-v3-root-activation.json) · [New original failure/log/APIs](audit/evidence/048744-six-owner/hosted-producer-v3-original-failure.json).

## Remaining product acceptance

Helper-v2 metadata controller5714195/run49057464552 remains queued. The15 authored inputs are unchanged. Its actual generated product, counts and qualification remain unobserved.

The next10-file/22-hunk draft moves each real module's assembly spelling to the existing HIA Core JSON frontend. It requires four explicit images with the same compiler before entry, retains exact input/output bytes and rejects selected frontend errors without a hosted-render fallback. Python admission/materialization/framing/publication remain. Two Source, three Native and one workflow control are defined; none has run. [Full authoring](audit/evidence/module-successors/helper-native-frontend-authoring.json) · [Root static review](audit/evidence/module-successors/helper-native-frontend-root-review.json) · [Three-production-file independent review](audit/evidence/module-successors/helper-native-frontend-production-independent.json) · [Controls independent review](audit/evidence/module-successors/helper-native-frontend-controls-independent.json).

A separate three-file draft makes the Typed guide discoverable and gives precise unavailable-profile diagnostics through the existing11 tools. It adds no selectable Typed backend or new caller fields. Its guide may use the already selected native artifact store; it does not invoke Typed graph/object/linker owners. Actual installed-worker identity, resource/wheel qualification and Runtime pairing remain pending. [Full v2 authoring](audit/evidence/module-successors/typed-discovery-v2-authoring.json) · [Original independent review](audit/evidence/module-successors/typed-discovery-v1-independent.json) · [v2 clarification review](audit/evidence/module-successors/typed-discovery-v2-independent.json).

Both drafts must be rebased on the actual accepted helper product, composed without overwriting its source inventory and regenerated by the official tools. Their static reviews are not published product or execution qualification.

Canonical HIA authoring, general memory/resource/CFG modules, remaining hosted owners, durable callers, full target ABI/system interfaces, independent implementation refinement and full-cost NDU/performance remain open. FP/SIMD, JNI/Bionic apps, GPU/NPU, Windows PE and phone-hosted compilation remain unestablished.

## Repository ownership and cleanup

Source work remains on review branches; no main merge or production activation is performed. [Previous immutable snapshot](https://github.com/TrillionniumFoundation/Hepta/blob/55e3227bfec98eb5f8f467d3910265ed64cc5ee3/docs/CURRENT.md).

[Original publication and queue observations](audit/evidence/v19-publication-and-observation.json).

[Independent precision review](audit/evidence/v19-independent-precision-review.json) · [v8 projection primary-source analysis](audit/evidence/module-successors/v8-leaf-projection-primary-analysis.json).
