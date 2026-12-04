# Selector source closure: adapter and role-zero policy

This revision fixes two concrete dependencies exposed by ordinary source regeneration and independent review. It keeps the original SSE2 selector implementation, source authority, native budgets and qualification rules. It modifies nine existing source, control and registration files relative to `5c093756fd7a58daa368824e480ba89fe2356101`; the accompanying files preserve actual prior outcomes and the bounded checks below.

## Checked nominal adapter

The original Core source job `145112495577`, from immutable commit `1653b57c808afc73c4f641a6aa2d3f9031dde049`, failed the ordinary regeneration check. Its only generated-file diff was `examples/hia_bootstrap/core_edit/nominal_build_adapter.hepta`: the checked source still embedded the older object, despite the changed `hia_core_edit_build_object.S`.

All twelve original unified-diff hunks were applied to the complete original 287,070-byte Git blob `29b337234926cd65dfdeb691428c32e3e2c9da32`, with exact old-context and old/new hunk-count checks. The recovered 292,196-byte output has the exact original job's new Git identity `2447aa040d8677838003158fcadf2970b9df4cf6`, SHA-256 `a34dafe5e3be2234f7223e759c4218c49ff673c506ce25f865ad36275f7e3eae`. The complete original job log and diff are retained. No missing output was reconstructed from a summary.

The new focused source-binding test was actually run against the complete old template and the recovered new template. The old template failed the current expanded-source SHA comparison: one test, one failure, zero errors, 1.308336672 seconds. The same test passed with the recovered template in 1.239342165 seconds. All 148 captured source pins remained identical across this two-episode pure regression. It interprets HIA through the existing Core reference VM; its ELF object is data and is never mapped or executed.

## Role-zero link policy

Independent review then found that `source_core_edit_link.hepta` still required the old role-zero source and object digests. The original normal generator only refreshed the separate role-fifteen constructor pin. A template's self-consistent hashes therefore did not establish passage through the actual link policy.

The normal `generate_hia_core_edit_templates.py` author now also calls `refresh_nominal_build_pin`. That function requires the existing role-zero/template mapping, expands the same original register relay and uses the same bounded assembler helper as the template author. It changes only the existing four source-digest words and four object-digest words in `pin_0`. The original constructor refresher, role predicates, source-kind predicates, complete SHA comparisons and all other policy operations remain unchanged. No acceptance fallback is introduced.

The complete recovered template was actually interpreted to obtain its 27,312-byte record and 27,240-byte ELF object as data. Its expanded 65,433-byte source hashes to `2ef5682664ec0e85086fa40789549de43b8a4a44f07431d52afe8e15be02d146`; its complete object hashes to `e6ea19045ff0b7b688652c160ce1d6a2f3fddf15f0a5bebfc8d871cf5fef23dc`. The revised policy uses those exact eight words.

The focused policy test was actually run against the complete original policy and the revised policy. The original policy produced four assertion failures: it rejected both current digests and retained both stale digests. The revised policy passed. Each episode made 73 Core VM calls, including individual changes to all 32 bytes of each digest, stale-digest refusal and invalid role/source-kind refusal. The original episode took 2.453539560 seconds; the revised episode took 2.471813352 seconds. All 149 captured source pins were stable. A preceding harness parse error occurred before any test; the exact rejected harness and terminal error are preserved separately.

Independent whole-file inverse review verified that restoring only the eight digest constants recovers the complete original 356,937-byte policy, and removing only the new helper/call recovers the complete original author. Its exact report is `ROLE-ZERO-INVERSE-REVIEW.json`. The preceding six-source connection review is preserved in `connection-source-review` with its original scope. Neither review ran an author, assembler, linker or native target.

## Fixed registration and remaining gates

The revised candidate contains 28 declared source/test files and exactly thirteen changes to existing native source inputs. Its dedicated first-CI control denominator is 26. The previous 23/23 result and the UNKNOWN local session 7341 remain separately identified. The source-only CI keeps 512 MiB, 120 CPU seconds, 120 wall seconds and 3 cleanup seconds; it forbids target loading, child processes and provider/network access. The native contract author retains the original seven roots, fourteen preseed sources, fifty-three preseed calls and all original command limits. The source authority path set, qualification metadata and acceptance rules are unchanged.

A separate static closure check actually verified all 28 current source pins, thirteen native deltas, four workflow Python blocks and the exact control denominator. It confirmed the two added checked sources remain within the original 128-function, 1536-block and 8192-instruction bounds: the nominal adapter has 35 functions, 56 blocks and 6210 instructions; the link policy has 33 functions, 696 blocks and 7580 instructions. Its measured span was 1.146620651 seconds. All source pins were stable, and no target/native/provider operation occurred.

The normal regeneration job must still reproduce both checked files through the actual author and assembler. The original native contract producer must generate the contract for this new complete source closure. That output must then be frozen and admitted through the ordinary clean-source, cold, link and delivery gates. At publication of this revision, those new candidate outcomes are pending. The eleven-input contract from original run 47359528897 is evidence only and is not substituted for the new closure.

No original failure or UNKNOWN episode is replayed or removed. No private maintenance task, model turn, native performance comparison, installed package qualification or whole-study admission is created. The fixed original 379b package, failed original 77-case validation, pending ABI staging identity and AI395 common window remain separate. Complete economic cost remains null.
