# Current graph admission and complete retained binding tests

The native installation source gate previously passed the current u64 successor
graphs directly to tests for an earlier, exactly pinned construction domain. On
commit `5f3b526cc095e6ca6b31d81b1afeced6d9f06360`, the original 23-method source
prerequisite run failed with six failures and five errors. The 12 source-fixture
methods passed; the 11 retained binding methods received the wrong input domain.

The new gate runs all five normal authors and the existing pinned u64 successor
against all five complete current production graphs. It then constructs a
physical private fixture using exact inverse/forward relations for the five
graphs and `selfhost.hepta`. In that fixture it executes the complete, unchanged
original 11-method test file, verifies all physical inputs again, and repeats
the complete current forward construction. The original source file, method
identities, profile bytes, authorities, production graphs and deadlines remain
unchanged. Ten new refusal controls check scope, identity and mutation failures.

This preserves two explicit claims: current source construction is admitted;
the original test suite still checks its complete original input domain.
It does not transfer earlier native execution, cold-replay or installed-wheel
qualification to changed source. Both workflows now call this gate explicitly.
The new bounded input-capture tests are included in the existing strict source
gates; the CLI installation job retains its original scope.

## Recorded checks

- `gate-report.json`: complete actual combined gate receipt, including 164
  physical source inputs, five current graphs, six historical replacements,
  all 11 original methods, and terminal source/fixture verification.
- `historical-tests.log`: unchanged full original method list and result.
- `independent-review.json`: a separate actual replay, original authorities and
  methods compared with the base Git bytes. Its complete report digest matches
  `independently-reviewed-gate.json`; the root integration replay has its own
  physical inode/time identities in `gate-report.json`.
  Only operator-specific absolute invocation paths are projected for publication;
  the original private receipt hash is included.
- `integration-results.json` and `strict-85.log`: 85 strict tests, zero skips,
  covering the two repairs together with the original trace, default packaging,
  sdist, wheel publication and complete source-fixture controls.

All evidence here is for hosted source gates and input-capture controls. Fresh
native cold replay and the complete original installation workflow are still
required on the resulting published commit.
