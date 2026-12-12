# HIA native backend and public API: lightweight publication

This directory is the lightweight GitHub publication of the completed native/backend/public API audit. All required summaries, exact source IDs, original unittest logs, original cold outer reports, phase indices, capacity limits and compatibility review are included. No generated executable image or source-tree copy is included.

## Source and measured results

| Role | Commit | Git tree |
| --- | --- | --- |
| Baseline | `421c2ca28c664cedc14fe3b840bedaa29f9d47c8` | `e87aa4d35be4c1f717f0d456f72157618256535d` |
| Existing public Core API patch | `7b6a04be83d244dab9987259cc1d0cf942844175` | `7b32cda2020d4dea554f76d8db4716132259f247` |

| Campaign | Source | Result | Seconds |
| --- | --- | --- | ---: |
| Direct/backend suites | Baseline | 92 tests, no failures/errors/skips | 31.866 |
| Selfhost source/contract/deadline suites | Baseline | 55 tests, no failures/errors/skips | 17.361 |
| Public API/installed wheel/direct-object suites | Candidate | 41 tests, no failures/errors/skips | 5.373 |
| Source-only cold replay | Baseline | 11 outer, 5,049 nested; 38/38 phases | 150.896072693 |
| Matching-source cold replay | Candidate | 11 outer, 5,049 nested; 38/38 phases | 131.735710780 |

Test campaigns overlap; their counts must not be added as unique tests. Both cold runs retained the original 180-second work plus 3-second cleanup limits, confirmed cleanup and produced `B1 = B2 = B3` and `M1 != M2 = M3 != B3`. Their evidence belongs to the exact listed source revisions. Whole-product, formal soundness, deployment and general platform support remain separate.

## Included records

Start with `summary.json`, `source_identity.json`, `scope.json` and `compatibility_review.md`. `test_campaigns.json` contains every finished test ID and log SHA256; `tests/` contains unchanged original logs. Each `cold/<revision>/` directory contains its unchanged `outer.json`, `phase-index.json`, `stdout.log` and a compact summary. The compiler's remaining capacity is recorded in `capacity.json`: 3 functions, 66 blocks and 56 instructions.

## Full nested reports

The two approximately 33.46 MB raw nested qualification reports are preserved, unchanged after lossless decompression, in the full evidence archive `native_backend_evidence_20261210.tar.gz`. That archive is a separate deliverable and is not included in this lightweight publication. Neither nested gzip blob is present here.

`FULL_EVIDENCE_INDEX.json` supplies the archive SHA256 and size, each nested gzip's SHA256 and size, the original uncompressed JSON SHA256 and size, and exact relative tar-member paths. These are archive member identifiers, not download URLs or absolute workspace paths. `raw_report_integrity.json` retains the same original-byte integrity information. `path_map.json` locates included records and identifies records retained only in the full archive.

The original outer reports retain historical absolute paths as provenance. Reading this lightweight directory needs neither those paths nor private credentials. Full nested report inspection requires the separately supplied full archive; this lightweight directory does not claim to contain the complete raw qualification logs.

## Integrity and limitations

`MANIFEST.json` lists SHA256 and byte counts for all included files; `MANIFEST.sha256` names the manifest's own SHA256. The full archive and its original evidence directory remain unchanged. Generated images, source exports, individual output buffers and per-phase raw archives are absent from both evidence publications, although their observed identities remain in the complete nested reports.

Failed-input/refusal controls remain in the original retained records. These five campaigns produced no failing product gate. Historical failures and unfinished work elsewhere are not erased or relabeled by these passes. The original metadata-summary writer's integer-field correction is documented in the full archive and did not alter any raw qualification report. No new product tests were run to prepare this publication.
