# HIA: current implementation and acceptance

HIA has an independent typed abstract-assembly language, direct machine-code paths and a bounded selfhosting compiler. Whole backend/Core/product migration, unconditional safety and universal Rust/C++ performance superiority remain unestablished.

[Chinese architecture audit](audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md) · [Structured evidence and blockers](audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.json)

Snapshot: **2026-12-12 12:06:02 UTC**. Original hosted CI was last reviewed during **11:40:05–11:41:45 UTC**. Historical records retain their original source and observation time. Documentation publication creates no source qualification, main merge or production activation.

## Published work and current acceptance

| Slice | Source | Result and boundary |
| --- | --- | --- |
| Ordinary MCP with two HIA ARM64 byte owners | [5e52a3f / PR1290](https://github.com/TrillionniumFoundation/Hepta/pull/1290), tree3a85 | Source39, fresh cold11/5049/38 and Native11 passed. Scalar lowering and object wrapping enter HIA; hosted input/Core/storage duties remain. |
| Core-admission source inventory | [af936a9 / PR1292](https://github.com/TrillionniumFoundation/Hepta/pull/1292), tree874ee | Completes the actual 32-file import closure. Formal112, Source39, fresh cold11/5049/38 and Native11 passed. Original 5e52 formal failures remain. |
| Runtime native ARM pairing | [9ba5bb5 / PR455](https://github.com/TrillionniumFoundation/hepta-runtime/pull/455), tree0b653 | Pins 5e52; Source11/72/29 passed. New joint acceptance remains pending. A narrow successor updates both pins to af936 and fixes feat/** PR CI selection. |
| Immutable observer digest reuse | [537aba2 / PR1291](https://github.com/TrillionniumFoundation/Hepta/pull/1291), tree72b31 | Source10, NativeObserver11, classic11/5049/38 and module5/5163/38 passed under original budgets. No generated-code speed or general module-ABI claim. |
| Core + lowerer + container | Frozen tree4ea115c8839c7462bde1f555a2d98922353c6e8f, parentaf936 | Metadata only: 3204 files, 22 changed paths, generation idempotent, Core closure32. Actual Source79/Native20/observer11 and original regressions remain pending. |

[Inventory qualification](audit/evidence/af936-core-source-inventory-publication.json) · [Runtime Source](audit/evidence/runtime-9ba5-source.json) · [Observer campaign](audit/evidence/537aba-observer-original-campaign.json)

P1 imports only the two exact common observer files from 537. It does not import the separate keyword-module family or claim integration of the entire 537 branch.

## Actual Mac and razr execution

The **22 standalone retained 5e52 objects** have successful original device observations: **11 programs /868 inputs on each device**. Results, full x0, x18, x19–x29, restored/aligned SP and complete loaded function text before/after matched. Mac RX permissions were observed; Android RX permissions were not. Phone temporary files and directory were cleaned.

These standalone objects are distinct from the two ordinary installed MCP objects. Consumers re-emitted no HIA. Root independently read complete stdout streams and final executables; a separate read-only BigInt checker recomputed arithmetic, integer ABI and whole-text observations.

The exact Core/cases/object/text identities also match historical 0aaa supplied-object proof subjects: 110 old query-execution records, 28 distinct SMT2 contents, **zero new queries**. The exact-subject join preserves different old proof/new run identities; it transfers no source qualification or whole-backend proof. [Complete device evidence and methods](audit/evidence/5e52-retained-arm-device/README.md).

The finite integer corpus does not qualify FP/SIMD, JNI/Bionic apps, all ARM instructions, phone-side compilation, system services, Windows/iOS, GPU/NPU or a complete release. Audit wall times are not performance benchmarks.

## Original CI and failures

The [recorded CI snapshot](audit/evidence/original-ci-snapshot-20261212T1142.json) observed:

- 5e52: both source jobs succeeded, with 585 in each final aggregate. Formal retained known inventory failures; NDU succeeded; native jobs were running.
- 537: push source succeeded, with a separate 23-test keyword/source group and 555-test final aggregate. Six other checks were queued. A run endpoint still reported queued despite its completed job/check; both facts are retained.
- Runtime9ba: provider work was at step7, four jobs were queued, and push prospective-merge was explicitly skipped. Untriggered or skipped work is not PASS.

The failed tree 74a096 Native10, 3650 language-inventory failures, c220 push module timeout, a7 CLI failures and c3 Runtime harness failure remain original failures. Later fixes have separate sources/evidence. Earlier 46ee/a7 Runtime acceptance remains valid for that historical pair; it cannot qualify 9ba/5e52, the af936 successor or P1.

## Remaining ownership and acceptance

1. Complete changed Runtime pairing, exact new pins, Rust and real stdio/SSH, including prospective merge selection.
2. Qualify the frozen three-owner composition against matching source, original limits, actual installed callers and helper/request/journal/budget/caller-view/scheduling regressions.
3. Connect existing HIA raw JSON decoder/canonicalizer to the two actual Core artifact callers, preserving edit/Core budgets, errors and replay. [Exact ownership review](audit/evidence/af936-hosted-ownership-next-slice.md).
4. Complete packet marshalling, canonical authoring, persistent authority, publication/recovery and ordinary product responsibilities before retiring current owners.
5. Meet original capacity deadlines and develop general module ABI/linking. Common observer integration does not close the separate keyword-module branch.
6. Qualify real OS/CPU/ABI/system interfaces, extend proof/implementation correspondence, and measure Agent/NDU benefits with equal budgets and complete costs.

Whole Runtime migration remains **229 OPEN /0 qualified /NOT_REVERIFIED**. This is migration acceptance, not 229 Rust compilation errors. An external Rust MCP bridge does not negate HIA's language independence; an all-HIA product is a broader objective.

File counts are inventories, not migration percentages. The [previous immutable index](https://github.com/TrillionniumFoundation/Hepta/blob/6a52173cae59b635d4357abdc9eae069b3049990/docs/CURRENT.md) preserves earlier state. This update records finite new device executions and published fixes; it claims no whole-product completion, universal safety/performance or 40-hour elapsed duration.
