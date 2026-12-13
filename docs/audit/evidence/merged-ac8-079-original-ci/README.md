# Original merged ac8 / 079 qualification evidence

This capsule preserves the original Runtime 079 GitHub Actions run 49090454996 (attempt 1), its exact-head and prospective-merge jobs, and read-only source/merge metadata. It is not a new execution and does not qualify 40ae, 119f, 7e, e2, c703 or cfa.

The two complete original decoded job logs are retained without filtering in `runtime079-original-full-ci-logs.zip`. `RUNTIME079_LOG_ARCHIVE.json` records exact member lengths and SHA256 values. The 503,826-byte ZIP has SHA256 `916eb780029e83161391c7ef57adc200efdb9202ef4f6f0267864719b63e9b22`; its two members total 2,614,218 bytes. CRC, exact membership and full decompressed SHA256 values were independently checked after archive creation.

Both original jobs passed all-features (2,746 passed, 46 original skipped) and no-default-features (2,701 passed, 34 original skipped) with one test thread and zero retries. The exact 079, prospective ad068 and actual main 388 trees are all `ec4119c4fe1e2890d67b642d302bcba87c85f170`. The associated Hepta ac8 and actual main 44db trees are all `c13edbbf427c654d3bb57204d96d7ae7f738225a`. `SUMMARY.json` retains all original workflow/job/step states, checkout and command excerpts, source identities, observation times and scope limits.

Archive construction is data preservation only; it did not rerun CI, execute native code, cancel jobs or change runtime configuration. Source merge is distinct from production activation.
