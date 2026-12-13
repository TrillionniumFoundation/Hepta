# HIA: current implementation and acceptance

HIA has an independent typed abstract-assembly language, direct machine-code paths and a bounded selfhosting compiler. Whole backend/Core/product migration, unconditional safety and universal Rust/C++ performance superiority remain unestablished.

[Chinese architecture audit](audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md) · [Current blockers and evidence](audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.json)

Snapshot: **2026-12-13T04:17:06Z**. This page and audit section19 are the latest state. Each original run keeps its own source, result and readback boundary.

## Published products

| Source | Actual evidence | Remaining gates |
| --- | --- | --- |
| Keyword bd2/ac7, [PR1296](https://github.com/TrillionniumFoundation/Hepta/pull/1296) | Both original Core runs passed their Source and Native workflow steps; Formal/NDU passed | General module/Core migration remains open |
| Typed 9e6ffec/aecd65, [PR1297](https://github.com/TrillionniumFoundation/Hepta/pull/1297) | All original metadata accepted and16 exact changed files published; its original NDU job now succeeded | Normal Core/Formal and separate Source32/cold/Native6 remain pending |
| Six native owners048/146b, [PR1295](https://github.com/TrillionniumFoundation/Hepta/pull/1295) | Original Source/cold/native passed; complete33,390,025-byte nested report read | Fresh platform objects/device acceptance pending |
| Runtime b5af/46cca9, [PR459](https://github.com/TrillionniumFoundation/hepta-runtime/pull/459) | Common/audited, both PR lanes and both feature modes/release passed | Its original push's one failed fixture is retained |
| Runtime23aa91f/fcbbc9, [PR460](https://github.com/TrillionniumFoundation/hepta-runtime/pull/460) | Its own original push and PR exact-head passed both feature modes/release; the original paired audited job also succeeded | Prospective merge remains pending; no new device or whole-product qualification |

## Actual Runtime repair results

Both original23aa jobs checked out23aa. Each passed CI-contract6, all-features2794/0failed/46skipped and no-default2749/0failed/34skipped. HIA95 and trust12 were checked by exact names in each mode. The formerly failed cancellation fixture passed in both modes of each job. Release cancellation/recovery and diagnostic backpressure passed; both release image hashes are c1f3a2379763c37624e5c54b18d6e9c1a7cd58c5a6bf8011bb7efd6a01d40d92.

[Push index](audit/evidence/runtime-successors/fixture-flush-push-original-index.json) · [Push semantic readback](audit/evidence/runtime-successors/fixture-flush-push-semantic.json) · [Push original log](audit/evidence/runtime-successors/fixture-flush-push-original.log) · [PR exact index](audit/evidence/runtime-successors/fixture-flush-pr-exact-index.json) · [PR exact readback](audit/evidence/runtime-successors/fixture-flush-pr-exact-semantic.json) · [PR exact original log](audit/evidence/runtime-successors/fixture-flush-pr-exact.log).

The fix still consists of an explicit Tokio flush before another FD reads the fixture. It does not weaken owner checks or assert crash durability. The older b5af push failure remains evidence. The original audited job now has its own successful result below. The separate prospective-merge job and new devices remain independently unqualified. Release JSON nanosecond fields remain original strings, and artifact ZIPs were not downloaded.

The original audited run49050340733/job150877657574 completed successfully at03:44:21 UTC with actual Runtime23aa and Hepta048 checkouts. Its complete145,154-byte original log reports Source90 in1.249s, cold11/11, language1242/1242 and10 current-invocation assertions, plus the original eight integration flags. Its104 named Boolean report checks all succeeded;104 is not a unittest or independent solver-query denominator. Root matched148 retained raw rows to the original log. The93,050,678-byte artifact was not downloaded, so nested cold reports and raw worker/query members are not claimed read. [Original index](audit/evidence/runtime-successors/fixture-flush-audited-index.json) · [Semantic readback](audit/evidence/runtime-successors/fixture-flush-audited-semantic.json) · [Complete original log](audit/evidence/runtime-successors/fixture-flush-audited-original.log).

The actual real-library parity result remains229 OPEN/0 qualified/NOT_REVERIFIED, exit3. [Original evidence](audit/evidence/runtime-successors/real-parity-cli-original.json).

## Typed qualification and proof boundary

Typed9e6 has3237 source files/85,070,975 bytes/1040 closure files. It is a bounded Linux x86-64 primitive scalar module profile; Python still owns admission, framing and publication. [Product acceptance](audit/evidence/module-successors/typed-product-root-acceptance.json) · [Original ZIP](audit/evidence/module-successors/typed-eof-original.zip).

Its original NDU run49055460836/job150894309230 succeeded with the exact9e6 checkout. The complete log supports the mechanism gates; it prints no new benchmark denominator or real-agent net-benefit result. The37-file artifact ZIP was not downloaded. [Original NDU index](audit/evidence/module-successors/typed-original-ndu-index.json) · [Original log](audit/evidence/module-successors/typed-original-ndu.log).

[Separate qualification49056849391](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49056849391) still awaits its unchanged Source32 → fresh matching-source cold → Native6. Normal Core Source remains independently required. Metadata/NDU success cannot substitute for those gates.

At04:08:27 UTC, the original Core push49055448535 was actually running: native job150894266156 had completed13/82 workflow steps and source job150894266471 had completed22/25. Both were nonterminal, with no logs fetched. Those denominators are workflow steps, not passing tests. Original Core PR, Formal PR/push and helper metadata remained queued at that observation. [Complete original API snapshot](audit/evidence/module-successors/typed-original-ci-observation-0408.json).

Actual9e6 Typed uses Core v8. The existing scalar translation validator's explicit qualified schemas are v1–v7; after both inputs pass full verify_program admission, a v8 schema still returns unknown with core_schema_outside_qualified_v1_v7_profile. Its scalar profile excludes calls/resources. No whitelist has been widened and no final linked-code or whole-input proof is claimed. [Exact validator](https://github.com/TrillionniumFoundation/Hepta/blob/9e6ffecbb022d18ebbacf97edbe96ec2878fb9f1/hepta/hia_translation_validation.py).

A new standalone seven-file v8 leaf draft now has Root static review. It fully readmits both original v8 inputs, restricts a public one-block scalar leaf, freshly verifies an unchanged-function v7 projection, and preserves the old receipt as separate nested evidence. Any SAT counterexample must replay on both original v8 programs. It refuses every native manifest key including empty values and every helper scope including an empty worker scope, because selected native identities are outside its recorded Python-only admission policy. These checks observe boundaries and do not hold an atomic selection lock. Real f96 read/write effects and f98 calls remain outside this first slice. Source20 and SMT7 are definitions only; official generation and actual tests are pending. [Full v2 authoring](audit/evidence/module-successors/v8-leaf-v2-authoring.json) · [Root review](audit/evidence/module-successors/v8-leaf-v2-root-review.json) · [Independent review](audit/evidence/module-successors/v8-leaf-v2-independent.json).

## Platform controller repair

The original consumer dc77 run49052079042 failed. Its retained receipt reports the intended same-UID single-link Python mode tightening0777→0755 succeeded with unchanged17,856-byte content identity. That environmental repair is not platform qualification. Preparation then failed on output name prepared_sha256 because the original guard accepts only [a-z_]+.

Seven original inline files/99,712 bytes and the complete210,479-byte log were read. The pre-output PREPARED summary does not override the later failed step. Generation was skipped; no seven-file final product,22 new target objects or new device executions were accepted. Original binary before/after bytes and42 command streams were not separately downloaded. [Original diagnosis and exact inline strings](audit/evidence/048744-six-owner/consumer-mode-original-output-key-failure.json) · [Original log](audit/evidence/048744-six-owner/consumer-mode-original-output-key-failure.log).

Repair7dd6391/tree543d2e, sole parentdc77, changes the producer/reader key to prepared_sha, updates the actual parent binding and refreshes the corresponding method pins. Original output guards, source payload, generators, collector and90/30/3 bounds remain unchanged. Five files/seven hunks were independently reviewed; the complete10-file tree and all changed blobs were read. [Root publication](audit/evidence/048744-six-owner/consumer-output-key-root-publication.json) · [Independent review](audit/evidence/048744-six-owner/consumer-output-key-independent.json) · [New original run49060029352](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49060029352).

The distinct Host048 successor647fb58/run49056982464 now has an original FAILURE. Actual preparation failed, producer_has_not_run is true and production was skipped; the prepare API success is due to continue-on-error. Its303,063-byte artifact was uploaded, but the8,073-byte preparation summary has not yet been read, so this new failure's exact cause remains UNKNOWN. The earlier f390 failure also lacks its original stat and cannot be diagnosed with the consumer's stat. [Host review](audit/evidence/048744-six-owner/hosted-producer-v3-root-activation.json) · [New original failure/log/APIs](audit/evidence/048744-six-owner/hosted-producer-v3-original-failure.json).

A separately reviewed read-only carrier4474b51/run49062862494 is now published to recover only that original303,063-byte ZIP. Its fixed framing/decoder methods preserve the original failure, exact digest and128-member/32 MiB raw/16 MiB member limits. Their21 framing and59 decoder method controls passed in the JavaScript V8 tooling runtime; those controls are not recovery of the original ZIP or producer qualification. The original preparation summary and exact failure cause remain unread/UNKNOWN. [Carrier activation](audit/evidence/048744-six-owner/hosted-producer-v3-zip-root-activation.json) · [Fixed read method](audit/evidence/048744-six-owner/hosted-producer-v3-zip-method-review.json).

## Remaining product acceptance

Helper-v2 metadata controller5714195/run49057464552 remains queued. The15 authored inputs are unchanged. Its actual generated product, counts and qualification remain unobserved.

The next10-file/22-hunk draft moves each real module's assembly spelling to the existing HIA Core JSON frontend. It requires four explicit images with the same compiler before entry, retains exact input/output bytes and rejects selected frontend errors without a hosted-render fallback. Python admission/materialization/framing/publication remain. Two Source, three Native and one workflow control are defined; none has run. [Full authoring](audit/evidence/module-successors/helper-native-frontend-authoring.json) · [Root static review](audit/evidence/module-successors/helper-native-frontend-root-review.json) · [Three-production-file independent review](audit/evidence/module-successors/helper-native-frontend-production-independent.json) · [Controls independent review](audit/evidence/module-successors/helper-native-frontend-controls-independent.json).

A separate three-file draft makes the Typed guide discoverable and gives precise unavailable-profile diagnostics through the existing11 tools. It adds no selectable Typed backend or new caller fields. Its guide may use the already selected native artifact store; it does not invoke Typed graph/object/linker owners. Actual installed-worker identity, resource/wheel qualification and Runtime pairing remain pending. [Full v2 authoring](audit/evidence/module-successors/typed-discovery-v2-authoring.json) · [Original independent review](audit/evidence/module-successors/typed-discovery-v1-independent.json) · [v2 clarification review](audit/evidence/module-successors/typed-discovery-v2-independent.json).

Both drafts must be rebased on the actual accepted helper product, composed without overwriting its source inventory and regenerated by the official tools. Their static reviews are not published product or execution qualification.

### Installed Typed MCP implementation now in source review

The read-only discovery draft is now followed by actual default-off compile-only route code. Its fixed profile is hepta.hia.agent.typed-scalar-workspace-elf.v1. The shared pipeline uses the selected three graph/object/linker owners, freshly verifies the whole workspace and compares its canonical Core bytes with the retained candidate before object/linker entry. It retains original workspace, Core, graph receipt, every module assembly/packet/object, final unexecuted ELF and build receipt. The original public source-tree current_sources contract remains unchanged; the installed entry explicitly binds worker/catalog/backend and three owner identities before each byte entry and after final publication. [Shared v2 authors](audit/evidence/module-successors/typed-installed-shared-v2-authoring.json) · [Shared independent review](audit/evidence/module-successors/typed-installed-shared-v2-independent.json).

The fixed selection/producer and worker wiring are also authored. Seven administrator fields are all present or all absent, exclude old producer/helper selections, and share the original one-request scope. The installation identity selects the actual Typed backend, and the missing ELF linker HIA source is registered for packaging. The pure scope-presence query includes the two new Typed markers. The worker/contract patch actually has six hunks across two files; a dispatch message's seven-hunk count is corrected in the observation record. [Producer authors](audit/evidence/module-successors/typed-installed-producer-v1-authoring.json) · [Worker/contract authors](audit/evidence/module-successors/typed-worker-contract-authoring.json) · [Root review](audit/evidence/module-successors/typed-installed-root-review.json) · [Producer/query independent review](audit/evidence/module-successors/typed-installed-producer-independent.json).

Service candidate/context/verify/emit schemas, Rust routing, official catalog generation, installed-wheel tests outside the source/tools tree and an actual matching Runtime pair remain pending. The planned route produces an unexecuted executable and refuses evaluate/adopt/rollback/slot calls. It keeps the eleven tool names but needs explicit schema variants; it is not present in the currently published product. No future parent, worker/backend/catalog digest, generated tree or Runtime pair is invented.

Canonical HIA authoring, general memory/resource/CFG modules, remaining hosted owners, durable callers, full target ABI/system interfaces, independent implementation refinement and full-cost NDU/performance remain open. FP/SIMD, JNI/Bionic apps, GPU/NPU, Windows PE and phone-hosted compilation remain unestablished.

## Repository ownership and cleanup

Source work remains on review branches; no main merge or production activation is performed. [Previous immutable snapshot](https://github.com/TrillionniumFoundation/Hepta/blob/7949985381ae9be7fb9652b827d4530545325937/docs/CURRENT.md).

[Latest original readback and queue observations](audit/evidence/v20-original-observation.json).

[Previous snapshot's independent precision review](audit/evidence/v19-independent-precision-review.json) · [v8 projection primary-source analysis](audit/evidence/module-successors/v8-leaf-projection-primary-analysis.json).
