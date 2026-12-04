# Original c2 formal cold timeout

This is a read-only forensic checkpoint for the original [formal run 47299971875](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47299971875), [job 144928775803](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47299971875/job/144928775803), at Hepta `c2af0a759bb90d8158cb8516b4cdb2cc0a0a0d65`. It does not change that failed result and is not a source or installation qualification.

## Complete original input

Artifact 15824284782 was downloaded as the original ZIP: 326,282,150 bytes, SHA-256 `7611d01347e13a7b44d497f0e309fe3dea0ff39a45ea76e96093aa1cb787ddeb`. Every one of its 2,164 members was streamed to EOF, with ZIP CRC and SHA-256 readback, covering 1,370,971,543 uncompressed bytes. The complete inventory is retained in this directory. The large ZIP remains the original Actions artifact and is not claimed to be embedded in this commit.

The complete original job log is retained: 37,418 UTF-8 bytes, SHA-256 `ca708c1f6b794a14453a12627a4a8f31175177929c8f50153a426eed41ec63c5`. The inspector and its source pins, complete report, inventory and actual observer development failure are also retained.

## Observed first cause

All seven s0–s6 construction receipts and their journals match their complete retained bytes. The HIATBOK1 construction header has version 1, seven stages and 1,898 source files. All 1,897 frozen source hashes match; the actual 371,573-byte source contract has SHA-256 `e689bb771b065bae1fe5c1eeeb402b0f515bb2dc1bd3cd73523c485bf523ae9e`. The earlier frozen Worker-source mismatch is not reproduced in this c2 artifact.

The original cold process owner then reached its real 180-second work deadline. Its HIACOR01 receipt retains status 2, return code 124, timed_out=1, the unchanged 3-second cleanup allowance, the actual sampled origin/deadline/cleanup endpoints, and all ten events for four tracked children. Cleanup finished with zero direct children, ECHILD, leader reaped and cleanup complete. The outer observer's 756-second allowance was not the timed-out budget.

At termination, 37 phase journals existed. Thirty-three complete phase archive byte inventories matched their original plan SHA, node counts and every recorded member; those archives account for 367,652 declared nodes. One other archive was empty, three journals had no archive, and 23 planned phases had no journal. The original acceptance plan still requires all 60 phases, 479,882 nodes and 14 checks. The actual B1/B2/B3 files are each 641,344 bytes with equal full hashes.

These partial outputs do not satisfy the original cold gate. This inspector checks complete bytes and binary structures; it does not requalify the full journal semantics or native archive custody. It establishes the timeout as the immediate cause, not its performance bottleneck or a proposed optimization's benefit.

## Inspector development history

The first inspector read the HIATBOK1 version field as if it were the stage count and failed its assertion after finishing the complete ZIP inventory. Its exact 15,891-byte source and failure metadata are preserved separately. The correction reads version, stage count and source count at their actual offsets. The corrected 15,894-byte inspector completed the full read again; both complete inventories are byte-identical. The final report records 6,826,662,751 ns of observer work.

No original job was replayed, no native image was executed, no acceptance budget was extended, and no original result was overwritten by this readback. Whole ELF/ABI/loaded-byte verification, installed MCP, adoption, rollback and cold recovery remain obligations of their own exact source and installation candidate.

## Retained files

- `FIRST-CAUSE.json`: complete report, original receipts in lossless hex, source identities and scope flags.
- `COMPLETE-INVENTORY.json`: all 2,164 member sizes, CRCs and full SHA-256 values.
- `inspect_c2_formal_first_cause.py`: corrected read-only inspector.
- `job-144928775803.log`: complete original job log.
- `OBSERVER-DEVELOPMENT-FAILURE.json`: original observer assertion failure and narrow correction.
- `inspect_c2_formal_first_cause-v1.py.txt`: complete first inspector source, retained as data.
