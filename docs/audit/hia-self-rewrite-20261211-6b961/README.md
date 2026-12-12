# Native source contract and constructor regeneration repair

The original native run at `177477c5d0c097446f4df90a1ae2a47e1ff7f5b4` stopped during stage s6. Its HIA contract producer had returned successfully, but the produced complete contract disagreed with the committed contract at 30 source hashes. The failed native owner exited 74 without timing out.

This change installs the exact 371,742 bytes recovered from that actual native stdout, after checking the complete 1,877-file map against the current native authority and preserving every metadata field. It does not manufacture the output with the hosted writer, change source membership, increase a deadline or transfer the failed run into a successful cold qualification. The producer's input self row was the existing committed contract; the native producer excludes that self row from its output map.

The constructor author now reapplies the existing strict nominal request admission and command dispatch transforms to its freshly authored complete owner. Both transforms still validate their complete predecessor bytes. Empty-directory and repeated regeneration reproduce all three retained output files without reading predecessor fixtures or copying an existing generated owner.

The repair passed 34 contract, input-capture and constructor source tests on CPython 3.12.16, with zero failures, errors or skips. The subsequent complete native cold result is recorded below. Downstream release, installation, Worker, MCP and adoption gates retain their separate required scopes.

The machine-readable [repair record](native-contract-repair.json) identifies the original artifact, exact journal member and record, product hashes and changed paths. Original failure: [workflow run 48811819742](https://github.com/TrillionniumFoundation/Hepta/actions/runs/48811819742), [native job 150076901757](https://github.com/TrillionniumFoundation/Hepta/actions/runs/48811819742/job/150076901757).

## Complete native cold replay

Public commit `5e29f485d79fe4bcdd05f0f19fe9d9191556af27`, tree
`27c04ecc9a34e9de484a7cd212d499f7bea3c7ab`, completed the original native
cold campaign on ROG with `NATIVE_COLD_SELFHOST_REPLAY_PASS`. Its 60 phases
retain all 479,890 executed nodes, sealed archives and confirmed cleanup.
All 14 report checks and all 19 qualification families, for both the original
and modified compilers, passed. The captured source inventory has 1,878 entries.

The actual B1, B2 and B3 compiler flats have the same SHA-256:
`cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03`.
The complete launch, including bootstrap construction, took 189.271 seconds.
The nested cold work took 86.101 seconds and cleanup took 0.026 seconds,
within the unchanged 180-second work and 3-second cleanup limits. The
Python observer was CPython 3.14.4; this is a physical native run, not a claim
that the hosted CI jobs have passed.

The [qualification record](native-cold-qualified.json) binds the actual public
source, command, process-owner receipt, generation hashes and previous failed
attempts. The [complete original report](native-cold-report.json.gz) is a
lossless gzip copy of the native-produced JSON. Its uncompressed SHA-256 is
`31bb4f725f7ccfa19f0a4a39b58aac65fdf41c1560e8afcfbdde9559877a8194`.

The earlier AI MAX run at `2576b74d3d6538af6f03f2e6d2398cb393c4c300`
timed out inside the original 180-second cold owner after 30 phase journals.
The first ROG output path was rejected because of the existing `/tmp/.git`
ancestor; the successful attempt used a new private directory under the
account's home. Neither refusal was converted into a pass or addressed by
relaxing a budget, disabling tracing or changing the output-path guard.

This result qualifies the named complete cold campaign. It does not claim
installed Worker or MCP behavior, activation, retirement of old running
references, whole native delivery, or qualification of a later Git commit.

## Ordinary release link input repair

The native ordinary release on `5e29f485` reached the final nominal object link with an 8,442,406-byte packed input. The static linker correctly refused it with exit 3 at its unchanged 8,388,608-byte limit. The outer release owner returned 74.

The shared report source now groups fixed literal appends through four small HIA helpers. Expanding those calls recovers every complete original function; the helpers keep each byte store and its ordering, including partial writes before bounds traps. The original 16-parameter, source, image and linker limits remain unchanged. Native compiler output shrank from 542,621 to 486,758 bytes. All 33 actual native component comparisons passed, as did five source controls. The report also regenerates its stale embedded adapter fingerprint from the actual adapter bytes. The expanded comparison reference uses that same current fingerprint.

`native-release-link-budget.json` records the failed release, native component observations and actual native contract-producer output. These are component results. A fresh complete cold replay and ordinary release remain required before marking this repair as a complete release qualification.

## Fresh cold replay after the link-input repair

Public commit `0ce63b2289828019a2f79bdc41562a1fde273fa1`, tree
`b53aebbb52788247e176f720232b6a1f8e42ec6d`, passed a new complete native cold
campaign. All 60 phases, 479,890 retained nodes, 14 checks and 19 qualification
families for both compilers passed, with all 1,878 captured source entries.
B1/B2/B3 again match `cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03`.
The nested work took 87.362 seconds under the original 180-second limit; cleanup
took 0.016 seconds under its original 3-second limit. The complete launch took
187.114 seconds, including bootstrap construction.

The subsequent complete distribution attempt failed after 648.244 seconds.
Bootstrap and post-bootstrap completed; ordinary release returned 65 and the
outer native owner returned 74. Neither timed out, and cleanup was confirmed.
The last observed child calls returned zero, so this is a later internal
validation failure, separately retained from the previous link-input refusal.
Its cause is still being diagnosed. Installation, wheel, Worker, MCP, adoption
and retirement remain unqualified by this attempt.

The [current qualification and failure record](native-cold-r6-qualified.json)
and [complete native report](native-cold-r6-report.json.gz) retain these separate
outcomes. This record does not qualify later source commits or queued GitHub
workflows.

## Root replay repair and complete R11 native distribution

The later R10b run retained a complete 1,879-source cold replay with all
60 phases, 479,890 nodes, 14 checks and 19 families for both compilers. Its
nested work took 82.055 seconds and cleanup took 0.018 seconds under the
unchanged limits. Its ordinary release still failed after 748.598 seconds.
The [R10b record](native-cold-r10b-qualified.json) retains that failure
separately from the successful cold campaign.

An independent strict Root4 replay reached a stale proof-catalog identity at
node 505 after 233 actual calls and 156 comparisons. That independent refusal
is not presented as a node diagnosis recovered from the failed release's
original trace. Seventeen exact identity literals were updated without changing
the replay graph, budgets or predicates. The complete subsequent strict replay
made 588 actual calls and produced the 12,948,240-byte root with SHA-256
`cd60f433983aa6ec337241a6c0847cb66ba9586440ac139fdd2fdcc01c6b81ef`.
The native source contract was regenerated by the actual HIA producer and
checked against all 1,879 source members.

Public commit `9b6765039148200f2181d47ca19afa3e3aab414d`, tree
`b34e74af07ee6e6d730ef4e62be5b47084e68a90`, then passed a fresh complete
cold replay and the complete ordinary native command distribution on ROG.
The source checkout was clean both at launch and at termination. Cold retained
all 60 phases, 479,890 nodes, 14 checks and 19 qualification families for both
compilers. The nested cold work took 87.188 seconds and cleanup took 0.017
seconds, within the original 180-second and 3-second limits. B1/B2/B3 again
match the compiler hash recorded above.

The native distribution owner completed in 2,472.912 seconds with return code
zero, terminal leader and descendant receipts, unchanged physical inputs and
only native descendants in its execution trace. The complete wrapper, including
the fresh checkout and cold replay, completed in 2,744.903 seconds. Its
`complete-native-command-distribution` result contains a 333,847,511-byte
`store.hiapack` and a 333,904,316-byte wheel. Complete archive readback checked
376 archive members and 372 payload members and reported no hosted runtime
files. The release includes the same Root4 product independently exercised
by the 588-call replay.

The [R11 qualification record](native-cold-r11-qualified.json) binds the
source commit, timings, artifacts, full receipts and their SHA-256 values.
The complete [cold report](native-cold-r11-report.json.gz),
[wrapper result](r11-native-r11-result.json.gz),
[observer report](r11-distribution-observer-build.json.gz) and
[distribution report](r11-distribution-build.json.gz) are lossless gzip
copies, checked byte-for-byte against their original files. The complete
member maps remain in the original report, rather than being replaced by
only a count or digest.

This qualifies the named source revision's cold replay and distribution
construction. Installed Worker execution, live MCP behavior, default activation,
old-runtime retirement, all-branch consolidation and the later working source
aggregate remain separate, unqualified gates. Neither the bridge nor the
wrapper grants whole native delivery qualification.
