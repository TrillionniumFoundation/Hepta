# Driver and archive source composition evidence

Source under test: `7cd202a8ded6c4d90b80191186653f86d33d92f6`, tree `249f309e53b286e7275ffe07cb6a273e68958bf2`, with sole parent `6070e806563def5b4ea6aca590a2fbd48e316f2b`.

## Fresh remote execution

On host `ai395` (x86_64, 32 visible CPUs, Python 3.14.4), the six driver source-control modules ran 59 tests successfully in 29.926451874 seconds of subprocess wall time. The three archive source-control modules ran 48 tests successfully in 3.341825854 seconds. Both commands returned zero; stdout was empty and the complete verbose unittest stderr is retained. The report includes exact argv, source Git blob and SHA256 pins, load averages, child user/system CPU, cumulative maximum child RSS, and source-cleanliness checks. These are development source controls. The CI derivation workflow separately specifies Python 3.12.14; this record does not claim that interpreter was used here.

The normal driver generator produced the complete 375043-byte driver with SHA256 `d15aa49f56370ca3504f09ee880807856564853f193cb5a87d1d557a90df42fe`. The complete original 6070 driver policy was recovered by the tested inverse. Archive emission stayed at 218095 bytes, SHA256 `1f19a143d9df440e63ec56b28d7db7f5866aa6708538b53ce9a3ef5057189207`.

The normal current source-phase author ran with `--check` and returned zero with `changed: []`. The 60-phase catalog keeps current base=3398, reference-names=8224 and reference-core=504. Current source therefore retains all 479890 nodes and the 180-second work plus 3-second cleanup limits. The old D catalog had 479882 nodes; no nodes were removed to force equality with that historical count.

## Exact source recovery

The six driver paths use the exact Git objects already present in D `f021ba67f1bda1c433359304ae729b5e24da8fad`. Two archive readback authors and the original codec fixture preserve the 6070 archive composition with the current driver codec. All nine resulting file pins are recorded in `source-reconstruction.json` and `remote-source-controls.json`.

The reconstructed patches match the previously observed complete patch byte counts and SHA256 values: 355352 bytes / `faf5a97087c2dcfa5ff33524a48dfe5a5d6e14c65eeb0dce034d82c00ce81e89`, and 14370 bytes / `3d6524501aacea7969320bd8bf58ebaf96c343f72b057363a4fd5b31c50b82bf`. Native source authority remains 1910 paths. The parent integration separately updates the development source inventories.

## Earlier native observations and their evidence limit

`observed-before-executor-reset.json` is explicitly a reconstructed summary of results already observed in the conversation. It reports the original 120 native ABBA calls on 30 sealed journals, 26 corruption-refusal calls, and the failed complete cold run. The original local executor became unavailable; after reinitialization its original tmpfs evidence directory was absent. Original per-call logs were not restored or recreated. This evidence commit preserves the distinction between that earlier observed summary and the new complete remote source-control logs. It does not repeat the 120 calls.

The original GitHub artifact remains identified by artifact 15937385451, 362570859 bytes, SHA256 `c0a2ad9f1894c53573fa89dad386bfe475d7d2ad7f087e00a73bf227fb35f3b9`. Its original full ZIP bytes were checked before the executor outage. This directory does not claim a fresh artifact download.

## Qualification boundary

This commit records source preparation and development controls. It does not freeze the new common F, derive new D, qualify all 60 cold phases, or prove installation. Those require the unchanged normal producer, new source identity, fresh full native execution and installation evidence on the common candidate.
