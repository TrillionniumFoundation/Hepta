# Exact-source native MCP custody component evidence

Source: `d10c0bf86a84590871a2382ba9a2068aa6078030`.
Tree: `d278dd29a5484df4d04b6b000aa083b3e58a6f01`.
This evidence-only child does not advance the source branch or qualify a common release.

## Actual executions

| Gate | Result | Original work / cleanup budget | Durable job |
| --- | --- | --- | --- |
| New custody controls | 12/12, 0.815108100 s | 120 / 3 s | 1a23bcdd224-e37d-4afa |
| Existing cold readers | 8/8, 2.417611086 s | 120 / 3 s | same job |
| Existing native source binding | 5/5, 3.820010909 s | 120 / 3 s | same job |
| Fresh native cold replay | 60 phases, 94.165799594 s native work, 0.023249896 s native cleanup | 180 / 3 s native; original public observer bound 756 s | 1a23bd07b0f-e37d-4b3c |
| Eleven freshly compiled MCP/page/schema helpers | all built, 28.957078432 s | 180 / 3 s | 1a23bd70988-e37d-4bd4 |
| Current-helper protocol execution | 31 methods, no skips/errors/failures; 653 cases each compared through mapped native code and a sealed stdio ELF; owner 30.058825266 s | 180 / 3 s | 1a23bdb238b-e37d-4c3b |
| Independent owner/archive readback | actual raw owner state, limits and ECHILD; all 60 archives and 135 payload members; six malformed archive controls refused | readback only | 1a23be3bdca-e37d-4d02 |

All 8,594 tracked source files, Git blobs, physical modes, source head and tree were verified in the isolated checkout. The execution observer additionally reread all 44 helper product files and the actual cold inputs at completion. The actual native cold compiler is the physical B3, 641,344 bytes, SHA256 `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`; B1 and B2 contain the same bytes. The original cold report is 261,557 bytes, SHA256 `e209ec746f5abb30df5541f43f6f7054d5399e1a9e4f3de547df95fd9bc73897`.

The two included execution scripts are the exact scripts used by the recorded owners. The protocol adapter selects these fresh helpers while preserving the selected original mixin method bodies. It does not replay the original mixin's separate historical B1 construction fixture. The native connection and page methods retain their original real-process behavior. Full input, mapped output and sealed process output bytes for the 653 comparisons remain in the durable job task directory; these are component observations.

## Independent source derivation

[Normal seven-stage derivation job](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47099510913/job/144229246568) passed on the same source. A separate stdlib binary reader verified every byte of both downloaded ZIPs, all 1,015 evidence members (221,357,007 decoded bytes), seven native stage receipts/journals, 4,750 nodes, 47 product hashes, the original 180 / 3 s owner limits and the trace's one execve plus 875 AT_EMPTY_PATH execveat calls. Actual native work was 50.418845334 s and cleanup 0.004813557 s. This is source derivation, with its scope flag retained.

## Explicit remaining boundaries

- Eleven constructed helpers are not the eleven business tool calls required for common MCP release qualification.
- This run did not qualify a clean installed Store or the combined Hepta/runtime installation, adoption, rollback or cold recovery.
- The independent archive reader verified complete container and member bytes, physical journal equality, raw owner state and plan/catalog bindings. It does not claim to decode every logical journal record. The actual native cold gate supplies the cold pass.
- The successful Ryzen AI MAX+ 395 execution does not replace the failing original 180 s CI cold runs on slower CPUs.
- The first aggregate fixture error/timeout and the later unresolved old transport launch remain separate, unaltered observations. There was no unknown-job replay.
- Host authoring and whole native delivery remain unqualified by these component observations.

The full cold report, archives, raw call bytes and source capture are preserved in the original task directory. This child publishes focused text observations, not a host archive.
