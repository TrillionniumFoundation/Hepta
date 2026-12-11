# Phase consumer and explicit package test domains

These are original observations from this audit session. They are hosted
source and report-data controls, not native, cold or whole-delivery receipts.

## Implementations and observed results

The phase consumer source is committed in `ce0ebe70c`, `2b3f52d09` and
`87029c897333781eec19c0b7fa28036bd1cf217b`. It preserves the complete old
87686e catalog and old reader, adds the complete current 03a712 catalog and
selects it by the explicit v96 source profile in the normal `native_report`
path. Old and current domains each keep 60 phases, 479890 nodes and the
original 180+3 budgets. No report producer or native contract was replaced.

The current/retained catalog gate passed 16/16 methods. Three original
ExecReleaseColdInput ordinary controls passed 3/3. The initial 16-method
attempt had one deferred class-cleanup error after every method passed; its
complete log is retained. The named data suite now runs that original cleanup
before releasing its temporary data directory. No original test body changed.

The package test-domain supervisor is committed in
`a12c5eb563c0c3cdb072aca9db9a3ed259fcdea4`. The three new source-domain checks
passed 3/3. The actual strict current-contract command exited 1 before root's
native-contract merge; the precise source-closure refusal remains in its log.
That result was not converted into current admission.

On ai395, the exact public historical commit
`c648a02f8adef36b10885fed5fa58a74378183c2` has a complete checkout independent
of the current work. Its original complete-manifest method passed directly
and through the new supervisor. The latter captured and verified all 9717
tracked files, 624067132 bytes, actual Git blobs, physical modes and identities
before/after execution. The child called the original `current_sources()`:
1912 native entries, 1911 cold entries, 22 development inputs. The full
14910-byte original class is unchanged. The supervisor source was 13648
bytes, SHA-256 `3e7eea73fed40526093db49ddc354473d3449dc1297c00ef50898a3349abaab8`.
Remote job `1a2638eb150-10ced-7217` finished with exit 0, complete durable logs
and no truncation. Its original method took 0.625 seconds; the whole job also
included complete physical tree capture and rereads.

The first attempt to borrow a partial repository's Git objects failed because
a promisor object was unavailable. It did not run the test. After confirming
that job's terminal failure, a separate public checkout was created and the
original observation succeeded. Both results are retained.

The complete 77-method combination and the final current-contract gate must
still run against root's final public integration. This folder does not claim
those future results. All qualification fields remain false.

## Commands

```sh
python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_current_phase_catalog_successor \
  tests.test_hia_cold_catalog_consumers
python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_exec_release_cold_inputs.ExecReleaseColdInputTests.test_actual_builder_and_independent_reader_keep_native_and_host_domains \
  tests.test_hia_exec_release_cold_inputs.ExecReleaseColdInputTests.test_independent_native_reader_runs_without_site_or_producer_imports \
  tests.test_hia_exec_release_cold_inputs.ExecReleaseColdInputTests.test_real_qualifier_handoff_preserves_original_native_inputs_after_original_first_freeze
python -B tools/run_hia_unittest_gate.py tests.test_hia_native_package_test_domains
python -B tools/qualify_hia_native_package_test_domains.py --mode current-contract
python -B tools/qualify_hia_native_package_test_domains.py --mode historical-control \
  --historical-root /home/qq/hepta-core-audit-44de-package-v1/public-source-c648
```

Local source controls used the system Python 3.13.5 virtual environment at
`/tmp/hepta-audit-44de/retained-integration-system-venv/bin/python`; remote
historical controls used `/usr/bin/python3` 3.14.4. The normal workflow's
combined command omits `--mode` and requires both all original controls and
actual current admission. Only the explicitly labeled diagnostic mode runs
the retained controls without that current gate.

## Independent review

Agent `/root/runtime_tools` independently reviewed `a12c5eb56` without edits.
It found no hidden skipped methods or current-gate bypass: all 77 original
unique IDs/order/count remain, only the declared method changes its input
domain, its complete original class is preserved, and the default workflow
still invokes strict current admission. It correctly distinguished the three
new source checks from the full historical and future 77-method executions.
It noted the memory cost of complete tree capture; the remote 8 GiB job
successfully ran that implementation. This review was read-only and did not
provide an additional independent execution result.
