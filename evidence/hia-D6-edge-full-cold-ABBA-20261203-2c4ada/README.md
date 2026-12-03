# Four fresh full cold runs: D6 versus cached-edge candidate

This evidence keeps the full original A/B/B/A campaign. **The candidate is not selected as a performance improvement.** All four native cold runs passed their original gates on this one physical AI395 host, but the candidate mean cold work wall time was 1.191% higher. These results do not close the separately preserved hosted 180 second failures and do not imply statistical significance.

## Frozen identities and actual executions

Baseline: D6 `c981ee2e9a51406803735c230177321c5cdf59b4`, tree `77e7e208f67ed5cfd6369548164e316feaf8cc17`.

Candidate: delivery `dbe838c52d3c39af878410637b4843a361b83b62`, tree `980cc45441bffab17793960b68814a24789ff3bf`, sole source parent `f755a62e9827ec5cbb2a4c62ea6fece7b0e236e0`.

Each run used its complete frozen source, its own fresh cold, the original 180 second work plus 3 second cleanup budget and 756 second outer CLI observation. All 60 phases, 479,882 plan nodes, 1,882 native source paths, 14 checks and complete archive/journal custody were retained. The official CPython 3.12.14 PGO environment and task-only headless DBUS removal were identical. Registration and complete before/after source inventories are in the original archive. CPU exclusivity is not claimed.

| Slot | Arm | Original durable job | Cold work seconds | Cleanup seconds | Toolchain work seconds | Outer CLI wall seconds |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 1 | D6 | 1a23b152c90-e37d-3787 | 100.861599658 | 0.019849500 | 32.489395620 | 179.305575132 |
| 2 | cached-edge | 1a23b1a0fbc-e37d-3818 | 108.086808321 | 0.021760412 | 31.594401501 | 180.769409062 |
| 3 | cached-edge | 1a23b1e7b83-e37d-38ab | 100.078484793 | 0.021509052 | 37.063100598 | 195.090041659 |
| 4 | D6 | 1a23b22020b-e37d-3911 | 104.853586929 | 0.019851739 | 32.729082797 | 186.556355606 |

Baseline mean cold work: 102.8575932935 seconds. Candidate mean: 104.082646557 seconds. The full distributions, not only these means, are retained. Native child work/cleanup, outer wall time and OS resource observations are distinct fields; wall differences are not treated as CPU time. No provider or deployment was run for this comparison. Root model/author costs are unknown and are not recorded as zero.

## Complete original evidence and lossless transport

`ARCHIVE-PARTS.json` gives the ordered 31 Git blobs and each part's byte count and SHA256. Concatenate `parts/cold-originals.tar.zst.part-*` in filename order. The resulting 251,990,432-byte Zstd stream must have SHA256 `d088b6ca4f0ab1f0bfcef6e2ad4497f7669733c853638b648102507235f0ae51`.

Decode with `zstd -d --long=27`. The exact original tar stream is 5,426,974,720 bytes with SHA256 `b0d6d389979296fda2ad84b2b281f910376e88a1763d2dedffd16865b0d9bb7f`. This is a lossless recompression of the original gzip stream, with no re-tarring or path rewriting. The original gzip is also retained on AI395. `LOSSLESS-ZSTD-REPORT.json` records the actual compression command, independent decode, and costs.

The tar contains 2,533 unique `objects/<sha256>` objects and 41 metadata files. `metadata/ALL-ORIGINAL-FILES.json` preserves the complete mapping for all 8,620 logical original files, including their original relative names, byte counts, modes and hashes. It represents 6,612,959,684 original logical bytes. Duplicate file bodies are stored once; original absolute paths inside reports are not rewritten. All source inventories, raw owner receipts, original report/index/CLI stdout/stderr and the preparation failure are retained. The first independent reader opened every original file and every archive member through exact EOF. A second host then re-read all transferred archive bytes.

The first Git publisher timed out at its own 600 second transport bound after 30 immutable POSTs succeeded; full GET requests failed with HTTP stream CANCEL or connection timeouts. Its failure is not changed into PASS and did not execute any native product. A separate successor posted only the previously unposted final 332,192-byte part. Independent Git content readback is recorded separately after this initial publication.

The source registration still says registered/not executed because its frozen bytes are preserved. Actual execution and closure are reported by `READBACK.json` and `ARCHIVE-CLOSURE.json`; no frozen registration or earlier failure was edited.
