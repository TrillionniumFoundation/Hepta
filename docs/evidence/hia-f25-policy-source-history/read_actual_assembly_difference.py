"""Read the failed original CI operands as data; execute no ELF or compiler."""
from pathlib import Path
import hashlib
import json
import struct

BASE = Path(__file__).resolve().parent
RAW = BASE.parent / 'f24-root/original-failures/core'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


old = (RAW / 'next-node-operand-3.bin').read_bytes()
current = (RAW / 'next-node-operand-94.bin').read_bytes()
assert (len(old), hashlib.sha256(old).hexdigest()) == (2253647, '671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c')
assert (len(current), hashlib.sha256(current).hexdigest()) == (2254315, '390d6f3556e125b25f841d2a9fe9b5c7c00665bf57a539a11a6139d8446d00a8')
for raw in (old, current):
    assert raw[:16] == b'\x7fELF\x02\x01\x01' + bytes(9)
    assert struct.unpack_from('<HHIQQQIHHHHHH', raw, 16) == (2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
    assert struct.unpack_from('<II6Q', raw, 64) == (1, 5, 0, 0x400000, 0x400000, len(raw), len(raw), 4096)

# The original complete journal's v1 policy emission is 100792 bytes at
# sequence1006.  stage_semantic packs that ninth FRONT component last; all
# eight other components and every prefix byte are compared below.
current_policy_bytes = 100792
policy_start = len(current) - current_policy_bytes
assert policy_start == 2153523
old_policy = old[policy_start:]
new_policy = current[policy_start:]
assert len(old_policy) == 100124 and len(new_policy) - len(old_policy) == 668
assert old[:96] == current[:96] and old[112:policy_start] == current[112:policy_start]
differences = [index for index, (a, b) in enumerate(zip(old[:policy_start], current[:policy_start])) if a != b]
assert differences == [96, 97, 104, 105]
suffix = 0
while suffix < min(len(old_policy), len(new_policy)) and old_policy[-suffix - 1] == new_policy[-suffix - 1]:
    suffix += 1
report = {
    'schema': 'hepta.hia.original-assembly-policy-difference.v1',
    'base_commit': '19770161b2589ff80457482f96f8006b3da81693',
    'original_failed_node': {'sequence': 1102, 'operation': 6, 'args': [94, 3, 0]},
    'inputs': {'bootstrap_id3': {'path': str(RAW / 'next-node-operand-3.bin'), **pin(old)},
               'rebuilt_id94': {'path': str(RAW / 'next-node-operand-94.bin'), **pin(current)}},
    'policy_offset': policy_start, 'historical_policy': pin(old_policy), 'current_policy': pin(new_policy),
    'policy_length_difference': 668,
    'entire_prefix_equal_except_ELF_file_and_memory_sizes': True,
    'prefix_changed_byte_offsets': differences,
    'policy_common_suffix_bytes': suffix,
    'interpretation': 'The complete observed image difference is confined to the final publication policy and the two ELF sizes. The source inverse is independently checked in source-author-report.json.',
    'journal_metadata_source': 'Parent strict full HIAQAZ01/02/03 decoding of original Core/Formal/parent artifacts; this reader independently validates the two complete extracted operands.',
    'elf_executed': False, 'native_compiler_executed': False, 'original_failure_reclassified': False,
}
target = BASE / 'actual-assembly-difference.json'
with target.open('xb') as stream:
    stream.write((json.dumps(report, indent=2, sort_keys=True) + '\n').encode())
print(json.dumps(report, indent=2))
