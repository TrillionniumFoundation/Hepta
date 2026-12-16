"""Widen only complete uniform words in a validated op5 stdout region.

All generic journal memory/import paths retain the original 16384 cap. Only
file-backed result_partition state 1 and boundary index 2 (stdout) may pre-read
up to 65504 bytes without crossing the original region end. Before encoding,
the complete 65504-byte candidate (8188 u64 words) must consist of the same
word; otherwise the effective encoded and consumed length returns to 16384.

Nonuniform stdout may therefore incur a larger pre-read while retaining the
old encoded width. This is an observable cost tradeoff, not a speedup claim.
No partial-word extension is admitted. All existing encode/decode, exact raw
comparison, SHA, physical indices and independent whole-file reread stay.
No new work-buffer field, source tag or sampling-based equality is introduced.
The separate general-wide candidate and frozen product source remain unchanged.
"""
from hashlib import sha256
ORIGINAL_SOURCE_SHA256 = '3e46c5eecde17bbece909614018a2566aed2a8a319a6343c1f5d2bf94e8ec99f'
CURRENT_SOURCE_SHA256 = '7d6841eed4bff6180b78d763a51bba9e69e2f123feaebe63293559e8f9de8f54'
CHANGES = (('            put(w, 1501208, index)\n            return minimum(count, end - position)\n', '            put(w, 1501208, index)\n            if index == 2 and word_load(w, 1500256) != 0:\n                count = minimum(65504, remaining)\n            return minimum(count, end - position)\n'), ('    if phase == 1101:\n        count = word_load(w, 1500288)\n        put(w, 1501288, 0)\n', '    if phase == 1101:\n        count = word_load(w, 1500288)\n        if count > 16384 and complete_stdout_word_run(w, count) != 1:\n            count = 16384\n            put(w, 1500288, count)\n        put(w, 1501288, 0)\n'), ('    if length(w) != 4194304 or size < 64 or size > 16384:\n', '    if length(w) != 4194304 or size < 64 or size > 65504:\n'))
TRAILER = '\n\ndef complete_stdout_word_run(w: mutbuf, size: u64) -> u64:\n    if length(w) != 4194304 or size != 65504:\n        return 0\n    if word_load(w, 1501200) != 1 or word_load(w, 1500256) == 0 or word_load(w, 1501208) != 2:\n        return 0\n    first = word_load(w, 700000)\n    at = 700008\n    while at < 765504:\n        if word_load(w, at) != first:\n            return 0\n        at = at + 8\n    return 1\n'

def _require(source,digest):
    if type(source) is not str or sha256(source.encode()).hexdigest()!=digest:
        raise ValueError("complete original stdout journal author differs")

def _replace(source,before,after):
    if source.count(before)!=1:
        raise ValueError("complete stdout journal source preimage differs")
    return source.replace(before,after,1)

def original_source(current):
    _require(current,CURRENT_SOURCE_SHA256)
    if not current.endswith(TRAILER) or current.count(TRAILER)!=1:
        raise ValueError("complete stdout word predicate differs")
    restored=current[:-len(TRAILER)]
    for before,after in reversed(CHANGES):
        restored=_replace(restored,after,before)
    _require(restored,ORIGINAL_SOURCE_SHA256)
    return restored

def uniform_stdout_chunks(original):
    _require(original,ORIGINAL_SOURCE_SHA256)
    current=original
    for before,after in CHANGES:
        current=_replace(current,before,after)
    current+=TRAILER
    _require(current,CURRENT_SOURCE_SHA256)
    if original_source(current)!=original:
        raise ValueError("complete original stdout journal inverse differs")
    return current
