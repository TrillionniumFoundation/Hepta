# Release catalog domain controls

The two current-release catalog controls failed on the unchanged Hepta source `b58405d7742b7f132a28ed4a63209724acd85dbc` (tree `dc539c850b1f93a195c61864f49145c72d8df635`). Their fixtures assumed the earlier 26-DAG registration and a 32-stage catalog. The current registration has 28 DAGs, 34 stages, and 147 published products. The malformed-stage fixture also used a smaller header than the real catalog, so parsing failed before it reached the intended unknown-stage check.

This change updates only `tests/test_hia_release_extension_catalog.py`. It retains the frozen 26-DAG domain with 32 stages and 140 publications, adds the explicit current 28-DAG domain, and compares complete bytes in both domains. The 26 base groups must still reproduce the original pinned fixture. Explicit normal-author transitions then account for the current audit modules and HIARAU05 framing, three runtime source-builder roles, and the ordinary proof SHA source name. Every other complete row remains subject to equality. Production tables, DAGs, generators, and runtime policies are unchanged.

The unknown-stage control now derives the next stage number from the actual header while retaining its publication count. It still requires the specific unrecognized-stage refusal. The original historical, extension identity, retired-family, unknown-import, idempotence, publication-closure, and restoration checks remain present.

## Actual validation

The original unfiltered command `/usr/bin/python3 -B -m unittest -v tests.test_hia_release_extension_catalog` executed all 11 test methods in 0.444 seconds and passed. The private checkout was verified against all 8,592 original files, including bytes and modes; only the test file changed. H job `1a23df6fe50-e37d-6a54` ended with exit code 0, complete durable output, and no outer timeout. No native HIA program or model request was executed by this source-control test.

`REPORT.json`, `tests.stderr`, and `catalog-domains.patch` preserve the exact new result. `original-failed-REPORT.json` and `original-failed-tests.stderr` retain both original failures on the unchanged parent. The initially prepared v1 candidate was not executed; its private preparation record remains retained separately. This source-level pass does not qualify an installed release, final loaded machine code, true MCP lifecycle, or cold recovery.

These controls can be integrated into the common release candidate without changing any native output. The exact common package must still pass its own full installed campaign.
