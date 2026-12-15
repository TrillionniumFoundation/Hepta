# a860 / 1f8 three-way source candidate

## Status and exact scope

This is a static author candidate, not a generated or qualified product. No product module was imported, no Source/Native/SMT/Lean/MCP method was run, no generator was executed, and no ref or Actions endpoint was written/read. Local verification consists of complete input hash checks, Python AST inspection, exact unified-patch forward/reverse replay, and Git NUL-tree reconstruction.

Inputs are common ancestor `167e21a84ee86a46d62b0c9ec600eb25cfb42e14`, main `a860309959ca8a37475ec9b239ac566687b0a826`, and our `1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b`. Both compare path sets were independently checked against their full leaf maps. The three input trees reconstruct exactly. Main has 47 changes from the ancestor (13 production/source/workflow paths and 34 documentation paths); ours has 104. There are four source/workflow overlaps and two documentation overlaps, including generated SUPPORT.

The resulting tree is `05ced16069e8036a73262f1bc423daac51ec74d9`, with 3,444 leaves / 93,952,459 bytes. Relative to 1f8, 46 leaves differ: 33 additions, 13 modifications, and no deletions. A strict 14-path / 30-hunk text patch covers all reviewed production/source/workflow changes and the merged macro-policy guide. The other 32 leaves are exact main documentation/evidence blobs; their identities and sizes are retained by the complete map without downloading or interpreting the large archives. They are historical upstream records, not independent execution evidence for this candidate.

Forty-one complete source/document inputs (34 unique Git blobs) were materialized and verified. Eight additional direct producer/test dependencies were read and pinned. Full leaf maps establish preservation of the remainder; this is not a claim to have reread every unchanged repository body.

## Resolution by responsibility

| Area | Resolution | Result and boundary |
| --- | --- | --- |
| Ordinary CLI and continuation grammar | Take main exact `hepta/cli.py` and `hepta/hia_cli_native.py` | Detect the declared assembly header once; otherwise use the existing JSON Core verifier. A rejected assembly input is not retried as JSON. The continuation's operation 4 uses the same admission selection. Existing parser/admission and producer checks remain. |
| Build discovery and route inventory | Take main exact `hia_core_api.py` and `hia_routes.py` | Add detached descriptors for the five existing explicit producers. `native` remains the default; a target does not select a backend. Selfhost still requires both compiler-manifest arguments. Research LLVM/interpreter routes do not acquire public build selectors. Existing build and execute dispatch bodies are unchanged. |
| NDU budgeting | Merge both original deltas | Our re-observation after request preparation remains immediately before native dispatch. Main's final allowance check remains before returning continuation advice. They protect different intervals. Native request/ranking observations, failed attempts, original ledger costs, DENY_ALL and execution_authorized=false remain intact. |
| Campaign replay | Take main exact campaign implementation | Replay the retained original request, response, selected plan and final allowance; retain exact receipt/next-state binding. An old record without a final observation is not upgraded into a timing guarantee. Native/build identity checks are still separate. |
| NDU tests | Preserve both sets plus five clock-list synchronizations | Add one same-value 100ns sample only on branches that now reach our predispatch observation. Keep the old ranking, native-return and final times. All assertion ASTs and all method identities from both parents remain. Stop-guard branches that do not dispatch receive no extra sample. |
| Source workflow and registry | Literal three-way union | Preserve all 160 ours Source selectors and add main's three selectors; merged set is 163 unique. SOURCE_FILES retains the complete unique union, including existing duplicate literals. Our selected-certificate selector remains. |
| Fixed exact-pair workflow | Keep main exact historical file | It still selects Hepta f9d700 and Runtime70ff. It does not qualify this candidate and must not be silently rebound. Its push filter only matches the independent audit/hia-runtime-pair-* branch plus its workflow path. |
| Macro guide | Merge both explanatory deltas | Both the predispatch and final-advice checks remain documented. No time limit or hard real-time claim is added. |
| Generated SUPPORT | Keep exact 1f8 body, explicitly STALE | It must be produced by the actual official generator after Root adds any pending proof changes. Main's generated source hashes are not manually merged into ours. |

## Five fixed-clock adaptations

The mechanically merged test file would consume an extra `perf_counter_ns` value in tests authored on main before our predispatch check existed. This was found statically; it is not an observed test failure. The candidate changes only these five method bodies:

