# Private raw-index sample selector

This development change reduces the work used to choose a candidate in the
cold qualification driver's optional pre-encode index. The original raw
selector reads every byte through its word/tail fingerprint. The new selector
keeps that operation for chunks of at most 512 bytes and reads 32 words spread
across longer admitted raw chunks. It does not decide
content equality, accept a journal chunk, or reuse an execution result.

The existing acceptance path remains complete: read the prior physical encoded
bytes, require the original encoded boundary-table entry, check the encoded
SHA-256 (or the existing exact-byte digest memo), decode those bytes, and compare
the complete decoded bytes with the current raw chunk. A different chunk with
the same samples returns to the original encoder. The independent stopped-phase
archive, full journal hashing, source identity, process ownership, limits and
deadlines are unchanged by this transform.

## Source relation and admitted range

`tools/hia_cold_raw_index_samples.py` accepts the complete existing driver author
with SHA-256 `3e46c5eecde17bbece909614018a2566aed2a8a319a6343c1f5d2bf94e8ec99f`.
It changes one call in `archive_step` and appends one helper. The inverse must
recover the exact complete preimage. Every other original function, including
the encoded fingerprint and all acceptance checks, is unchanged.

The original entry requires a 4 MiB workspace. `archive_count` bounds a raw
chunk by 16,384 bytes and the call site requires at least 64 bytes. With
`span = size - 8`, the 32 long-chunk relative offsets are
`0, span>>5, (2*span)>>5, ..., (30*span)>>5, span`.
Each complete eight-byte read is inside the same raw chunk. The original
uniform-sample bypass remains active. The fingerprint uses wrapping `u64`
arithmetic, followed by `value ^ (value >> 32)` on the long-chunk path, and
remains only a bounded-table selector. Short chunks retain the complete old
fingerprint without this additional fold.

The new author option is `raw_index_samples`. Explicit `False` recovers the
complete previous author. Its default follows the complete current word,
digest-memo, raw-index-bypass, codec and small-record profile. Older partial
profiles retain their exact existing author; enabling the new option on an
incomplete profile raises an error.

## Validation performed

The original source reproduced the exact checked-in 376,461-byte HIA driver
at base commit `352d4edc034859c31fc18eb33c47b36e7d79ee65`.
The current source generates 386,233 bytes, with 74 functions, 1,289 blocks and
6,540 operations. The normal `render_assembly` path checks whole-Core admission
and the canonical assembly/Core round trip during this generation.

Eleven pure-data tests passed with no skips. They check the full author inverse,
unchanged acceptance functions, every admitted sample range, actual helper
reads and wrapping arithmetic, successful candidate read/hash/decode/compare
paths, equal-sample but different-content fallback, an empty index, the existing
uniform bypass, historical author profiles and explicit option types.
The state tests interpret the actual scalar author with immutable byte-array
I/O. Their independent output decoder verifies the accepted raw bytes.

The current eleven-test run took 11.051 seconds; the combined tests, whole-Core
generation and exact source inverse took 14.657 seconds. All 182 captured Python
source files were unchanged across the operation. These times measure source
validation, not native driver execution.

## Original-journal comparison and candidate selection

Two immutable-data readers examined the 28 available journals of original run
`49869637611`, source `352d4edc034859c31fc18eb33c47b36e7d79ee65`.
They decoded 933,434 complete chunks containing 6,264,499,834 raw bytes. For
each candidate, every complete modeled journal output was byte-for-byte equal
to its original. Partial tails were not qualified. The original archive was
unchanged after each reader finished.

| Selector | Bytes read by raw selector | Original encoder requests | Candidate encoded bytes read |
| --- | ---: | ---: | ---: |
| Original full fingerprint | 1,870,580,449 | 843,378 | 560,952,667 |
| Eight samples, first candidate | 30,209,600 | 849,461 | 604,326,051 |
| Eight samples with final fold | 30,209,600 | 844,639 | 609,229,138 |
| Full short chunks, 16 long samples | 46,228,934 | 845,890 | 581,446,789 |
| Full short chunks, 32 long samples, selected | 62,276,806 | 843,187 | 600,867,122 |

The selected 32-sample variant removes 1,808,303,643 modeled selector-read bytes
and 191 modeled encoder requests relative to the original. It adds 39,914,455
candidate encoded-read bytes. Full comparison rejects 8,839 different-content
raw-index candidates; those are ordinary index collisions, not accepted bytes.
The eight-sample attempt is retained in the preceding source commit, with its
larger encoder-request count.

This is an algorithmic-work comparison. The readers retain each canonical
encoder result from the original journal rather than executing the encoder
again. They execute the index decisions and independently decode and compare
the complete output bytes. They do not run native code, measure a native
speedup, or establish a full cold-chain result. Native timing and complete
same-source cold qualification remain required.

## Integration gate

This is a source candidate. The new author dependency must be included in the
normal source/build/package contract, and that complete source must be frozen
and qualified together. A cold receipt from the unchanged 1,919-source base
does not qualify this changed driver. No budget extension, phase removal or
old-result substitution is part of this change.
