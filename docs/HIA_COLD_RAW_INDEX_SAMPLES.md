# Private raw-index sample selector

This development change reduces the work used to choose a candidate in the
cold qualification driver's optional pre-encode index. The original raw
selector reads every byte through its word/tail fingerprint. The new selector
reads eight words spread across the admitted raw chunk. It does not decide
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
`span = size - 8`, the eight relative offsets are
`0, span>>3, (2*span)>>3, ..., (6*span)>>3, span`.
Each complete eight-byte read is inside the same raw chunk. The original
uniform-sample bypass remains active. The fingerprint uses wrapping `u64`
arithmetic and remains only a bounded-table selector.

The new author option is `raw_index_samples`. Explicit `False` recovers the
complete previous author. Its default follows the complete current word,
digest-memo, raw-index-bypass, codec and small-record profile. Older partial
profiles retain their exact existing author; enabling the new option on an
incomplete profile raises an error.

## Validation performed

The original source reproduced the exact checked-in 376,461-byte HIA driver
at base commit `352d4edc034859c31fc18eb33c47b36e7d79ee65`.
The new source generates 378,683 bytes, with 74 functions, 1,287 blocks and
6,340 operations. The normal `render_assembly` path checks whole-Core admission
and the canonical assembly/Core round trip during this generation.

Eleven pure-data tests passed with no skips. They check the full author inverse,
unchanged acceptance functions, every admitted sample range, actual helper
reads and wrapping arithmetic, successful candidate read/hash/decode/compare
paths, equal-sample but different-content fallback, an empty index, the existing
uniform bypass, historical author profiles and explicit option types.
The state tests interpret the actual scalar author with immutable byte-array
I/O. Their independent output decoder verifies the accepted raw bytes.

These tests do not run the native driver or establish a cold-chain speedup.
An immutable-data comparison against original cold journals is being evaluated
separately. Candidate hit rates can change even when final journal bytes agree.
Native performance and full same-source cold qualification remain required.

## Integration gate

This is a source candidate. The new author dependency must be included in the
normal source/build/package contract, and that complete source must be frozen
and qualified together. A cold receipt from the unchanged 1,919-source base
does not qualify this changed driver. No budget extension, phase removal or
old-result substitution is part of this change.
