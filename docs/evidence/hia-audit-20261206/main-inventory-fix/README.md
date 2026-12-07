# Frozen original-core caller inventory repair

Base: `7731beccacec3d9b0b5c8bb8b6fc5196bef3e49e`.

Apply only `inventory-source-only.patch` to the integration worktree based on MCP discovery candidate `b01c3587d94d6d5383b11e138d0761c114bfb9bc`. The six-file patch preserves the independently tested candidate and includes its **7731-derived 918-pin** contract; do not apply that generated contract over the MCP candidate. Run `python -B tools/generate_hia_selfhost_contract.py` and `--check` after merging the five source files to generate the actual integrated 919-pin contract.

The four qualifier harnesses each retain every old 50 caller ID in the same relative order, explicitly add the same four already-present DirectObjectTests deadline regressions, and change both their report denominator and strict execution tuple to 54. No source test method, retained-owner prohibition, strict loader comparison, completeness check, or original budget is removed.

The added source regression only loads the complete four-module test inventory. It executes no native setUpClass or test body. It verifies ordered IDs, uniqueness, the exact module tuple, each report denominator, and each guarded execution tuple.

## Actual focused observations

- Before changing the four harnesses, the new regression produced four failing subtests (one for each stale inventory), zero errors and zero skips.
- After applying the fix and regenerating its contract, all 21 loaded tests in `tests.test_hia_integrated_workflow` and `tests.test_hia_selfhost_contract.SelfhostContractTests` executed and passed in 1.913 seconds. There were no skips, errors, failures, expected failures, or unexpected successes.
- The original retained main checkout remained clean.
- Durable focused job `1a24eaa3798-e37d-162e8` authoritatively succeeded with exit 0, no timeout, complete durable output. A preceding preparation-driver attempt `1a24ea8e697-e37d-162cc` failed at Python parse time (terminal exit 1) before the worktree operation; that syntax error was corrected only after confirming its terminal state. No unknown job was replayed.
- This is source-focused evidence, **not a new cold or native qualification**.

The unchanged main workflow directly exercises these harnesses at native steps 20, 21, 23, 24, 26, 27, and 29. Original main 7731 step 19 passed and step 20 failed on the 50-versus-54 inventory; those observations remain bound to 7731. Steps 21–65 were not executed in that old fail-fast run.

After integration/publication, run the original source and native workflow shells on the exact new head, using a new RUNNER_TEMP and newly matching-source cold report. In particular, do not skip step 20 or reuse the 7731 cold report as evidence for the new head.
