# Punctuation scanner component: complete negative result

The frozen candidate is `79d6eb2557e90245c0f69c2cef9309eaddba5567`, tree `a4e8f79b951df19a56afb42c156241de89836d05`, with sole parent D6 `c981ee2e9a51406803735c230177321c5cdf59b4`. Only the generator, generated compiler, and new explicit scanner controls change product/test behavior. The benchmark driver and plan were published and read back before measurement.

**Decision: do not adopt this candidate as a performance improvement.** All 64 frozen calls returned the correct complete image; both input strata regressed.

| Complete source input | Baseline mean | Candidate mean | Ratio | Samples per arm |
| --- | ---: | ---: | ---: | ---: |
| Original D6 compiler | 316.715794 ms | 329.642097 ms | 1.040813571 | 16 |
| Candidate compiler | 313.251703 ms | 325.341007 ms | 1.038592937 | 16 |

The eight ABBA blocks and two complete inputs produced 64 observations. No observation was removed or retried. Timing was measured by the unchanged native child around the actual ABI entry, with child wall, full call wall, preparation, and total wall recorded separately. This is a compiler component experiment; it does not close the hosted 180 + 3 second cold gate or grant a release qualification.

## Actual correctness and ownership

The existing eight keyword methods passed without changing their source. The two new scanner methods cover 809 cases: every byte 0..255 in three contexts plus 41 lexical boundaries, including non-ASCII, punctuation, quoting, whitespace, EOF and failure state. They performed 1,618 actual native and 1,618 independent Core VM calls, comparing the complete 512-byte state, and reached the fresh B0 → B1 = B2 fixed point. The candidate fixed point is 641,396 bytes, SHA-256 `2788fe6195d2e7f3864b14d4e251ab47929f7b60dc8dfeaa6c7c93a9de0c67df`.

The original aggregate test owner remains **failed/HOLD** because its empty-stderr rule rejected normal unittest progress, despite the test child exiting 0. A separate read-only verifier admitted the complete original test IDs, all native receipts and bytes, and cleanup. Initial syntax/oracle-fixture failures and the first readback formatting failure are retained; none is rewritten as a successful original run.

The benchmark itself completed under its frozen 240 second owner and 3 second cleanup: work 28.237816 seconds, cleanup 0.025132 seconds, exit 0, reaped, ECHILD, and complete streams. Every native child kept 10 CPU seconds, 20 wall seconds, 256 MiB address space, 8 MiB stack, 1 MiB output/workspace and disabled core dumps. Original source HEAD/tree/clean and all bound source bytes were checked before and after. Official CPython 3.12.14 and actual host/CPU/affinity/cgroup details are in REPORT.json. Model invocation and deployment were not executed; unrecorded authoring cost is unknown, never zero.

## Prior hotspot diagnostic

Six separate SIGPROF/ITIMER_PROF calls collected 1,444 in-image RIP samples at intervals 1000, 1300, 1700, 1700, 1300 and 1000 microseconds. The original mapped compiler bytes and actual r-xs permissions were verified before and after. The sampler records RIP/RSP/RBP without rewriting registers or dereferencing sampled pointers. It uses the original process stack, not an alternate stack. Its signal handling and trace entry/exit add overhead; these calls provide location evidence, not speed measurements.

The first mapping observer wrongly required r-xp for an existing shared mapping and refused before sampling. The original local ptrace attempt produced exit 125 and no samples; its cause remains unknown because its stderr became unavailable after executor interruption. Both limitations are preserved.

## Complete original bytes

`originals.tar.zst` is 2,090,333 bytes, SHA-256 `c46b8d5afe0cc95d6c8f951e6e321a71084de8ba4ffe7edbeddf5aa0e43b2e28`, Git blob `8a404dc25bd350c2571a126565023e68dbc2f8ba`.

Decoding with `zstd -dc originals.tar.zst` yields exactly 192,552,960 tar bytes, SHA-256 `ca5a8a5d4c254eae6fecdea1b2925c5924b67e617305998159729da9d3234e8b`. The archive holds INVENTORY.json and 10,366 regular original/closure/source files totaling 180,986,170 file-content bytes. INVENTORY.json names every file, byte count, mode and SHA-256. The reader verified every complete member, exact decompressed EOF and tar hash, and rechecked every original file afterward. Compression was lossless `zstd -10 -T2 --long=27 --stdout`.

The archive contains all 64 requests, inputs, outputs, emitted images, receipts and streams; both fresh compiler preparations; all scanner originals and prior failed attempts; six raw sampling records and observers; frozen plans and source snapshots; independent readers; and authoritative H terminal records. The public blob transfer had a separate 60 second gh HTTP timeout; its original failure and successful connector continuation are recorded in PUBLICATION-ATTEMPTS.json. No product or benchmark was rerun for publication.
