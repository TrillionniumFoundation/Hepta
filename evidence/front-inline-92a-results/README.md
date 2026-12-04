# Original 92a cold failure: complete read-only readback

This evidence-only tree is a child of the seven-file inspector commit `8f599b140a47bad074ac65a0ca84543fab4df2f0`. It is not a product source tree or a qualified delivery candidate. The product branch and its workflows are unchanged.

## Original execution

Source `92a062a2fa0f9bc2c4c47e54adb9234db17a1a78`, tree `33870cfe4dd96fcde5513efc2199e46e5376ea6d`, ran in [47314887476 / 144979279300](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47314887476/job/144979279300). All 54 source controls, original native preseed, zero-change preparation, seven-stage construction, complete old/new image checks and 1907-source export passed. The original complete cold gate failed.

The original cold owner records 180000349208 ns of work, 17808955 ns of cleanup, return 124, timed_out=true, ECHILD=true and remaining=0. The 180-second work and 3-second cleanup limits are unchanged. Its complete raw receipt is preserved as hex and independently decoded in the reports.

## Complete artifact reading and retained failure

Original artifact 15831755381 is 552971739 bytes, SHA256 `9cb910122a13394c23cb04a87390b453558f8bd4ba52ff4c07ab549bc41cb7bc`. The connector's 536870912-byte download limit refused this item. An explicitly authorized ordinary read-only CI downloaded the same item and verified the full outer size and hash before reading any member. No retained executable was run and no original native job was replayed.

[Read-only run 47318039485 / job 144990027865](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47318039485/job/144990027865) read all 4354 unique members, 2054861887 uncompressed bytes, including complete CRC, SHA256 and Git-blob calculations. Every one of the 1907 exported native source files, 345862508 bytes, matched the frozen original source pins.

All 66 journals were decoded without a journal error: seven construction and 59 cold journals. There are 57 complete expected cold-phase journals, two incomplete clean prefixes (modified-keyword 1328/2338 and modified-resource 866/1172), and one absent phase (original-resource).

The strict archive reader rejected the original `original-keyword.hiaqar`, which is physically zero bytes. Therefore the read-only CI itself ended FAILURE. There are 56 complete archive inventories; the complete original-keyword journal plus its empty archive does not qualify that phase as sealed. The reports preserve that refusal and the original timeout.

## Independent text cross-read

The retained text artifact is 15830484739, 4775341 bytes, SHA256 `76bf02bd03856fdb9bf8ffe262efc2cf6e0f8c02cc9b61bf4151501d012eaed1`. All 75 text members, 31175670 bytes, were fully read and verified locally. `TEXT-ARTIFACT-INVENTORY.json` identifies every member, including the 66 per-journal RUN arrays.

The exact executed `cross_readback.original.py` then reread those arrays, reconstructed every grouped count and elapsed sum, independently decoded the complete owner hex using the preserved original owner-reader functions, and joined native image/source identities against the complete outer member inventory. It exited 0 in 0.4201602 seconds; `CROSS-BINDING.json` is its original output. Its success is consistency of evidence, not cold qualification.

The cold journals contain 24975 complete RUN records and 187.108404664 seconds of summed child elapsed time. The new assembly and projector roots are actually present in those calls. The old VM roles remain selected and account for 20.373516899 seconds and 9.581416694 seconds in their respective direct child records. These are nested child observations, not the wall-clock critical path, not an additive time saving, and not a same-machine A/B comparison.

## Published and retained bytes

This tree retains the complete original inspector report, complete outer artifact inventory, raw owner report, original readback log, exact cross-reader source, original cross-reader output and the full 75-member text-artifact inventory. The 66 full RUN arrays and other text members remain in the pinned text artifact; this commit does not falsely claim those 31 MB of raw arrays are also copied into Git.

To reproduce the exact original cross-reader layout, extract the pinned text artifact under `artifact-readback-result-v1/text`, place this exact cross-reader there as `cross_readback.py`, and place the seven original inspector source files under the sibling `artifact-reader-v1/source` tree. The script creates a new `CROSS-BINDING.json` without replacement. The original inspector can separately reread the pinned large ZIP using the documented source pins. Both readers are pure file observers.

There is no new native execution, no new compiler result, no budget increase, no omitted phase and no installation or MCP qualification in this evidence commit.

