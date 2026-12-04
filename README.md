# F22 formal original failure readback

Exact Hepta head `11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9`, original run
47280066178, job 144863205463, artifact 15816310381. The job failed its original
step 7. The complete original log and API metadata are retained.

The original ZIP is 317684366 bytes, with official digest
`706acb948486744945f1efdf75435e1af81a3e91bd87608d39419584de70c93e`.
This readback used bounded HTTP ranges, checked exact 206 / Content-Range /
length, read the complete central inventory and checked each selected member
through its complete CRC and SHA. It does **not** claim an independently
recomputed whole-ZIP SHA. Signed URLs are not retained.

## Actual request and cleanup

The exact official owner writer and a previously retained data-only decoder are
included whole. The decoder verifies all 32 header words, child/event extents,
PID plus start-time identities, seen/kill/reap pairs, event order, original
status derivation and final cleanup. `HIACOR01` word 1 is status.

| Original owner | Status / return | Request elapsed ns | Cleanup elapsed ns |
| --- | --- | ---: | ---: |
| Toolchain | 0 / 0 | 62384000538 | 6738079 |
| Cold | 2 / 124 | 180000637892 | 39643068 |

The original cold 180-second request expired. Its original 3-second cleanup
finished with empty final children, kernel ECHILD and all identities reaped.
The outer observer returned 74 after 302373352223 ns with a 756-second budget
and empty stderr; this was not an outer timeout. The full observer records the
exact F22 source head.

## Retained phase progress

Both selected CLI journals were read to their final physical byte and decoded
to complete original record boundaries. Every record, process receipt timing
and immutable value provenance is in `cli-progress.json`.

| Original phase | Complete records | Planned records | Complete process calls | Sum of recorded process elapsed ns |
| --- | ---: | ---: | ---: | ---: |
| Modified CLI | 805 | 836 | 49 | 5939169295 |
| Original CLI | 144 | 988 | 9 | 2467492381 |

Neither retained journal contains a failure record. Unpublished operations have
no inferred timing or result. This run cannot inherit F20 formal's node-825
failure attribution. The two phases overlap, so their process-time sums are not
a decomposition of total wall time.

The actual original catalog contains all 60 phases / 479882 planned nodes.
The central inventory contains 31 nonempty archive entries and an empty
modified-multi archive. These are inventory facts, not a claim that the
contents of all 31 archives were fully verified in this minimal readback.

Both complete original CLI journals are retained as lossless deterministic
gzip carriers. Full original hashes, CRCs and decoded lengths are recorded in
the profile and selected-member receipts. Original raw selected receipts,
observer JSON and catalog are retained directly. No producer, compiler, VM,
native artifact or original acceptance gate was executed or rerun here.

The archive forward-read candidate is a separate source-only scope. These
original failures are retained regardless of the candidate's future outcome.

## Reproduce the retained data readback

In a separate copy of this data packet, run `python restore_cli_journals.py`
to check both complete carrier identities and restore the exact original bytes.
Then `python read_owner_result.py` and `python read_cli_progress.py` reproduce
the owner and CLI reports from the retained original files and exact source
decoders. These commands only decode data. They do not run a compiler, producer,
VM, native artifact or acceptance gate. The original report and stream identities
are in the complete file manifest for comparison after reproduction.
