# Desktop matching native cold-chain failure — complete originals

This record is a failed qualification. Evidence custody and independent readback passed; native cold qualification and whole delivery did not pass.

## Exact scope

The product source is e671746ad7b0c8c40532bb2bf43c4d7538532e0f, tree ae46e4e323e50de9c51053e652c0f8223fad7db5. This evidence is a normal child of 3a7aaf4251de1a38bd80447563a401849dab84d7 and changes no product source. Execution used Desktop's dual Xeon E5-2673 v3 host, Python 3.12, an independent complete normal Git repository, and the seven original bootstrap products. No previous B3 was accepted as a cold input.

The first observer stopped after successful preseed and source preparation because its additional closed-list check omitted the retained cold_report_admit alias. Its original failure is preserved. The explicitly bound second observer rechecked all 9,455 physical source files, the full preparation report, all 17 changed derivatives, the seven original roots, and the original controller before executing only the remaining stages. It did not rerun the completed preseed or preparation.

## Actual results

| Stage | Result | Observed time |
| --- | --- | --- |
| Original preseed | PASS, 15 products / 57 native invocations | 23.5799238 s |
| Original source preparation | PASS, 1,488 sources / 60 phases / two exact plan regenerations | 219.2918948 s |
| Seven-stage construction | PASS, 45 tools / 4,572 nodes | 172.312900966 s native owner interval; 0.144931313 s cleanup |
| Complete native source export | PASS, both original modes / 1,488 files / 285,220,791 bytes | 87.5701571 s |
| Original full cold | FAIL, owner status 2 / master status 124 | 180.006298147 s owner interval; 0.167823195 s cleanup |
| Post-cold release, install, installed rebuild | NOT STARTED | — |

The seven-stage outer traced wall time was 254.900928004 seconds; the original script separately verified its native 180-second interval and 3-second cleanup. The full-cold outer call returned 1 after 211.874484058 seconds. The original 180 + 3, child limits, release limit 1,800, and outer observers were unchanged.

All 9,455 tracked source files and modes remained equal to the captured prepared source at the terminal check. Both process identities recorded by the failed owner were absent. No failed product run was replayed on Desktop.

## Complete journal diagnosis

The original 01/02-only Python journal reader rejected the current 03 format. That refusal is retained. The separate data-only decoder uses the actual current physical backreference/cache/FNV semantics and original codec to recover the entire journal before using the original logical record reader.

All 1,946 physical chunks, including 610 backreferences, decoded to 26,825,203 bytes with exact EOF. There are 117 complete logical records: 116 successful records and one failed record. B2 was published; the final operation attempted the independent observed B2-to-B3 compilation. The original global deadline ended that operation, and B3 was not published. This diagnosis does not turn the failed qualification into a pass.

## Verification and restoration

The three parts reconstruct one 98,077,563-byte original archive, SHA256 7944756d814be89540a25e410ba366df009693c6a2d1dc6f68fdfc18b5cca45e. Its 299 members represent 12,898 complete physical files / 3,438,920,221 raw bytes using 298 content-addressed objects and 9,168 exact Git blobs from the pinned product commit. Full file paths, sizes, modes, contents, both observers, source maps, all stage originals, process receipts, traces, resource observations and terminal records remain reconstructible.

The small supplemental archive preserves all local observer preparation, the first author failure, resume preparation, transport/readback records and data-only journal diagnosis. Repeated content refers to the already verified original archive or pinned Git blobs.

From a repository containing the pinned product history, run:

    python3 qualification/ndu-desktop-matching-cold-failure-20261128/verify_complete_failure.py \
      --evidence qualification/ndu-desktop-matching-cold-failure-20261128 \
      --repository . --output /absolute/new/empty-readback-directory

The reader reconstructs the archive, verifies every member and every referenced Git blob using SHA256 and native Git blob SHA1, checks all 9,455 source records and modes, verifies the supplemental originals, and writes the terminal receipt plus selected complete recovered records. It runs no product, modifies no source, and never reports matching cold or whole delivery as qualified.

The original index's mac_readback_pending field is preserved as originally emitted. The separate original-mac-independent-readback.json records the later successful independent Mac readback; it does not modify the original index.
