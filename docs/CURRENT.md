# HIA: current implementation and acceptance

HIA has an independent typed abstract-assembly language, direct machine-code paths and a bounded selfhosting compiler. Whole backend/Core/product migration, unconditional safety and universal Rust/C++ performance superiority remain unestablished.

[Chinese architecture audit](audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md) · [Current blockers and evidence](audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.json)

Snapshot: **2026-12-13T02:41:28Z**. This page and audit section17 contain the current operational state. Earlier snapshots retain their original observations.

## Published products

| Source | Actual acceptance | Remaining boundary |
| --- | --- | --- |
| Keyword bd2/ac7, [PR1296](https://github.com/TrillionniumFoundation/Hepta/pull/1296) | Both original Core runs passed Source26/Native82; Formal/NDU passed | Whole selfhost is not inferred |
| Typed **9e6ffec/aecd65**, [PR1297](https://github.com/TrillionniumFoundation/Hepta/pull/1297) | Metadata fully accepted;16 exact changed files published;3237 source files/85,070,975 bytes/1040 closure files | Normal Core CI and separate Source32/cold/Native6 pending |
| Six native owners048/146b, [PR1295](https://github.com/TrillionniumFoundation/Hepta/pull/1295) | Original Source/cold/native passed; complete33,390,025-byte nested report read | Fresh platform objects/device acceptance pending |
| Runtime b5af/46cca9, [PR459](https://github.com/TrillionniumFoundation/hepta-runtime/pull/459) | HIA95, hygiene, common/audited passed; both original PR lanes now passed both feature modes and release checks | Original push's one failed fixture is retained |
| Runtime **23aa91f/fcbbc9**, [PR460](https://github.com/TrillionniumFoundation/hepta-runtime/pull/460) | One test file gains explicit flush before separate-FD admission | Its own normal CI remains in progress/queued |

## Typed source and qualification

Original e06 artifact16647163493 was recovered as4,565,316 ZIP bytes; all164 members passed CRC/SHA checks. All42 commands/84 streams were retained, every command returned0 without timeout, and two official generation rounds agreed. Complete source/index, deterministic tree and all16 published files were independently checked. Product **9e6ffecbb022d18ebbacf97edbe96ec2878fb9f1**, tree **aecd65cf36d4d9ad3096b9f843591550da30e7f4**, has sole parentbd2. [Original index](audit/evidence/module-successors/typed-eof-original-index.json) · [Exact ZIP](audit/evidence/module-successors/typed-eof-original.zip) · [Root acceptance](audit/evidence/module-successors/typed-product-root-acceptance.json) · [Independent acceptance](audit/evidence/module-successors/typed-product-independent-acceptance.json).

The bounded Linux x86-64 pure scalar profile adds HIA-owned typed interfaces, direct calls and relocation/link handling. It supports u64/usize/u32/u8/bool/u16, up to16 parameters and one result. General memory/resource/CFG and recursive modules are outside this profile; Python still owns admission/framing/publication.

Controller **7974d68**, sole parent9e6, binds11 exact original metadata files and runs unchanged Source32 → one fresh matching-source cold → Native6. [Run49056849391](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49056849391) is queued. Original budgets remain:120/180/180 seconds, Native command150, compiler20, own-child2 and cleanup3. [Activation](audit/evidence/module-successors/typed-qualification-root-activation.json). The deferred complete Core Source gate remains in the normal product workflow. Metadata acceptance is not native qualification.

Original a57 failure, the one-LF EOF repair, first empty-log transport failure and first164-member policy refusal remain historical evidence. Historical descendant inventory completeness remains false where originally recorded.

## Runtime original results and fixture repair

Original b5af PR run49039216252 succeeded in both exact-head job150841336639 and prospective-merge job150841336951. Each passed all-features2794 tests/46 skipped and no-default2749 tests/34 skipped, with exact HIA95/trust12 names checked per mode. Each passed CI-contract6, release cancellation/recovery and backpressure. Actual merge checkout7b1444c has the same tree46cca9; release binary hashes also matched. [Both lanes](audit/evidence/runtime-successors/six-owner-original-pr-both.json) · [Exact log](audit/evidence/runtime-successors/six-owner-original-pr-exact.log) · [Merge log](audit/evidence/runtime-successors/six-owner-original-pr-merge.log).

Original push49039188709 still failed2793/2794: a cancellation fixture encountered an unsafe owner-record length. Its actual numeric length was not recorded; no-default/release were skipped. The PR passes do not erase that failure.

Successor23aa adds only a comment and `record.flush().await.unwrap()` before dropping the Tokio file and admitting it through a separate standard FD. It waits for the queued write; it does not assert crash durability or weaken admission. [Exact authoring/review](audit/evidence/runtime-successors/cancellation-fixture-flush-authoring.json).

The real b5af parity CLI actually ran in run49048286105/job150870912198: exit3, stdout1329 bytes, stderr0,229 OPEN/0 qualified/NOT_REVERIFIED. Source136 remains disabled/unexecuted. [Original CLI evidence](audit/evidence/runtime-successors/real-parity-cli-original.json) · [Complete log](audit/evidence/runtime-successors/real-parity-cli-original.log).

## Platform environment repairs

Producer f390/run49045952501 failed before production. All19 artifact members were recovered. Five Git commands passed; the original trusted-Python composite custody guard rejected the interpreter. Its actual stat was not retained, so the exact failed conjunct stays **UNKNOWN**. [Exact original ZIP](audit/evidence/048744-six-owner/hosted-producer-v2-original.zip).

Reviewed successor **647fb58/tree12ba1d**, sole parent048, observes the actual hosted interpreter first. If needed and actually permitted, a fixed helper uses noninteractive sudo to set that same executable's UID to0 and remove022 write bits while preserving every byte. It then re-enters the unchanged trusted-Python guard and repeats the closed-environment startup probe. Already-compliant files are unchanged. Six formal methods, their958-byte manifest and budgets remain identical. Actual sudo/tool/UID observations remain pending; whole privileged-descendant cleanup is not claimed. [Root activation](audit/evidence/048744-six-owner/hosted-producer-v3-root-activation.json) · [Independent review](audit/evidence/048744-six-owner/hosted-producer-v3-independent.json) · [Queued run49056982464](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49056982464).

Distinct consumer1e3c recorded uid1001,nlink1,17,856-byte Python and mode0777, identifying its non022 failure. This does not diagnose the producer's missing stat. Repair **dc77a35/treea42c81**, sole parent1e3c, permits only the observed same-UID single-link0777→0755 narrowing with complete same-FD before/after comparison. [Original failure](audit/evidence/048744-six-owner/consumer-tools-original-failure.json) · [Root activation](audit/evidence/048744-six-owner/consumer-mode-root-activation.json) · [Queued run49052079042](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49052079042).

New ARM objects/device executions remain0. Historical11-program/868-input results do not qualify these new sources.

## Next source work and scope

Helper-v2's15 authored paths have an exact actual9e6 before-map review:8 existing files match and7 are absent. Its metadata-only controller passed independent review and is published as5714195/tree8d276a with sole parent9e6; [run49057464552](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49057464552) is queued. The six controller files retain the fixed15-author input and original180+3/30/15 limits. [Root activation](audit/evidence/module-successors/helper-v2-metadata-root-activation.json) · [Independent review](audit/evidence/module-successors/helper-v2-metadata-independent.json).18 final paths/3245 source files/1048 closure files/73 components are expected assertions, not observed output. No generation, Source5 or Native4 result is claimed. [Actual before review](audit/evidence/module-successors/helper-v2-actual-typed-before.json).

Canonical HIA authoring, general module/memory/resource/CFG semantics, durable product callers, complete target interfaces, implementation-level proof and full-cost NDU/performance remain open. FP/SIMD, JNI/Bionic apps, GPU/NPU, Windows PE and phone-hosted compilation remain unestablished.

Independent main rereads remained Hepta4eb5d12 and Runtime7f0d5f1; source work stays on review branches. These docs do not merge main or activate production. [Ref evidence](audit/evidence/current-main-ref-comparison.json).

[Previous immutable snapshot](https://github.com/TrillionniumFoundation/Hepta/blob/faf94f940d1e2d7d6d606394a3145b6b5cdf1e88/docs/CURRENT.md)

[Original publication and queue APIs](audit/evidence/v18-publication-and-queue-receipt.json) · [Runtime successor CI progress](audit/evidence/runtime-successors/cancellation-fixture-original-ci-progress.json)
