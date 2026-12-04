"""Root data-only review of the exact F24-to-policy-history authoring request."""
import ast
import base64
import hashlib
import json
from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).resolve().parent
WS = ROOT.parents[1]


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def strict_pairs(items):
    result = {}
    for k, v in items:
        assert k not in result
        result[k] = v
    return result


def loads(raw):
    return json.loads(raw, object_pairs_hook=strict_pairs, parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


request_raw = (ROOT / 'REQUEST.json').read_bytes()
request = loads(request_raw)
driver = (ROOT / 'native_source_author.py').read_bytes()
carrier_raw = (ROOT / 'payload-carrier.json').read_bytes()
audit = loads((ROOT / 'source-audit.json').read_bytes())
assert pin(driver) == request['candidate_author'] == audit['candidate']
assert pin(carrier_raw) == request['payload_carrier'] == audit['carrier']
assert pin(request_raw) == audit['request']
ast.parse(driver)
inverse = driver.decode()
for edit in reversed(audit['edits']):
    assert inverse.count(edit['after']) == edit['count'], edit['after'][:80]
    inverse = inverse.replace(edit['after'], edit['before'], edit['count'])
reference = WS / 'nominal-publication-f24-authoring-v1/complete-artifact/files/inputs/native_source_author.py'
assert inverse.encode() == reference.read_bytes()
assert pin(inverse.encode()) == audit['original'] == request['direct_reference_author']
carrier = loads(carrier_raw)
compressed = base64.b64decode(carrier['base64'], validate=True)
assert pin(compressed) == request['payload_compressed']
dec = zlib.decompressobj(31)
raw = dec.decompress(compressed, request['payload_decoded']['bytes'] + 1)
assert dec.eof and not dec.unused_data and not dec.unconsumed_tail
assert pin(raw) == request['payload_decoded'] == audit['payload']
payload = loads(raw)
assert payload['base_commit'] == request['base_commit'] == '19770161b2589ff80457482f96f8006b3da81693'
assert payload['base_tree'] == request['base_tree'] == '2de877afbc69f2f5dd81028499aec3d63f68014c'
inventory = loads((WS / 'f24-root/source-after.json').read_bytes())
before = {r['path']: r for r in inventory}
assert len(before) == 8600 and sum(r['bytes'] for r in before.values()) == 563788399
expected = dict(before)
changes = {}
for row in [*payload['overlays'], payload['expected_contract_comparison_only'], payload['expected_plan_comparison_only']]:
    original = before[row['path']]
    assert {k: original[k] for k in ('bytes', 'sha256', 'git_blob')} == row['before']
    value = row['content'].encode() if row['encoding'] == 'utf-8' else base64.b64decode(row['content'], validate=True)
    assert pin(value) == row['candidate']
    changes[row['path']] = value
    expected[row['path']] = {**original, **pin(value)}
    if row['path'] in {r['path'] for r in payload['overlays']}:
        assert value == (ROOT.parent / 'source' / row['path']).read_bytes()
    else:
        assert row['write_to_source_permitted'] is False
assert set(changes) == set(request['expected_changed_paths']) and len(changes) == 4
assert payload['expected_plan_comparison_only']['candidate']['git_blob'] == 'd29dc6c62164e2a22aa4296cfc437cdf08cd29f6'
for path in payload['preserved_f24_nominal_paths']:
    assert before[path] == expected[path] and path not in changes


def trees(rows):
    root = {}
    all_trees = {}
    for row in rows:
        node = root
        parts = row['path'].split('/')
        assert all(p not in ('', '.', '..') for p in parts)
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        assert parts[-1] not in node
        node[parts[-1]] = (row['mode'], row['git_blob'])
    def digest(node):
        entries = []
        for name, value in node.items():
            if isinstance(value, dict):
                mode, sha, sort = '40000', digest(value), (name + '/').encode()
            else:
                mode, sha = value
                sort = name.encode()
            entries.append((sort, mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha)))
        raw = b''.join(x[1] for x in sorted(entries))
        oid = hashlib.sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        all_trees[oid] = raw
        return oid
    return digest(root), all_trees


