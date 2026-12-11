# Evidence for the 2026-12-10 HIA architecture audit

This directory accompanies [the Chinese audit](../../HIA_ARCHITECTURE_AUDIT_20261210.md).
Audit date uses America/New_York; raw UTC timestamps remain unchanged.

## Source and execution separation

- Baseline Hepta: `421c2ca28c664cedc14fe3b840bedaa29f9d47c8`, tree `e87aa4d35be4c1f717f0d456f72157618256535d`.
- Public Core API candidate: `7b6a04be83d244dab9987259cc1d0cf942844175`, tree `7b32cda2020d4dea554f76d8db4716132259f247`.
- Runtime catalog candidate: `7f89155adb92a87af0d1c24627cdc51f0a4f47f7`, tree `b3fc6c0e60c076f715f76e1fcd34f4c630327696`.
- Later whole-native integration audit: `804a7b3e9596085d98e78e2fea4a2865d0267175`, tree `747c356ab009a7af94f4436071036b020dd9e2d9`.
- Installed MCP: identified by the exact worker/backend/catalog hashes in its receipt. No Git source commit is inferred for that installation.

The documentation/evidence publication commit is not any of those executed sources.

## Contents

| Entry | Evidence and limits |
| --- | --- |
| [native/README.md](native/README.md) | 92/55/41 test campaigns, exact-source cold outer reports, phase indices, capacity and compatibility review. Campaigns overlap. |
| [native/FULL_EVIDENCE_INDEX.json](native/FULL_EVIDENCE_INDEX.json) | Lengths/hashes/member paths for larger original nested reports retained in a separate full evidence archive. The lightweight directory does not contain those reports or generated images. |
| [verifier/README.md](verifier/README.md) | Seven Lean models/114 checks, 143 and 24 test gates, two preserved environment failures, proof and implementation boundaries. |
| [verifier/cross-platform-audit.json](verifier/cross-platform-audit.json) | Exact platform commits, branch/main comparisons, public evidence, scope and gaps; no device execution by this audit. |
| [installed-mcp-smoke.json](installed-mcp-smoke.json) | Real hosted discovery/import/direct-emission/scoped-verification/evaluation. Same identity artifact, no performance or adoption claim; original expired context and unknown auxiliary read retained. |
| [whole-tree-inventory.json](whole-tree-inventory.json) | Full baseline tracked-file identity inventory. It is not a semantic proof of every line. |
| [internal-import-audit.json](internal-import-audit.json) | Python parse/import inspection and reviewed template imports. |

The native and verifier subdirectories have their own manifests. The root
`SHA256SUMS` covers the published audit evidence files except itself.

The installed cost ledger was completely paged and read, but includes unrelated
unscoped history. Only the current audit's cost fields and original artifact
identity are published; unknown external costs remain unknown. The build
projection omits private filesystem paths. It is explicitly a projection, not
a byte-identical copy of the complete private build receipt.

## Acceptance limits

Both cold campaigns retained the original 180+3-second limits, 11 outer checks,
5,049 nested checks, all 38 phases and owned cleanup. This does not qualify the
whole product, a different native integration source or another target.
The 47-test structural gate has command and contemporaneous observation but
no separately retained raw log. Formal/model and ordinary test counts are not
summed across overlapping campaigns.

The latest integration CI failures are source-specific blockers. A source
repair, generator consistency result, reference ARM workflow, or hosted
runtime integration pass cannot substitute for its complete native cold,
installed lifecycle or device qualification.
