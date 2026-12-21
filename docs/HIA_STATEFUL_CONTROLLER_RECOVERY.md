# Stateful HIA controller source recovery

This change restores the sources for eight stateful controller roles and a separate installer on top of commit `54e998c17c65e4f71e172ccaa7c3c17cc7853278`. It adds 48 source/test files and these two documents; it modifies or deletes no existing source. The original public author and adapter source is pinned to `a0d6c384250da3d19dccc235c46e303cb98a553d`.

## What was reproduced

| Gate | Observed result |
| --- | --- |
| Initial source admission | All 4,200 baseline Git files and all 48 added files checked against their exact bytes and modes |
| Author replay | Nine authors generated 22 HIA outputs; every output is joined by byte count and SHA-256 to its actual native compilation input |
| Fresh component construction | Explicit Python B0 seed, HIA B1/B2 byte fixed point, 24 source images compiled and nine native capsules packed |
| Original component cases | All 58 worker-prepare, receipt and supervisor tests passed in 32.823486 seconds for the complete component gate; zero skips, expected failures or unexpected successes |
| Subsequent original job-entry gate | The unchanged original qualifier passed all 16 positive and 50 refusal cases in 5.431329 seconds on the same freshly built entry binary |

The companion JSON contains the 22 individual author/output/compilation joins, nine capsule hashes, original-source pins, and exact report digests. Full machine receipts are retained separately; this document does not contain private machine paths or deployment state.

## Preserved contracts

The current native adapter binding is reused. The limited compatibility module restores only the missing receipt-document and worker request/hash author dependencies. The five modified author imports retain their original non-import AST; the other six author files and all eight syscall adapter sources retain their original bytes. The current catalog and shared SHA/filter sources remain unchanged.

The component driver uses the original 20 second wall and 10 second CPU call budgets, 3 second cleanup budget, and 1 MiB observer output arena. The B2 limits remain 128 functions, 1,536 blocks, 8,192 instructions, and 256 blocks per function. The largest actual source counts are 111, 1,527, 8,045 and 241 respectively. All nine actual capsules fit the original observer arena. Original larger capsule-language bounds are not used to enlarge that observer.

The Linux run used Python 3.14.10 and normal existing ptrace support. No tracing, refusal case, size boundary, permission check, timeout, or expected test count was disabled. Earlier failures remain separate evidence: the first driver requested an inadmissible observer size; a portable Python lacked a Linux seal constant; and a container run passed 57 of 58 tests but was denied the original ptrace barrier case. The successful run is a new complete gate, not a splice of those attempts.

## Reproduction and remaining work

From this checkout, use a Linux host with the original assembler/linker and test prerequisites:

```sh
python3 -I -B tools/qualify_hia_controller_stateful.py --output /absolute/new-empty-output
```

The 58-case report initially leaves six behavior scopes open: entry, submit, observation, cancel, launch, and installer. The subsequent unchanged entry qualifier closes its own 66-case scope. Submit, observation, cancel, launch and installation still need their complete original behavioral gates and required current inputs.

The nine capsules include eight controller roles plus the installer; they do not constitute the full nineteen-role controller. A separate exact `a2bc` cold-chain attempt hit its original 180 second deadline and remains failed. This source recovery grants no full-cold, G3, complete-controller, ordinary-dispatch, deployment, production, or legacy-removal qualification.
