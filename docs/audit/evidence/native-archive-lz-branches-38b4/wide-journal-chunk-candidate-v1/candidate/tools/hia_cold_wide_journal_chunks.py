"""Use the existing full private chunk domain; retain complete original checks.

This final author view changes only two private sizing constants. It does not
change execution records, plan nodes, codec grammar, token validation, exact
raw comparison, physical boundary indices, SHA-256 or whole-file re-reading.

The 4 MiB actor already admits 1..65504 raw and 33..65536 encoded bytes.
Raw 700000..765504, encoded 800000..865536 (RLE scratch through 865544),
and decoded 940000..1005504 fit the unchanged workspace. LZ scratch may
temporarily overlap the old decoded view; encoding completes before any new
decode, and the actual encoded bytes are copied to their disjoint final view.
The u16 dictionary stores pos+1 only for pos+8<=65504, so it cannot wrap.
The eight sample reads merely select an optional index bypass; they never
establish content equality or replace the full codec checks.

This bounded source relation is not a formal semantic proof or a performance
claim. Actual lossless journal comparison and unchanged ordinary owners are
required before selecting this candidate in the normal product author.
"""
from hashlib import sha256

ORIGINAL_SOURCE_SHA256 = "3e46c5eecde17bbece909614018a2566aed2a8a319a6343c1f5d2bf94e8ec99f"
CURRENT_SOURCE_SHA256 = "086838354a446f10880303d8f95c81065e650e8caaf1e5dcf23ebb2bd9d1f1bd"
RAW_CHUNK_BYTES = 65504
ENCODED_CHUNK_BYTES = 65536
CHANGES = (
    ("    count = minimum(16384, remaining)\n",
     "    count = minimum(65504, remaining)\n"),
    ("    if length(w) != 4194304 or size < 64 or size > 16384:\n",
     "    if length(w) != 4194304 or size < 64 or size > 65504:\n"),
)

def _require(source, digest):
    if type(source) is not str or sha256(source.encode()).hexdigest() != digest:
        raise ValueError("complete private journal chunk author differs")

def _replace(source, before, after):
    if source.count(before) != 1:
        raise ValueError("private journal chunk preimage differs")
    return source.replace(before, after, 1)

def original_source(current):
    _require(current, CURRENT_SOURCE_SHA256)
    restored = current
    for before, after in reversed(CHANGES):
        restored = _replace(restored, after, before)
    _require(restored, ORIGINAL_SOURCE_SHA256)
    return restored

def widen_journal_chunks(original):
    _require(original, ORIGINAL_SOURCE_SHA256)
    current = original
    for before, after in CHANGES:
        current = _replace(current, before, after)
    _require(current, CURRENT_SOURCE_SHA256)
    if original_source(current) != original:
        raise ValueError("complete private journal chunk inverse differs")
    return current
