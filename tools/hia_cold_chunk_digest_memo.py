"""A complete, reversible author view for private per-chunk digest reuse.

All historical source bytes are retained. A different preimage, repeated
application or incomplete inverse refuses before a generated document exists.
Native physical reads, complete-byte comparison and whole-journal SHA remain
part of the actual driver; this author relation is not a semantic proof.
"""
from hashlib import sha256

ORIGINAL_SOURCE_SHA256 = '871cd226cf0339893b79029a24095b9bdf1123564533c81262bf05e7ed508507'
CURRENT_SOURCE_SHA256 = '609c697200553e9b1600fcede02e44e0c83521fca879839e6b1a5dfb038d76e1'
HELPERS = '\ndef chunk_digest_reset(w:mutbuf) -> u64:\n    fill_range(w, 1501408, 64, 0)\n    fill_range(w, 1507328, 65536, 0)\n    return 0\n\ndef chunk_digest_lookup(w:mutbuf, source:u64, amount:u64, fingerprint:u64) -> u64:\n    if amount < 64 or amount > 65536:\n        return 0\n    index = get(w, chunk_cache_slot(fingerprint) + 56)\n    if index == 0 or index > 1024:\n        return 0\n    row = 1507328 + (index - 1) * 64\n    if get(w, row + 8) != amount or get(w, row + 16) != fingerprint:\n        return 0\n    start = get(w, row)\n    end = get(w, 1501408)\n    if start >= end or end - start > 524288:\n        return 0\n    at = start & 524287\n    if at > 524288 - amount or same(w, 1572864 + at, source, amount) == 0:\n        return 0\n    copyw(w, 4096, row + 24, 32)\n    return 1\n\ndef chunk_digest_store(w:mutbuf, source:u64, amount:u64, fingerprint:u64) -> u64:\n    if amount < 64 or amount > 65536:\n        return 0\n    start = get(w, 1501408)\n    if start > 18446744073708961792:\n        chunk_digest_reset(w)\n        start = 0\n    rounded = (amount + 7) & 18446744073709551608\n    at = start & 524287\n    if rounded > 524288 - at:\n        start = start + 524288 - at\n    end = start + rounded\n    first = get(w, 1501416)\n    count = get(w, 1501424)\n    while count != 0 and (count == 1024 or end - get(w, 1507328 + first * 64) > 524288):\n        put(w, 1507328 + first * 64 + 8, 0)\n        first = (first + 1) & 1023\n        count = count - 1\n    index = (first + count) & 1023\n    row = 1507328 + index * 64\n    put(w, row + 8, 0)\n    put(w, row, start)\n    put(w, row + 16, fingerprint)\n    copyw(w, row + 24, 4096, 32)\n    copyw(w, 1572864 + (start & 524287), source, amount)\n    put(w, row + 8, amount)\n    put(w, 1501408, end)\n    put(w, 1501416, first)\n    put(w, 1501424, count + 1)\n    put(w, chunk_cache_slot(fingerprint) + 56, index + 1)\n    return 0\n'
CHANGES = (('        fill_range(w, 3932160, 262144, 0)\n', '        fill_range(w, 3932160, 262144, 0)\n        chunk_digest_reset(w)\n'), ('        return sha(o, w, 1131, 0, 1)\n', '        put(w, 1501440, 0)\n        put(w, 1501448, fingerprint)\n        if chunk_digest_lookup(w, 3866624, amount, fingerprint) == 1:\n            put(w, 1501440, 1)\n            put(w, 0, 1133)\n            put(w, 8, 32)\n            return 4\n        return sha(o, w, 1131, 0, 1)\n'), ('        copyw(w, 800000, 3866624, get(w, 1501304))\n', '        if get(w, 1501440) == 0:\n            chunk_digest_store(w, 3866624, get(w, 1501304), get(w, 1501448))\n        copyw(w, 800000, 3866624, get(w, 1501304))\n'), ('            put(w, 1501104, 1)\n            return sha(o, w, 1120, 0, 1)\n', '            put(w, 1501104, 1)\n            put(w, 1501440, 0)\n            if chunk_digest_lookup(w, 800000, amount, get(w, 1501112)) == 1:\n                put(w, 1501440, 1)\n                put(w, 0, 1122)\n                put(w, 8, 32)\n                return 4\n            return sha(o, w, 1120, 0, 1)\n'), ('    if phase == 1122:\n        if r != 32:\n            return finish(o, w, 74)\n', '    if phase == 1122:\n        if r != 32:\n            return finish(o, w, 74)\n        if get(w, 1501440) == 0:\n            chunk_digest_store(w, 800000, get(w, 1500296), get(w, 1501112))\n'))

def require_source(source, expected):
    if type(source) is not str or sha256(source.encode()).hexdigest() != expected:
        raise ValueError('complete digest-memo author source differs')


def replace_once(source, before, after):
    if not before or source.count(before) != 1:
        raise ValueError('digest-memo author edit has no unique complete preimage')
    return source.replace(before, after, 1)


def original_source(current):
    require_source(current, CURRENT_SOURCE_SHA256)
    restored = replace_once(current, HELPERS + '\ndef raw_cache_store(', '\ndef raw_cache_store(')
    for before, after in reversed(CHANGES):
        restored = replace_once(restored, after, before)
    require_source(restored, ORIGINAL_SOURCE_SHA256)
    return restored


def add_digest_memo(original):
    require_source(original, ORIGINAL_SOURCE_SHA256)
    current = original
    for before, after in CHANGES:
        current = replace_once(current, before, after)
    current = replace_once(current, '\ndef raw_cache_store(', HELPERS + '\ndef raw_cache_store(')
    require_source(current, CURRENT_SOURCE_SHA256)
    if original_source(current) != original:
        raise ValueError('digest-memo complete author inverse differs')
    return current
