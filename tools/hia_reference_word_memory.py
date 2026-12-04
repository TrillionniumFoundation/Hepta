"""Guarded word access for the private complete reference VMs.

The complete original helper source remains recoverable. Only a fully admitted
eight-byte access selects an existing HIA word primitive. The original byte loop
still handles every other width and invalid range, including partial writes
before the original bounds trap. Interpreter ticks and resource code are outside
this transformation.
"""
from hashlib import sha256


ORIGINAL_SUPPORT_SHA256 = 'a1f76a5c42d2608a1c4ae441bf37eb71d00a5068067c189d2807ceca8442953d'
CHANGES = (
    ('def uint(s:readbuf, at:u64, size:u64) -> u64:\n',
     'def uint(s:readbuf, at:u64, size:u64) -> u64:\n'
     '    if size == 8 and within(length(s), at, 8) == 1:\n'
     '        return load_word_le(s, at)\n'),
    ('def get(w:mutbuf, at:u64) -> u64:\n',
     'def get(w:mutbuf, at:u64) -> u64:\n'
     '    if within(length(w), at, 8) == 1:\n'
     '        return load_word_le(w, at)\n'),
    ('def write(o:mutbuf, at:u64, value:u64, size:u64) -> u64:\n',
     'def write(o:mutbuf, at:u64, value:u64, size:u64) -> u64:\n'
     '    if size == 8 and within(length(o), at, 8) == 1:\n'
     '        store_word_le(o, at, value)\n'
     '        return 0\n'),
)


def guarded_support(original):
    if type(original) is not str or sha256(original.encode()).hexdigest() != ORIGINAL_SUPPORT_SHA256:
        raise ValueError('complete original reference support differs')
    current = original
    for before, after in CHANGES:
        if current.count(before) != 1:
            raise ValueError('reference word guard has no unique complete preimage')
        current = current.replace(before, after, 1)
    inverse = current
    for before, after in reversed(CHANGES):
        if inverse.count(after) != 1:
            raise ValueError('reference word guard has no unique complete inverse')
        inverse = inverse.replace(after, before, 1)
    if inverse != original:
        raise ValueError('complete original reference support was not recovered')
    return current
