# Package comparison source repair — current observations

This evidence records a source-only package comparison repair over integration
base `19332a96f5c94886d57d970deb4aa20e36d5fdb9`. It grants no native, cold,
installed or whole-delivery qualification.

The actual custody producer already classified 28 development sources. The
six later declarations are retained package-only data. The original optional
comparison instead pinned the earlier 22-source classifier and 1912/1911
catalogs. This repair composes those complete historical byte relations while
keeping actual current captures and current admission separate.

## Final ordinary checks

| Recorded run | Result | Scope |
| --- | --- | --- |
| `development-final` | 19 passed, zero skips | Ten new current/comparison controls and all nine original optional-target controls |
| `suffix-v1` | 7 passed, zero skips | Complete original authoring-suffix module |
| `original-package-v1` | 76 passed, 1 failed, zero errors/skips | All 77 original package/import/history/development/CLI controls |
| `author-check-v1` | Exit 0 | Complete committed-source author check |
| `ci-source-gate` | 19 passed, zero skips | Exact new CI command through the existing complete-test supervisor |

Every run preserves its command, return code, stdout, stderr, duration, Git
HEAD and source digests before and after. The runs use the explicit Python
3.13 environment retained by the integration work; these are development
observations, not installed-product evidence.

The remaining original failure is
`DevelopmentPackageCustodyTests.test_current_complete_manifest_is_classified_without_expanding_native_authority`.
Its unchanged first assertion still compares the actual 28-source classifier
against its original `EXPECTED` of 22. The method also retains the original
1912/1911 source counts and its real `current_sources()` admission call. This
repair does not replace that assertion, skip the method or report the complete
package gate as passing. A fresh contract alone would not resolve that old
test's fixed source-domain assumptions.

The separate real current-domain observation records 28 classified package
sources and the 1878/1877 catalogs. Its actual `current_sources()` call refuses
the retained 1933-entry contract with
`release source contract differs from the current source closure`. See
`current-domain-observation.json`. This is a real HOLD, not a substituted
success map. A further explicit historical/current test-domain separation and
an actual matching-source native contract/cold run remain required.

## Source preservation and authoring

`preserved-source-identities.json` checks that all five complete original test
classes retain their exact bytes. The original custody producer, optional
reader, public preflight, three authority/contract catalogs and three original
fixtures are unchanged against the integration base. Only test helper imports
and the optional module's explicit suite assembly were added around the
retained methods. Original IDs and method counts remain visible to unittest.

The source-only observer has independent current 28-source controls. These
exercise actual Git-backed custody receipts, exact manifest/package membership
and refusal to admit each new development source to native builders. The
original optional methods use a clearly named physical historical data fixture;
actual current captures are separately preserved and reread at completion.
The CI workflow adds their source-only gate and keeps the original complete
77-control gate unchanged as a separate mandatory step.

All new source was first committed at `4e5606163`. Subsequent bounded source
corrections were committed before their explicit pending re-freezes. The final
profile records source base
`60882072d31ec8873889e12a7dc659b3ecb1d168`, tree
`37fc50ee5ef0f79ee038d9f7722f892bef03e705`, and profile SHA256
`3a99dc0c1e1860b8ce7b18ceea8ce2a46a323a5eb13ef66c347b24d63873cc79`.
The default author check uses that recorded source base, so committing the
result does not select an unrelated new source identity.

`independent-review.json` records a separate read-only review. It confirms the
exact preservation of all five original classes and 28 methods, the unchanged
`EXPECTED` declaration, explicit fixture scope and all-false qualification.
The reviewer did not execute tests or modify the shared source tree; the run
results above are recorded independently.

## Earlier development observations retained

`development-v1` and `optional-v1` preserve the initial exact-replay failure:
the new comparison composer initially listed the same six known declarations
in a different order. The complete byte comparison correctly refused it. The
actual producer and all historical relations were untouched.

After correcting the order, `optional-v2` passed all nine original optional
controls. `development-v2` passed nine of ten controls; the new observer had
incorrectly treated the manifest's existing blank lines as non-explicit
entries. The observer was corrected to use the actual producer's manifest
grammar and canonical-name validation. The final 19-control run passed.
Both earlier pending profiles are retained in `author-write-v1` and
`author-write-v2`; neither is presented as a passing or qualified result.

`source.patch` contains only the actual source, documentation, new fixture,
test wiring and CI changes against the integration base. Historical pin values,
budgets and native qualification records were not changed.
