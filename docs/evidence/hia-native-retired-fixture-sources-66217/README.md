# Complete retired source data for explicitly historical fixtures

This component provides the complete original bytes of the 58 files listed in the unchanged `docs/HIA_CORE_NATIVE_RETIREMENT.json`. It adds one compressed data archive, one pure data reader and three ordinary positive checks. It changes no existing source reader, authority, workflow, retained test, expected count, historical pin or qualification flag.

## Provenance and exact bytes

All 58 original Git blob objects were already present locally. Read-only `cat-file` and `ls-tree` observations used `GIT_NO_LAZY_FETCH=1` and `GIT_TERMINAL_PROMPT=0`; no network fetch was needed. Both commits named in the original retirement document contain all 58 paths with the exact recorded blob identities and mode `100644`:

| Original role | Commit | Tree |
| --- | --- | --- |
| Base | `cc7edff0f9a79455a87b25fd57d2c0da7e65cc88` | `1db55b4097d0d355ec32aa6c39292780bc70b438` |
| Candidate parent | `186975db45e6f5472b5453ff8265b8308591f796` | `05d3e8bb3af0cad207858c2deb8e378df1d1f298` |

The original files total **6,123,032 bytes**. The archive stores every byte, not a source selection or summary. Its 1,807,579-byte canonical JSON envelope contains a gzip/base64 canonical JSON payload. Whole envelope, compressed payload and uncompressed payload hashes are fixed. Each decoded file must independently match its original byte count, SHA-256 and Git blob SHA-1. The exact author script and original local Git inventories are retained here. The script uses only recorded local blobs; it did not execute those source files.

## Physical current data stays separate

`tools/hia_native_retired_fixture_sources.py` returns an explicitly historical mapping of paths to immutable byte buffers. It has no writer, process invocation, native loader or capture replacement callback. Its optional reader observes only its own source, the current authority, retirement document and archive as actual inputs.

The unchanged final authority declares 1878 paths, none of which overlaps the 58 historical paths. The reader checks this complete fixed authority but does not claim that merely reading the authority captures all current source files. No retired source was restored under `examples/`, no current physical capture was rewritten, and no historical qualification was transferred.

A later complete historical fixture may write these buffers inside its separately named directory, with archive provenance distinct from current physical capture. This component does not supply those older bridge/generation fixture owners or select them in a workflow. It does not make a current capture pretend a retired source exists.

## Executed ordinary checks

`python -B -m unittest tests.test_hia_native_retired_fixture_sources -v` passed **3 of 3 tests in 0.391 seconds**, exit 0. It verifies every complete historical file against the retirement document and both recorded commit identities, verifies the archive reader only reads its four actual inputs and leaves current sources untouched, and checks the historical observation does not mutate module globals or grant qualification. Processes and networks are blocked during project import and all checks. This component performs no native loading or execution and runs no original retained control.

Raw stdout (empty), stderr and a source-pinned execution record are retained. This is one complete final-suite run, three distinct tests and three executions. No broad regression or hosted CI run is claimed. The current authority, original retirement document and all files from the four previous components remain unchanged.

## Remaining qualification

The new data archive closes the missing complete-byte dependency for future historical fixture construction. The full old bridge/generation test inventories, original 39- and 29-control obligations, 60 phases and 479890-node bounds still require their complete fixture migrations and normal qualification gates. Actual current source capture, native preparation, cold replay, installation and delivery remain separate; native and cold qualification remains **HOLD**.
