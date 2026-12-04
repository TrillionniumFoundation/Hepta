"""Root independent data review; never import or execute the source author."""
from pathlib import Path
import ast
import base64
import hashlib
import json
import zlib

ROOT = Path('/workspace/scratch/a0c846c577cc')
HERE = ROOT/'f26-core-static-policy-v1/native-authoring-v2'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

request = json.loads((HERE/'REQUEST.json').read_bytes())
author = (HERE/'native_source_author.py').read_bytes()
old = (ROOT/'f25-cold-policy-history-v1/native-authoring-v1/native_source_author.py').read_bytes()
assert pin(author) == request['candidate_author']
assert pin(old) == request['direct_reference_author']
replacements = json.loads((HERE/'author-exact-replacements.json').read_bytes())
assert len(replacements) == 37
forward, positions = old.decode(), []
for row in replacements:
    assert row['before'] and row['before'] in forward
    parts = forward.split(row['before'])
    offsets, offset = [], len(parts[0])
    for tail in parts[1:]:
        offsets.append(offset)
        offset += len(row['after'])+len(tail)
    forward = row['after'].join(parts)
    positions.append(offsets)
assert forward.encode() == author
inverse = author.decode()
for row, offsets in reversed(list(zip(replacements, positions))):
    for offset in reversed(offsets):
        assert inverse[offset:offset+len(row['after'])] == row['after']
        inverse = inverse[:offset]+row['before']+inverse[offset+len(row['after']):]
assert inverse.encode() == old
old_ast, new_ast = ast.parse(old), ast.parse(author)
functions = ('pin', 'save', 'physical', 'unique_object', 'reject_constant', 'data_json',
             'write_exact', 'leaves', 'complete_tree', 'comparison_bytes')
for name in functions:
    a = next(n for n in old_ast.body if isinstance(n, ast.FunctionDef) and n.name == name)
    b = next(n for n in new_ast.body if isinstance(n, ast.FunctionDef) and n.name == name)
    assert ast.dump(a, include_attributes=False) == ast.dump(b, include_attributes=False)
carrier_raw = (HERE/'payload-carrier.json').read_bytes()
assert pin(carrier_raw) == request['payload_carrier']
carrier = json.loads(carrier_raw)
compressed = base64.b64decode(carrier['base64'], validate=True)
assert pin(compressed) == request['payload_compressed']
decoder = zlib.decompressobj(31)
payload_raw = decoder.decompress(compressed, request['payload_decoded']['bytes']+1)
assert decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
assert pin(payload_raw) == request['payload_decoded']
assert payload_raw == (HERE/'payload.json').read_bytes()
payload = json.loads(payload_raw)
assert payload['base_commit'] == '524da27dc40a5f88911699710be27be7696259ab'
assert payload['base_tree'] == '298381dd3d654ec436f9527eabde6d0d75fcec6b'
assert payload['after_tree'] == 'a1e9a0546f6a5a4c5932a4d1535f991f50087266'
for row in payload['overlays']:
    raw = row['content'].encode()
    assert pin(raw) == row['candidate']
    assert raw == (ROOT/'f26-core-static-policy-v1/source'/row['path']).read_bytes()
    ast.parse(raw)
assert len(payload['overlays']) == 4
for key in ('expected_policy_comparison_only', 'expected_contract_comparison_only'):
    row = payload[key]
    assert row['write_to_source_permitted'] is False
    assert pin(row['content'].encode()) == row['candidate']
host_raw = (ROOT/'f26-core-static-policy-v1/source/tools/hia_selfhost_contract.py').read_bytes()
host_inverse = host_raw.replace(b"    'tools/hia_core_static_policy.py',\n", b'', 1)
host_inverse = host_inverse.replace(b"    'tests/test_hia_core_static_policy.py',\n", b'', 1)
assert pin(host_inverse)['git_blob'] == '595bdbb13d10bbdcc4dd0637571683575fde389e'
assert len(host_raw)-len(host_inverse) == 83
assert request['stages'][0]['qualification_seconds'] == 60
assert [s['qualification_seconds'] for s in request['stages'][1:]] == [180,180]
assert all(s['cleanup_seconds'] == 3 for s in request['stages'])
assert request['native_source_count'] == 1897
assert request['qualification_phase_count'] == 60 and request['qualification_nodes'] == 479882
assert request['original_prepare_calls'] == 9 and request['original_native_invocation_seconds'] == 30
report = {'schema':'hepta.f26.root-original-author-request-review.v1', 'status':'SOURCE_REVIEW_PASS',
          'request':pin((HERE/'REQUEST.json').read_bytes()), 'author':pin(author),
          'old_author':pin(old), 'whole_37_forward_inverse_equal':True,
          'prior_reader_v1_error':'Data review wrongly assumed all replacement target strings occur once; retained v1, now reconstructs exact positions from the whole original and reverses all 37 transformations.',
          'unchanged_original_function_ast':list(functions), 'complete_payload':pin(payload_raw),
          'all_four_overlay_complete_bytes_match_reviewed_source':True,
          'hosted_sdist_two_insertions_whole_inverse_equal':True,
          'reviewed_complete_driver_and_child_code':True,
          'native_execution':False, 'qualification_inherited':False,
          'execution_decision':'GO_EXACT_SINGLE_REQUEST_KEY',
          'idempotency_key':request['idempotency_key']}
out=HERE/'root-request-review.json'
with out.open('x') as stream:
    stream.write(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps({'path':str(out), **pin(out.read_bytes()), 'status':report['status']}))
