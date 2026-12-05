# Common source integration checkpoint

This is a source preparation checkpoint, not a successful common release.

The exact 18-path source inventory is in `source-manifest.json`. The driver/archive production bytes are the published 7cd202a8 composition, with its separately retained remote evidence at 44060fca. The mutable byte runner is the exact ed2fa6a implementation. The existing loaded-page checker is already present in the source base.

## Actual controls

The first complete 137-control run failed one existing restoration-and-retry case. The added persistent identity check incorrectly treated a same-inode restoration as replacement because ctime changed. The correction retains device/inode across observations, retains the existing full stat stamp across each read, and retains exact bytes/mode checks. The same-byte inode replacement control and the original restoration control both pass.

The second run executed all 159 controls without skips: 109 original complete-caller source controls, 5 new installed-source-history controls, 5 existing installed inventory controls, 18 driver controls, 17 byte ABI controls and 5 existing actual loaded-page controls. Both raw logs are retained, including the failed run. Execution used Python 3.12.16 with the workflow-pinned z3-solver 4.15.4.0, jsonschema 4.26.0 and setuptools 78.1.1; the unchanged source CI selects Python 3.14 and the distribution producer selects Python 3.12.14. A local source-control pass is not either other interpreter's execution result.

## Installation connection under preparation

All 30 original installed-resource methods are AST-identical. The one added installed proof method uses fresh producer and independent consumer processes from one wheel, disables producer emission and child launch in the consumer, and checks the final ELF before loading it. It now invokes the already-present loaded-page checker before and after 64 native boundary calls. A separate fresh consumer privately changes one executable byte while leaving sealed file bytes unchanged, requires actual-memory refusal, restores bytes and RX permissions, rechecks, and only then makes its 64 native calls.

That new complete installed method has not yet been executed on a newly built common wheel at this checkpoint. The actual five loaded-page controls have passed, including private COW refusal, wrong entry, wrong file and unavailable process-memory evidence. Their result is not relabelled as installed-wheel execution.

The complete new installed caller is admitted through an explicit whole-file inverse/forward relation. The old fixed 131-source authorities and the actual current source capture remain unchanged. Six existing record/slot sdist support declarations are restored, and new history/driver controls are present in the development source and sdist inventories. Native authority files are not hand-rewritten.

## Required continuation

Before freezing the normal source-derived release, close the independently discovered native terminal epoch/generation binding gap and include the original native-default-install workflow. Run the complete normal author and independent cold derivation under the original 180-second work plus 3-second cleanup budget, then run native-owner, default distribution, installed proof and actual MCP adoption/rollback/restart against the same F/D/R tuple. The existing development source controls grant none of those qualifications.
