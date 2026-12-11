# Current Agent schema source synchronization

Date: 2026-12-10 (America/New_York). This source-only change extends the native
source repair candidate `5c9fe50935c13108d7bde78a8bc9e3408f3b8600`, whose tree is
`20fb46694b5073d94d7e8912e0b28b7fbd8d6ce2`.

## Problem and change

The original `804a7b3e` Core-only source job reported five generated Agent schema
HIA files that did not reproduce the checked-in catalog. Its original failure
is retained in [the source-repair evidence](../hia-native-source-repairs-20261210/README.md).
The catalog already declares `typed-workspace-json.v3` and
`typed-workspace-json.v6` candidate import formats. The old generated input
schema does not include these two enum members.

The unchanged `tools/generate_hia_agent_schema.py` entrypoint regenerated all
five schema modules from the complete current catalog and schema constants.
This updates the pinned catalog digest and the input schema's enum logic and
symbol numbering together. No digest-only patch, shortened schema, missing-file
filter, or compatibility fallback was introduced.

The catalog SHA-256 remains:

```text
b15a2a2a6019c1efc0acf631e73f35d07414237d20d1d75422eeca9c87903846
```

## Verification

The existing three `AgentSchemaSourceTests` passed after generation. A further
ordinary functional test checks all four admitted candidate import formats:
`core-json`, `hia-asm.v1`, `typed-workspace-json.v3`, and
`typed-workspace-json.v6`. Each ordinary input is accepted by the current JSON
schema, then by the checked generated HIA executed in the existing Core
reference interpreter. The source input buffer remains unchanged.

The complete class then passed **4 tests, 0 failures, 0 errors, 0 skipped** in
12.483 seconds of unittest execution. This four-test run includes the original
three tests; the two runs must not be added as seven different tests. The
generation path also checks Core admission and exact assembly round trips.
An audit hook prohibited process creation throughout generation and these
source tests. No native diagnostic, child process, release construction,
installed operation, or existing unknown request was run.

`source-boundary.json` records all six changed source/test files and seven
unchanged selected catalog/authority/contract/profile files. Before this
evidence directory was added, `git diff --quiet HEAD -- docs hepta tools`
confirmed that all tracked files in those three trees remained unchanged.
The original six-file pre-generation protected selection is preserved in
`before.json`; the later boundary check adds the correctly named complete
native source authority explicitly.

## Remaining gate

Status is **HOLD_SOURCE_SYNCED_NATIVE_QUALIFICATION_PENDING**. This establishes
source generation and ordinary schema behavior. It is not a native-machine
qualification, installed service claim, or a replacement for the retained
release contract. The five changed HIA files and the changed source test must
enter the complete current-consumer/source successor, followed by a fresh
contract from the admitted native producer and the original whole-product
qualification gates. Historical receipts, profiles, and source authority
bytes were not rewritten to mark this change accepted.

Raw source tests, before/after hashes, and boundary checks are retained beside
this file. `SHA256SUMS` binds every evidence file except itself.