1. `test_final_controller_check_withdraws_stale_native_advice_but_keeps_its_evidence`: `[0,100,200,301]` becomes `[0,100,100,200,301]`.
2. `test_final_native_advice_boundary_does_not_round_up_or_discard_available_time`: insert the same 100ns observation before 200 and the case's final elapsed value.
3. `test_native_campaign_replay_preserves_tie_selection_and_failed_attempt_costs`: insert 100 before the old 200/300 pair.
4. `test_native_campaign_does_not_invent_a_final_observation_for_legacy_advice`: the same insertion.
5. `test_native_campaign_preserves_current_abstention_paths_without_inventing_final_checks`: insert the read for `after_native` and `empty`, but preserve `stop_guard`'s original sequence.

The test-definition union is 53 methods (main51, ours48, ancestor46). Every parent's existing assertion AST list equals the corresponding final list. Our two request-preparation controls and the previously fixed installation clock ending at400 remain unchanged. No test was executed here; actual merged-source execution is still required.

## Source and downstream compatibility

The three newly selected modules are `tests.test_hia_build_profiles`, `tests.test_hia_macro_campaign`, and `tests.test_hia_macro_strong_control`. Main's five new final-budget tests are retained inside the already selected macro-policy module. The complete Source selector set is the exact union of the two branches (main149, ours160, final163); this counts selectors, not executed test IDs.

The four new explicit SOURCE_FILES registrations are those three test files and `tools/qualify_hia_macro_campaign.py`. Literal counts are ancestor908/main912/ours959/final963; unique counts are897/901/948/952. Existing duplicate literals are retained. The future support source_identity size must be observed from official output, not treated as a result of these static counts.

Main's build-profile controls exercise real object emission as data for the four hosted backends, not execution of emitted code. The existing native CLI continuation method additionally covers both JSON and assembly across its original platforms. These checks must be performed against the final merged source; old branch results cannot cover the new input dispatch.

The compact-reference production/test files, selected-certificate helper/test/qualifier, checked-data Core/assembly changes, bounded JSON changes, compiler workspace/adapter/producer/bridge, native catalog generator, and existing Formal workflow all retain exact 1f8 identities in this candidate. These are directly asserted in the static check. Verifier's pending actual sixth-SMT bridge is not incorporated here and has no path overlap with the 14 reviewed bodies; adding it will create a different source map/tree and require its own identity join.

## Required official generation and actual validation

After Root freezes the combined source, use the existing official two-round chain, preserving the original supervisor and budgets:

1. `python -I -B tools/generate_hia_agent_native_contract.py`
2. `python -B -m tools.generate_hia_agent_journal`
3. `python -I -B tests/test_hia_selfhost_language_coverage.py --generate-inventory`
4. `python -I -B tools/generate_hia_selfhost_contract.py`
5. The same support generator with `--check`.

Keep the known derived allowlist (catalog, schema check, journal source, language coverage, SUPPORT) and require complete two-round body/map stability. Preserve any original resource-object `--check` prerequisites of the reused carrier. The generator already carried by 1f8 remains exact; no SHA or generated summary is edited by this merge.

The narrow affected Source selectors are the macro-policy, strong-control, campaign, build-profile, Agent entry, route, and CLI Source classes/modules. Their current definitions total105 methods (53+15+19+5+6+4+3); this is an AST inventory, not an execution denominator. Root can use the existing full Source gate instead of an extra overlapping run. The existing Native gate must still cover the changed CLI continuation body and the unchanged full cold/keyword matrix at its original180-second and two-worker bounds. No new qualification workflow is required. The exact-pair audit workflow remains a historical fixed pair and must not stand in for those current-source gates.

The new final-advice check samples a point in time and can withdraw advice; it does not reserve future execution time, refund work, grant execution authority, or prove economic benefit. The compact JSON change has no measured performance claim here. Whole-language compilation, ABI correctness, global backend equivalence, and a full-f0 two-second success are not established by these static changes.

## Reviewable artifacts

`candidate.patch` is the strict14/30 source patch against1f8. `author-bundle.json` contains every complete before/after body in that patch, input pins, resolution leaves and static checks. `candidate-map.json` is the complete3444-leaf author map. `exact-upstream-document-leaves.json` enumerates the32 main-exact documentation leaves. `clock-fixture-static-delta.patch` isolates the five semantic clock-fixture adaptations. `input-metadata.json` contains both compares, the ancestor map and all materialized input identities. `author_merge.py` is the pure static reconstruction method.

No remaining confirmed static blocker was identified in this reviewed composition. The complete candidate remains unexecuted with generated metadata stale.
