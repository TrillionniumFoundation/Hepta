"""Select private raw-index candidates from eight bounded word reads.

This selector is not a content hash or an integrity check. It only chooses a
candidate in the driver's private, optional pre-encode index. The original
encoded-byte fingerprint, physical read, digest, decoder and complete raw-byte
comparison remain unchanged. A candidate with different decoded bytes takes
the original pack path. No execution result or successful check is reused.

The exact source preimage admits a 4 MiB workspace and chunks of at most
16384 bytes, and calls the selector only for size >= 64. All eight word reads
are therefore inside the original raw view. The original uniform-sample
bypass remains intact. The complete source inverse prevents silent transfer
of this argument to a different author or profile.
"""
import ast
from hashlib import sha256


ORIGINAL_SOURCE_SHA256 = '3e46c5eecde17bbece909614018a2566aed2a8a319a6343c1f5d2bf94e8ec99f'
BEFORE = '            fingerprint = chunk_fingerprint(w, 700000, count)'
AFTER = '            fingerprint = raw_index_fingerprint(w, count)'
HELPER = '''
def raw_index_fingerprint(w:mutbuf, size:u64) -> u64:
    span = size - 8
    value = 14695981039346656037 ^ size
    value = (value ^ word_load(w, 700000)) * 1099511628211
    value = (value ^ word_load(w, 700000 + (span >> 3))) * 1099511628211
    value = (value ^ word_load(w, 700000 + ((span * 2) >> 3))) * 1099511628211
    value = (value ^ word_load(w, 700000 + ((span * 3) >> 3))) * 1099511628211
    value = (value ^ word_load(w, 700000 + ((span * 4) >> 3))) * 1099511628211
    value = (value ^ word_load(w, 700000 + ((span * 5) >> 3))) * 1099511628211
    value = (value ^ word_load(w, 700000 + ((span * 6) >> 3))) * 1099511628211
    value = (value ^ word_load(w, 700000 + span)) * 1099511628211
    return value
'''


def _require_original(source):
    if type(source) is not str or sha256(source.encode()).hexdigest() != ORIGINAL_SOURCE_SHA256:
        raise ValueError('complete private raw-index source preimage differs')
    if source.count(BEFORE) != 1 or 'raw_index_fingerprint' in source:
        raise ValueError('private raw-index candidate selection differs')


def original_source(current):
    if type(current) is not str or not current.endswith(HELPER):
        raise ValueError('complete sampled raw-index helper differs')
    body = current[:-len(HELPER)]
    if body.count(AFTER) != 1:
        raise ValueError('sampled raw-index caller differs')
    restored = body.replace(AFTER, BEFORE, 1)
    _require_original(restored)
    return restored


def sample_raw_index(source):
    _require_original(source)
    current = source.replace(BEFORE, AFTER, 1) + HELPER
    if original_source(current) != source:
        raise ValueError('sampled raw-index complete inverse differs')

    old = ast.parse(source)
    new = ast.parse(current)
    if len(new.body) != len(old.body) + 1 or new.body[-1].name != 'raw_index_fingerprint':
        raise ValueError('sampled raw-index function set differs')
    changed = []
    for before, after in zip(old.body, new.body):
        if ast.dump(before) != ast.dump(after):
            changed.append(before.name)
    if changed != ['archive_step']:
        raise ValueError('sampled raw-index modifies an unrelated function')
    return current
