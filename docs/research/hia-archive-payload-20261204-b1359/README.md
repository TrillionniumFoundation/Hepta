# Archive-only validation of opaque journal payload chunks

This candidate removes unused decoded-buffer writes from the stopped-phase
archive. It does not replace the general decoder or the driver. The original
F candidate `a2801356f4bf1c05caeee0ef88179992b725cd8f` still failed its actual
180-second cold gate. This source candidate has not executed that native gate.

## Exact scope

The original `journal_bytes` parser has a remaining-payload counter at workspace
offset 2056. While that counter covers a whole decoded chunk, the parser only
decrements the counter; it does not read that chunk's decoded output. After the
original compressed-header checks validate the declared size and physical
extent, the new archive decoder uses that existing condition to select a
validator that preserves every original token and extent rejection. It skips
only output materialization. If any part of the chunk can contain a record
header, the unchanged original decoder runs.

Both p503 and p507 still call the complete original `journal_bytes`. The two
back-reference direct reads, fresh fingerprint and cache-table checks, complete
file hashes, sealed copy, physical read window, per-chunk deadlines, directory
inventory, archive writing and sealing all remain unchanged. The general
`unpack_chunk`, `unpack_chunk_rle` and `copy_forward` functions remain intact.
Forty-two original function ASTs are unchanged; restoring the two decoder call
names restores the entire original `journal_scan` AST.

The projection is guarded by full original function shapes and the original
4 MiB entry guard. Encoded bytes occupy 800000..865536 and decoded bytes occupy
940000..1005504. Original bounds place all eliminated writes within the latter
view; no new descriptor or workspace is needed. Every LZ chunk has its own
dictionary, so a following chunk does not depend on the previous output.

Decoded-buffer contents intentionally differ on an opaque chunk. They can
also differ after an invalid opaque chunk, where both scanners immediately
request exit 74 before calling the journal parser or advancing the offset.
This is not a claim that complete workspaces are identical, nor a proof of CPU
correctness or a whole-program qualification.

## Actual finite controls

The original source first failed the same output-write control: it wrote
65,504 bytes for an entirely opaque chunk. That original one-test failure and
its full stdout, stderr, request, owner receipt and source pins are retained.

The candidate then passed all 17 declared controls in 1.393 seconds; the outer
owner interval was 1.519114265 seconds under the unchanged 60+3 control bound.
There were zero skips. The original supervisor observed the leader reaped,
final ECHILD, an empty child set and no cleanup errors. Source bytes were stable
before and after the episode.

Controls cover raw AZ01/AZ02, RLE single-byte and nonuniform-word repeats, LZ
overlap distances, maximum decoded extent, skip equal to size and size ± 1,
payload spanning chunks, record headers split across chunks, and the first
header after an exact payload boundary. They retain rejection for bad magic,
mode, zero amounts, truncated tokens, incorrect physical/decoded extents and
bad distances. Both scanner paths are checked for immediate rejection before
using a stale decoded buffer. Back-reference fingerprint, offset, extent and
promised-size failures remain failures. These are source/data controls; they
do not launch an ELF, model, hidden task or cold qualification.

## Normal developer author

The first isolated normal-author episode failed before entering the author
because its recovered environment lacked an original import. That failure is
retained. The corrected environment recursively bound 65 immediate import
modules to complete original F Git blobs, with only the two declared candidate
source changes. No installed native bundle or operator selector was supplied;
the original portable source pin remains `None`.

The normal command `python3 -B -m tools.generate_hia_cold_master_archive` then
completed under the original 120+3 author bound. Its outer observed interval
was 1.423342114 seconds. All source pins stayed stable, and the original owner
confirmed ECHILD, leader reaping and empty cleanup with no errors. Normal host
authoring and assembler tools produced these files; no generated ELF or cold
program was executed:

| Product | Bytes | SHA-256 | Git blob |
|---|---:|---|---|
| `cold_master_archive.hepta` | 217399 | `34c643e5c0ffedaef1a4fbddb471d8297162de8f8cb232f8f901457dd72cf8c9` | `d79788c68c73dafba46a13b0136a4a47c82daa6a` |
| `cold_master_archive_packer.hepta` | 21669 | `6f231855789a1a7eb9f4c72f975a0083c1bbb67aaa32d45dbf05b015434041e1` | `fccd763a77087d5d0af587774e15a935ec834582` |

The packer equals the original F file in complete bytes. The new archive has
45 functions, 846 blocks and 3489 operations. The normal author still verifies
and round-trips the generated Core. These facts do not substitute for normal
native-contract authoring, native compilation or the actual original cold
qualification.

`ORIGINAL-CONTROLS.json` embeds 35 complete original files with byte counts,
SHA-256 and Git blob identities, including both failures and both successful
episodes. The product source and controls are separately frozen as complete
Git blobs. The integration parent should retain the already successful release
input workflow fix from `b971eb9dba36d52337882dabab3b06465c35c182`.

## Unchanged qualification and remaining obligations

The product gate remains 180+3 seconds, two phase workers and one archive
worker, with all 60 phases and 479882 nodes. Neither old failed episode is
replaced or reclassified. No total economic cost, study success, Agent/NDU
advantage or hardware proof follows from these source controls. Actual normal
contract generation and the new candidate's original native gate are still
required. The original 55-journal diagnostic is retained; it was not rerun for
these finite controls.
