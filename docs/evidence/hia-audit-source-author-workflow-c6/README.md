# C6: preserve the exact declared dependency step in the workflow test

## Observed C5 failure

The clean C5 source was commit `b87fb64a1997fab0926e020b2c122f5ad0aabdfb`, tree `e2661ed52f4dcb5be2e60fc5b66d4de1abab402e`. The original source-author driver used Python 3.12.14, the unmodified original 17 shell bodies plus the one explicitly declared dependency setup, the original 1200-second outer owner budget, and the original native deadlines. This was an isolated execution of the checked-in shell bodies, not a GitHub Actions result.

The direct-edge test gate ran 185 tests in 176.898 seconds and failed exactly one test: `PreparationProductWorkflowTests.test_both_workflows_keep_the_gate_and_always_capture_before_successors`. Its workflow step-name comparison still expected the sequence before the explicitly declared `jsonschema==4.26.0` setup step. The other 184 tests passed. The always-run preparation capture executed and reported `not_started`, with `complete_preparation_snapshot=false`. The native contract producer did not run.

The authoritative owner report is `WORKFLOW_STEP_HOLD`, return code 1, not timed out, 201.31559529993683 seconds, and completed process-group cleanup. The raw stdout, owner report, and step report are preserved unchanged here; this failure has not been relabelled as a pass.

## Minimal source change

Only `tests/test_hia_native_preparation_products.py` changes. Its old complete pin was 22037 bytes / SHA256 `6de8498ace5906abf27fe6d32c6cd79ab08b60a3300f827bb2d39aadae4526a3`; the candidate is 22194 bytes / SHA256 `a19d16314057bf1bbf2082a0cbc6f41bde8bdfec40f27e00222afc2e560a39a1`.

Before comparing names in the normal workflow only, the test uses the existing `history.normal_dependencies_predecessor` relation. That relation requires the complete current workflow pin, removes the unique exact dependency step, requires the complete historical workflow pin, and verifies the forward replay. The cold workflow comparison is unchanged. All subsequent checks continue to read the actual workflow bytes and retain the actual gate ordering, always-run capture, source/base/output bindings, unique capture and full source domain assertions. The workflow itself, the dependency pin, the old fixtures and every execution budget remain unchanged.

A disjoint two-pass search covered all 8983 tracked files in the exact C5 tree (6047 common-extension paths plus 2936 complementary paths). The old complete file SHA has no external fixed reference. The complete scan records all 17 matching source lines and their roles; historical fixtures were not changed.

## Independent targeted observation

A separate clean local C5 clone received only the candidate test-file change. On Python 3.12.16, the affected workflow class and both existing strict dependency positive/negative controls ran successfully: 3 tests, 0.020 seconds, exit code 0, no skips. The outer subprocess observation was 0.1643652810016647 seconds. This checks the source correction; it does not qualify current native products or substitute for the original Python 3.12.14 authoring workflow.

A distinct earlier remote targeted attempt, job `1a24e8a095d-e37d-160a9`, remained `launch_unknown`; its missing job-directory observation is not a confirmed termination. That original identity was not retried under a new key. The local run is an independent observation and does not change that job's status.

The required next production validation is a new clean checkout of the published C6 commit, followed by the complete original source-author workflow under its original limits. Successful source tests alone do not establish a frozen F3 source, a derived D3 distribution, or whole-cold/native-delivery qualification.