before_tree, known_trees = trees(before.values())
after_tree, _ = trees(expected.values())
assert before_tree == request['base_tree']
assert after_tree == payload['after_tree'] == request['projected_after_tree_comparison_only'] == '298381dd3d654ec436f9527eabde6d0d75fcec6b'
assert sum(r['bytes'] for r in expected.values()) == payload['after_bytes'] == request['after_bytes'] == 563857282
transfer = payload['f24_base_transfer']
for label, local in (('source_before', 'source-before.json'), ('source_after', 'source-after.json'), ('actual_report', 'report.json')):
    value = (WS / 'nominal-publication-f24-authoring-v1/complete-artifact/files' / local).read_bytes()
    assert pin(value) == transfer[label]['pin']
assert len(transfer['source_blobs']) == 9
assert all(before[row['path']] == row for row in transfer['source_blobs'])
packed = base64.b64decode(transfer['pack_base64'], validate=True)
assert pin(packed) == transfer['pack_pin'] == request['f24_base_materialization']['pack']
assert packed[:8] == b'PACK\0\0\0\2' and hashlib.sha1(packed[:-20]).digest() == packed[-20:]
count, = struct.unpack_from('>I', packed, 8)
pos, objects, commit_raw = 12, [], None
for _ in range(count):
    first = packed[pos]
    pos += 1
    kind, size, shift = first >> 4 & 7, first & 15, 4
    while first & 128:
        first = packed[pos]
        pos += 1
        size += (first & 127) << shift
        shift += 7
        assert shift <= 64
    decoder = zlib.decompressobj()
    value = decoder.decompress(packed[pos:-20], size + 1)
    assert decoder.eof and not decoder.unconsumed_tail and len(value) == size
    pos += len(packed[pos:-20]) - len(decoder.unused_data)
    assert kind in (1, 2)
    typ = b'commit' if kind == 1 else b'tree'
    sha = hashlib.sha1(typ + b' ' + str(len(value)).encode() + b'\0' + value).hexdigest()
    if kind == 1:
        assert commit_raw is None and sha == request['base_commit']
        assert hashlib.sha256(value).hexdigest() == transfer['commit_raw_sha256']
        commit_raw = value
    else:
        assert known_trees[sha] == value
    objects.append({'type': typ.decode(), 'sha': sha, 'bytes': size})
assert pos == len(packed) - 20 and count == 8 and commit_raw is not None
assert commit_raw.startswith(b'tree 2de877afbc69f2f5dd81028499aec3d63f68014c\nparent 9bc700ad066756e89f02071f6796804fd7fb21d9\n')
assert [s['qualification_seconds'] for s in request['stages']] == [60, 180, 180]
assert all(s['cleanup_seconds'] == 3 for s in request['stages'])
assert request['original_prepare_calls'] == 9 and request['original_native_invocation_seconds'] == 30
assert request['qualification_nodes'] == 479882 and request['qualification_phase_count'] == 60
result = {'schema': 'hia.f25-native-source-author.root-request-review.v1', 'request': pin(request_raw),
          'driver': pin(driver), 'carrier': pin(carrier_raw), 'payload': pin(raw),
          'complete_inverse_to_actual_F24_author_exact': True,
          'all_four_candidate_paths_full_bytes_bound': {p: pin(v) for p, v in changes.items()},
          'only_two_host_source_overlays_written': True, 'plan_and_contract_comparison_only_until_original_prepare': True,
          'before_tree': before_tree, 'predicted_after_tree': after_tree, 'tracked_files_before_and_after': 8600,
          'nine_import_source_blobs_equal_actual_F24_authoring': True,
          'canonical_F24_pack_all_seven_trees_and_commit_independently_rebuilt': objects,
          'all_eight_current_F24_nominal_paths_preserved': True,
          'original_owners_and_budgets_preserved': [60,180,180], 'cleanup_seconds_each': 3,
          'native_calls_original_seconds': 30, 'original_prepare_calls': 9,
          'scope': 'One source authoring invocation in a new detached F24 worktree; no cold or installed qualification',
          'native_execution_performed_by_this_reader': False, 'ready_for_one_reviewed_authoring_invocation': True}
(ROOT / 'root-request-review.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
