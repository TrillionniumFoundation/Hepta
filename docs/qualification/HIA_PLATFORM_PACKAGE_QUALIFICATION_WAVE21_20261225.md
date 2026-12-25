# Wave21 cross-platform, package and Mac Runtime qualification delta — 2026-12-25

This is an additive, read-only evidence reconciliation of the
[earlier pinned platform matrix](HIA_PLATFORM_PACKAGE_QUALIFICATION_20261225.md)
from [#2171](https://github.com/TrillionniumFoundation/Hepta/pull/2171).
Its historical evidence, source and job identities remain unchanged.
The audit itself does not run code, change an owner, install a package, retry
a refusal or establish new execution qualification.

## Exact subjects

| Subject | Observed immutable commit/tree | Scope |
| --- | --- | --- |
| Hepta main | [62649f3b05e84ef1309837de52958ca6df8fb923](https://github.com/TrillionniumFoundation/Hepta/commit/62649f3b05e84ef1309837de52958ca6df8fb923) / `189b18b3532ac745743e4deed2d560ec10250f27` | Unchanged main since #2171 |
| [Hepta #2174](https://github.com/TrillionniumFoundation/Hepta/pull/2174) | [7737ab4cab777d132b23d93f920393267f028e9d](https://github.com/TrillionniumFoundation/Hepta/commit/7737ab4cab777d132b23d93f920393267f028e9d) / `78f137354e43ce5ffcd0e8eccb4aefcf477e8a63` | Final published Wave21 joint evidence; tested source tree separately identified as `bd681547c4ae5c22ce911c5cc77cce1fdb72931d` |
| [Hepta #2177](https://github.com/TrillionniumFoundation/Hepta/pull/2177) | [9f31750c53fe47d89415ac98bb470ce2f7fc92d3](https://github.com/TrillionniumFoundation/Hepta/commit/9f31750c53fe47d89415ac98bb470ce2f7fc92d3) / `804a4734754ded398b252e7c68626ab6493a7155` | Current developer sdist/assembly-doc evidence candidate; source-only tested commit/tree `e506f44ec82361c87550726ed8c2f52e58dfdab3` / `42e8a847243f1bd9d4b12483434346052f9baa70`, exact branch starting parent `a751c7a547c0cb17c648e14214516e15a793d8f0`; do not conflate with later evidence-only #2174 head |
| [Hepta #2050](https://github.com/TrillionniumFoundation/Hepta/pull/2050) | [ccb5385a222d43a2f24bb698e2a8a1a8ca49c7a2](https://github.com/TrillionniumFoundation/Hepta/commit/ccb5385a222d43a2f24bb698e2a8a1a8ca49c7a2) | Separate explicit Mac scalar slot Core |
| [Runtime #729](https://github.com/TrillionniumFoundation/hepta-runtime/pull/729) | [c03ee734271e92a5892de3aa068ddd4fc08b4ea0](https://github.com/TrillionniumFoundation/hepta-runtime/commit/c03ee734271e92a5892de3aa068ddd4fc08b4ea0) / `ed7852a2614f220c6efad3d4418ed87e25f1f68c` | Separate Mac ordinary MCP adapter, stacked on #722 |

## Wave21 source/installation/packaging scopes are not interchangeable

The exact [#2174 terminal](https://github.com/TrillionniumFoundation/Hepta/blob/7737ab4cab777d132b23d93f920393267f028e9d/experiments/hia-wave21-native-ingress-layout-joint-20261225/FINAL-TERMINAL.md)
and [summary](https://github.com/TrillionniumFoundation/Hepta/blob/7737ab4cab777d132b23d93f920393267f028e9d/experiments/hia-wave21-native-ingress-layout-joint-20261225/FINAL-SCOPED-SUMMARY.json)
record actual original source and 22 scoped source/installed process groups
on the same sdist-derived wheel SHA-256
`7b8782558796404aa284d807082c7f1b94bb5a4d67c6b22732dd9ab4bcf8b1e1`:

- 10 old four-family groups, including their controls.
- 6 extracted canonical/seven-owner developer groups.
- 4 explicit native original-source ingress groups, including CPython
  3.12/3.14 source and isolated-installed origins.
- 2 live eight-owner layout groups, source and isolated-installed.
  The [installed scoped receipt](https://github.com/TrillionniumFoundation/Hepta/blob/7737ab4cab777d132b23d93f920393267f028e9d/experiments/hia-wave21-native-ingress-layout-joint-20261225/layout-installed-SUMMARY.json)
  records 19,924 actual selected layout crossings and exact prior seven
  receipts; generated-program execution is explicitly false.

These are actual selected author/ingress/layout processes, not 22 targets or
22 production tool routes. The parent reports a 646-member wheel, 205 original
resources and 29 direct data, independently verified 10,572 original source
leaves and 5,496 support pins, and 102 original author records exit0, 96 Core
authors, 264 generated outputs, zero stale outputs. The original partial-sdist
full-source validator refusal is retained. The separately recorded final
summary retains actual/published raw hashes rather than treating redacted
bytes as original bytes. The prior #2165 raw ingress and #2166 layout trace
identities are reused only where newly observed bytes are exact; this audit
did not replay or download those large private/raw archives.

The [#2177 source composition receipt](https://github.com/TrillionniumFoundation/Hepta/blob/9f31750c53fe47d89415ac98bb470ce2f7fc92d3/docs/evidence/hia-wave21-developer-sdist-assembly-doc-regression-20261225/REPORT.json)
records a fresh ordinary PEP517 CPython 3.12.16 archive, 2,388/2,388 declared
members → 2,390/2,390, 3,450 → 3,452 regular members, no missing/mismatched
declared members, exact two added checker/test paths, no removals, 3,444
unchanged regular files, and 11 original packaging tests. Only source identity
changes from 5,496 to 5,497 support pins; nonidentity contract equal. This
receipt explicitly does not run native/installed routes.

The separately recorded [current-source independent archive/wheel readback](https://github.com/TrillionniumFoundation/Hepta/blob/9f31750c53fe47d89415ac98bb470ce2f7fc92d3/docs/evidence/hia-wave21-independent-package-readback-20261225.json)
for e506f44e/42e8a847 verifies 2,390/2,390 declared members, both
`hia_core-0.3.0-py3-none-any.whl` wheels each 7,338,806 bytes, 646/646
regular and RECORD rows, payload bytes equal. The direct and sdist-derived
ZIP SHA-256 differ (and the separate fresh sdist hash differs); exact member
equality is not an assertion of identical archive bytes. Pure-Python wheel tag
is packaging metadata, **not** Windows, Android, Mac or Linux target runtime
qualification.

The independent [original source author readback](https://github.com/TrillionniumFoundation/Hepta/blob/9f31750c53fe47d89415ac98bb470ce2f7fc92d3/docs/evidence/hia-wave21-original-source-author-readback-20261225.json)
for the same source-only commit on Linux x86-64 CPython 3.12.16 reports
10,916 Git leaves before/after, 102 stages rc0, 96 Core authors, 264 outputs,
source derivation CURRENT, with native/formal/release flags false. Distinct
[complete identity coverage check](https://github.com/TrillionniumFoundation/Hepta/blob/9f31750c53fe47d89415ac98bb470ce2f7fc92d3/docs/evidence/hia-wave21-source-pin-coverage-20261225.json)
shows only 2,294/5,497 complete source pins in the sdist, **3,203 absent**,
0 mismatched. This is a measured full-checkout-versus-bounded-developer-package
boundary, not a failed declared-manifest check. No claim is transferred from
the #2174 wheel's 22 actual selected processes to the new package or final
combined release. Current matching cold, full native default/Agent, installed
Runtime, formal and release qualification still require their exact gates.

## Mac ordinary MCP: a new separate observed pair, not part of #2177

The exact [Core Mac catalog](https://github.com/TrillionniumFoundation/Hepta/blob/ccb5385a222d43a2f24bb698e2a8a1a8ca49c7a2/docs/HIA_AGENT_MACOS_ARM64_SCALAR_TOOL_CATALOG.json)
and [#729 embedded Runtime catalog](https://github.com/TrillionniumFoundation/hepta-runtime/blob/c03ee734271e92a5892de3aa068ddd4fc08b4ea0/src/mcp/hia_tool_catalog_macos_arm64_scalar_v1.json)
were independently compared in this audit: **byte-identical** Git blob
`9f7300fc7572998fb97e7761b8a53e1f02592fcd`. It exposes exactly four HIA
tools: describe, artifact, read, scalar_slot; six actions install/publish/
invoke/rollback/recover/status. The [Runtime mode documentation](https://github.com/TrillionniumFoundation/hepta-runtime/blob/c03ee734271e92a5892de3aa068ddd4fc08b4ea0/docs/HIA_MACOS_SCALAR_ORDINARY_SLOTS.md)
and [provider source](https://github.com/TrillionniumFoundation/hepta-runtime/blob/c03ee734271e92a5892de3aa068ddd4fc08b4ea0/src/mcp/hia_macos_scalar_provider.rs)
bind the explicit operator mode, allowed compiler/SDK paths and admitted
Darwin ARM64 host through ordinary SSH Worker; incompatible modes refuse.
One pure scalar Core v8 fn/block, 0–6 u8/u32/u64 args, <=64 ops, one result,
only const and explicit wrapping add/sub/mul; no general ABI, Core effects or
foreign buffers. Existing default/c703 contracts are separate. Exact
generation/epoch CAS, baseline-only rollback, fresh proof/rebuild/recovery,
original-key replay and no recovered old lease. No Linux address-space/cgroup
guarantee or detached-descendant containment claim.

The #729 **PR validation report** states that the actual Rust MCP controller
used installed Core ccb5385a on a Mac through ordinary SSH Worker: all six
actions, two actual native calls, fresh-controller recovery/invocation,
exact replay and refusal after backend binding change, 16 logical business
requests, 15 Mac jobs and four real controllers; original 900+3 budget,
all owners closed; original failed observations retained. Default/c703
component lanes reported 346/235 tests with their original single manual
ignore each. Only compatibility-ledger output changed after the actual
component observation, per that report. These are reported actual scoped
observations, **not** independently replayed raw receipts in this audit,
not final exact combined source pair qualification and not general Mac
runtime support. The audited PR has no attached public raw observation files
among its 19 changed paths.

The [#2177 ordinary registry](https://github.com/TrillionniumFoundation/Hepta/blob/9f31750c53fe47d89415ac98bb470ce2f7fc92d3/docs/HIA_LANGUAGE_REGISTRY.json)
still declares eight build profiles, same registry SHA-256
`fb8f6dfa248f86bcb98d4151e491ec281b18e3873201a8f366e65f91bcdf8d68` as
#2140. Both that registry and its Python inventory lack the explicit Mac
slot mode/source. **This pair is neither integrated nor selected by Wave21.**
No installation/deployment of #729 follows from #2177 package proof.

## Updated target status (read-only GitHub CI inspection)

The native-platform and Windows-specific workflows have the same blobs
as #2171. The current Windows admission implementation is also identical
(`c7c36032b2f116a3f7d602a252551bad3c7f5f48`), so the actual historical
Windows failure in [run 51552985101](https://github.com/TrillionniumFoundation/Hepta/actions/runs/51552985101)
remains a separate open host-admission boundary, no retry or inferred fix.

| Target | New evidence since #2171 and current boundary |
| --- | --- |
| Linux x86-64 | #2174 scoped author/installed evidence and #2177 new source archive/author receipts as above; earlier exact different host cold positive/negative remain valid for their source only. Current main source unchanged. |
| Linux ARM64 | Rechecked exact main [run 51574948821](https://github.com/TrillionniumFoundation/Hepta/actions/runs/51574948821), independent job 159402525102 still completed **success**. Linux x64 sibling remains queued, dependent Mac/scalar jobs not listed; enclosing run queued. Candidate #2177 [PR native run 51721720158](https://github.com/TrillionniumFoundation/Hepta/actions/runs/51721720158) and [push native run 51721711185](https://github.com/TrillionniumFoundation/Hepta/actions/runs/51721711185) both independent jobs queued; no candidate native CI pass. |
| macOS ARM64 | Separate #729/#2050 actual ordinary MCP finite-scalar report, as above. Earlier actual Mac package/physical probes stay attached to exact source/artifacts; Wave21 registry still object-only. Runtime [Mac Rust run 51719565742](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/51719565742) all-features and no-default jobs both queued; no hosted exact-pair Mac release pass. |
| Android ARM64 | No new ordinary native execution/install profile; previous finite actual Bionic DSO probes stay exact artifact scoped. No new device, APK/JNI/service or GPU/NPU gate. |
| Windows x86-64 | No new ordinary profile, failure remains before Windows native execution due original POSIX Capture admission. Existing static PE/COFF/Linux Microsoft ABI source scopes unchanged. |
| Other architecture/accelerators | No new general OS/ISA/install profile. |

At observation, #2177 exact-head 6 PR + 5 push workflows all queued.
Runtime #729 exact-head 9 PR + 2 push workflows all queued. The main native
ARM64 job success is not a whole-workflow PASS. The historical matrix links its
actual log and available artifact metadata; none of those results is relabelled
as a later candidate execution. No source, manifest, generated contract,
runtime, permission, owner, security, admission or original gate changed.
