"""Validate complete authoring payload, Git objects and inverse as data only."""
from pathlib import Path
import ast
import base64
import hashlib
import importlib.util
import json
import struct
import zlib

BASE = Path(__file__).resolve().parent
AUTH = BASE / 'native-authoring-v1'
ACTUAL = BASE.parent / 'nominal-publication-f24-authoring-v1/complete-artifact/files'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


spec = importlib.util.spec_from_file_location('source_author_data_only', AUTH / 'native_source_author.py')
author = importlib.util.module_from_spec(spec)
spec.loader.exec_module(author)
raw, payload = author.decode_payload((AUTH / 'payload-carrier.json').read_bytes())
assert raw == (AUTH / 'payload.json').read_bytes()
source_packet = json.loads((BASE / 'candidate-payload-source.json').read_bytes())
assert payload['overlays'] == source_packet['overlays']
assert len(payload['overlays']) == 2
assert not {author.PLAN, author.CONTRACT} & {row['path'] for row in payload['overlays']}
for field in ('expected_contract_comparison_only', 'expected_plan_comparison_only'):
    row = payload[field]
    assert row['write_to_source_permitted'] is False
    assert pin(author.comparison_bytes(row)) == row['candidate']
corrupt = bytearray((AUTH / 'payload-carrier.json').read_bytes())
corrupt[-2] ^= 1
try:
    author.decode_payload(bytes(corrupt))
except AssertionError:
    carrier_corruption_refused = True
else:
    raise AssertionError('altered complete carrier accepted')

audit = json.loads((AUTH / 'source-audit.json').read_bytes())
candidate = (AUTH / 'native_source_author.py').read_text()
inverse = candidate
for change in reversed(audit['edits']):
    assert inverse.count(change['after']) == change['count']
    inverse = inverse.replace(change['after'], change['before'])
reference = BASE.parent / 'nominal-publication-f24-authoring-v1/review-final/native_source_author.py'
assert inverse.encode() == reference.read_bytes()
assert pin(reference.read_bytes())['git_blob'] == 'b1136b88d2966884d48cbfb4ff4a121671ba01da'

transfer = payload['f24_base_transfer']
original_report = json.loads((ACTUAL / 'report.json').read_bytes())
for label, filename in (('source_before', 'source-before.json'), ('source_after', 'source-after.json'), ('actual_report', 'report.json')):
    assert pin((ACTUAL / filename).read_bytes()) == transfer[label]['pin']
assert original_report['passed'] and original_report['base_commit'] == author.REFERENCE_HEAD
assert original_report['source_before'] == transfer['source_before']['pin']
assert original_report['source_after'] == transfer['source_after']['pin']
before = json.loads((ACTUAL / 'source-before.json').read_bytes())
after = json.loads((ACTUAL / 'source-after.json').read_bytes())
assert author.complete_tree(before) == author.REFERENCE_TREE
assert author.complete_tree(after) == author.TREE
complete_changes = json.loads((ACTUAL / 'candidate-source-changes.json').read_bytes())['changed']
blobs = {row['path']: base64.b64decode(row['after_base64'], validate=True) for row in complete_changes}
assert len(blobs) == 9 and set(blobs) == {row['path'] for row in transfer['source_blobs']}
for row in transfer['source_blobs']:
    assert pin(blobs[row['path']]) == {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}

packed = base64.b64decode(transfer['pack_base64'], validate=True)
assert pin(packed) == transfer['pack_pin']
assert packed[:8] == b'PACK\x00\x00\x00\x02' and hashlib.sha1(packed[:-20]).digest() == packed[-20:]
count = int.from_bytes(packed[8:12], 'big')
position = 12
objects = []
for _ in range(count):
    byte = packed[position]
    position += 1
    kind, size, shift = (byte >> 4) & 7, byte & 15, 4
    while byte & 128:
        byte = packed[position]
        position += 1
        size |= (byte & 127) << shift
        shift += 7
    assert kind in (1, 2)
    inflater = zlib.decompressobj()
    item = inflater.decompress(packed[position:-20], size + 1)
    assert inflater.eof and not inflater.unconsumed_tail and len(item) == size
    position += len(packed[position:-20]) - len(inflater.unused_data)
    label = b'commit' if kind == 1 else b'tree'
    sha = hashlib.sha1(label + b' ' + str(len(item)).encode() + b'\0' + item).hexdigest()
    objects.append({'type': label.decode(), 'git_sha': sha, 'bytes': size})
    if kind == 1:
        assert sha == author.HEAD and hashlib.sha256(item).hexdigest() == transfer['commit_raw_sha256']
        assert item.startswith(('tree ' + author.TREE + '\nparent ' + author.REFERENCE_HEAD + '\n').encode())
assert position == len(packed) - 20 and [row['git_sha'] for row in objects if row['type'] == 'commit'] == [author.HEAD]

new_by_path = {row['path']: dict(row) for row in after}
for row in payload['overlays'] + [payload['expected_contract_comparison_only'], payload['expected_plan_comparison_only']]:
    assert {key: new_by_path[row['path']][key] for key in ('bytes', 'sha256', 'git_blob')} == row['before']
    new_by_path[row['path']].update(row['candidate'])
expected_rows = sorted(new_by_path.values(), key=lambda row: row['path'])
assert author.complete_tree(expected_rows) == payload['after_tree'] == '298381dd3d654ec436f9527eabde6d0d75fcec6b'
assert sum(row['bytes'] for row in expected_rows) == payload['after_bytes'] == 563857282
for name in payload['preserved_f24_nominal_paths']:
    assert new_by_path[name] == next(row for row in after if row['path'] == name)

report = {'schema':'hepta.f25-source-authoring.data-preflight.v1', 'passed':True,
          'payload':pin(raw), 'author':pin(candidate.encode()), 'complete_inverse_exact':True,
          'all_nine_F24_actual_blobs_equal_original_captured_bytes':True,
          'original_source_inventories_whole_pin_and_tree_equal':True,
          'tree_commit_only_pack':pin(packed), 'pack_objects':objects,
          'new_source_tree_comparison_only':payload['after_tree'],
          'new_source_total_bytes':payload['after_bytes'], 'new_source_files':8600,
          'F24_nominal_eight_source_paths_preserved':True,
          'carrier_corruption_refused':carrier_corruption_refused,
          'only_two_host_overlays':True, 'generated_plan_and_contract_never_overlayed':True,
          'native_execution':False, 'git_objects_imported':False,
          'remote_authoring_launched':False, 'qualification_claimed':False}
with (AUTH / 'data-preflight.json').open('xb') as stream:
    stream.write((json.dumps(report, indent=2, sort_keys=True) + '\n').encode())
print(json.dumps({key:value for key,value in report.items() if key!='pack_objects'},indent=2))
