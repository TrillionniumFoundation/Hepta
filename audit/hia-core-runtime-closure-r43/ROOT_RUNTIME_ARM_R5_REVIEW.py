from pathlib import Path
import ast
import base64
import hashlib
import json
import re
import zlib

PACKET = Path('/tmp/hia-audited-prerequisites-parallel-a79e-r5/packet')
ROOT = Path('/tmp/hia-root-restored-r42/runtime-arm-r3')

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def tree(rows):
    root = {}
    for row in rows:
        path = row['path'].split('/')
        assert all(part not in ('', '.', '..') for part in path)
        target = root
        for part in path[:-1]:
            target = target.setdefault(part, {})
            assert isinstance(target, dict)
        assert path[-1] not in target
        target[path[-1]] = (row['mode'], row['git_blob'])
    def visit(node):
        records = []
        for name, value in node.items():
            directory = isinstance(value, dict)
            mode, digest = ('40000', visit(value)) if directory else value
            records.append((name.encode() + (b'/' if directory else b''),
                            mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(digest)))
        raw = b''.join(record for _, record in sorted(records))
        return hashlib.sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return visit(root)

def methods(source):
    out = {}
    for node in ast.parse(source).body:
        if isinstance(node, ast.ClassDef):
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and child.name.startswith('test_'):
                    out[node.name + '.' + child.name] = ast.dump(child, include_attributes=False)
    return out

raw = (ROOT / 'CANDIDATE_R5.json').read_bytes()
assert pin(raw)['sha256'] == '4fb1b9e7318ea1ed161e079d40233b753e1ec1f67a17e866e88bc55e1f0e62c6'
candidate = json.loads(raw)
assert candidate['runtime'] == '775fe613f04bc41fe3371b70491508762ef4993c'
assert candidate['candidate_commit'] is None and candidate['original_60min_qualification_still_pending']
assert not candidate['original_four_product_suites_executed']
rows_raw = (PACKET / 'AFTER_SOURCE_ROWS.json').read_bytes()
assert pin(rows_raw) == candidate['full_source_rows']
rows = json.loads(rows_raw)
assert len(rows) == candidate['after_rows'] == 12532
assert sum(row['bytes'] for row in rows) == candidate['after_bytes'] == 496522136
assert tree(rows) == candidate['proposed_tree'] == '176b0f0656392c432d19762832eba09c70478f8b'
before_rows = {row['path']: dict(row) for row in rows}
leaves = {}
for leaf in candidate['files']:
    leaves[leaf['path']] = leaf
    for direction in ('before', 'after'):
        record = leaf[direction]
        if record is not None:
            assert pin(record['utf8'].encode()) == record['pin']
    after = leaf['after']['pin']
    row = before_rows[leaf['path']]
    assert row['mode'] == leaf['mode'] == '100644'
    assert all(row[key] == value for key, value in after.items())
    if leaf['before'] is None:
        del before_rows[leaf['path']]
    else:
        before_rows[leaf['path']] = {'path':leaf['path'], 'mode':leaf['mode'], **leaf['before']['pin']}
assert len(before_rows) == 12530
assert sum(row['bytes'] for row in before_rows.values()) == 496460291
assert tree(before_rows.values()) == candidate['base_tree'] == 'e679f68dceeaafaeb521198e8e3fa5a966297d2f'
assert len(leaves) == 4

workflow = leaves['.github/workflows/hia-audited-candidate-integration.yml']
tests = leaves['tests/test_hia_audited_group_gate.py']
process_tests = leaves['tests/test_hia_audited_prerequisite_group.py']
known_files = {'.github/workflows/hia-audited-candidate-integration.yml':'WORKFLOW.yml',
               'scripts/hia_audited_prerequisite_group.py':'HELPER.py',
               'tests/test_hia_audited_group_gate.py':'PROJECTION_TEST.py',
               'tests/test_hia_audited_prerequisite_group.py':'CONTROLS.py'}
for name, local in known_files.items():
    assert (ROOT / local).read_bytes() == leaves[name]['after']['utf8'].encode()

scope = {'re': re}
names = {'PARALLEL_TRIGGER_PATH_PROJECTION', 'PARALLEL_PREREQUISITE_STEP_PROJECTION'}
for node in ast.parse(tests['after']['utf8']).body:
    if isinstance(node, ast.Assign):
        selected = [t.id for t in node.targets if isinstance(t, ast.Name) and t.id in names]
        for name in selected:
            scope[name] = ast.literal_eval(node.value)
    elif isinstance(node, ast.FunctionDef) and node.name == 'original_parallel_prerequisite_projection':
        exec(compile(ast.Module(body=[node], type_ignores=[]), '<reviewed-inverse-only>', 'exec'), scope)
assert scope['original_parallel_prerequisite_projection'](workflow['after']['utf8']) == workflow['before']['utf8']
old_methods = methods(tests['before']['utf8'])
new_methods = methods(tests['after']['utf8'])
assert len(old_methods) == 49 and len(new_methods) == 55
assert all(new_methods[name] == body for name, body in old_methods.items())
assert len(methods(process_tests['after']['utf8'])) == 29

original = candidate['actual_report']
assert pin(original['utf8'].encode()) == original['pin']
assert (ROOT / 'ORIGINAL_REPORT.json').read_bytes() == original['utf8'].encode()
report = json.loads(original['utf8'])
assert report['status'] == 'PASS' and report['returncode'] == 0 and report['errors'] == []
assert report['echild'] and report['group_absent'] and report['materialized_unchanged'] and report['prefix_unchanged']
assert report['metadata_wall_seconds'] == 180 and report['cleanup_seconds'] == 3
assert report['elapsed'] < 180 and [m['testsRun'] for m in report['methods']] == [55, 29]
assert [len(m['discovered']) for m in report['methods']] == [55, 29]
assert not report['project_execution'] and not report['original_four_product_suites_executed']

request_raw=(ROOT/'ACTUAL_REQUEST.json').read_bytes()
assert pin(request_raw)['git_blob']==candidate['actual_request_blob']=='7ac5cd4a5b2084363fd88f68cdd70a50d6c61e3e'
request=json.loads(request_raw);transport=json.loads(request['stdin'])
assert request['host']=='ai395' and not transport['actual_product_execution']
compressed=base64.b64decode(transport['compressed_base64'],validate=True)
assert len(compressed)==transport['compressed_bytes'] and hashlib.sha256(compressed).hexdigest()==transport['compressed_sha256']
payload=zlib.decompress(compressed,47)
assert len(payload)==transport['payload_bytes'] and hashlib.sha256(payload).hexdigest()==transport['payload_sha256']
input_rows=json.loads(payload);assert len(input_rows)==transport['file_count']==13
inputs={}
for row in input_rows:
    data=base64.b64decode(row['base64'],validate=True)
    assert pin(data)=={key:row[key] for key in ('bytes','sha256','git_blob')}
    assert row['path'] not in inputs;inputs[row['path']]=data
for name,leaf in leaves.items():
    assert inputs['candidate/'+name]==leaf['after']['utf8'].encode()
for name,data in inputs.items():
    if name.startswith('before/'):
        relative=name[len('before/'):]
        if relative not in leaves:
            assert inputs['candidate/'+relative]==data

events_raw=(ROOT/'ACTUAL_AI_EVENTS.json').read_bytes()
assert pin(events_raw)['sha256']=='32f6c179464fac28d6441d1a80f12768b753735a6619a8816efcecc70c9dc278'
observations=json.loads(events_raw)
assert observations['host']=='ai395' and observations['job']==candidate['actual_job']
assert not observations['local_events_substituted'] and not observations['reexecuted']
assert observations['report']==original['pin']
original_files={}
for row in observations['originals']:
    data=row['utf8'].encode();assert pin(data)==row['pin']
    assert row['path'] not in original_files;original_files[row['path']]=data
assert len(original_files)==4
event_count=0
for group in report['methods']:
    directory=group['directory']
    result=json.loads(original_files[directory+'/RESULT.json'])
    events=[json.loads(line) for line in original_files[directory+'/EVENTS.jsonl'].splitlines()]
    assert result['testsRun']==group['testsRun']==len(group['discovered'])
    assert result['discovered']==group['discovered'] and result['elapsed']==group['elapsed']
    assert result['successful'] and result['failures']==result['errors']==result['skipped']==[]
    assert [(event['event'],event['id']) for event in events]==[(phase,name) for name in group['discovered'] for phase in ('start','stop')]
    assert all(left['monotonic']<=right['monotonic'] for left,right in zip(events,events[1:]))
    event_count+=len(events)
assert event_count==168

review = {
    'schema':'hepta.audit.root-runtime-arm-r5-review.v1',
    'status':'SOURCE_REQUEST_AND_ACTUAL_84_CONTROLS_REVIEW_PASSED',
    'candidate_pin':pin(raw), 'base_commit':candidate['runtime'],
    'base_tree':candidate['base_tree'], 'candidate_tree':candidate['proposed_tree'],
    'before_files':12530, 'after_files':12532, 'after_bytes':496522136,
    'changed_leaves':[{'path':leaf['path'],'before':None if leaf['before'] is None else leaf['before']['pin'],
                       'after':leaf['after']['pin']} for leaf in candidate['files']],
    'exact_workflow_inverse_to_original':True, 'original_test_methods_preserved':49,
    'workflow_controls':55, 'process_controls':29,
    'actual_job':candidate['actual_job'], 'actual_parent_report_pin':original['pin'],
    'actual_parent_report_elapsed':report['elapsed'], 'owner_seconds':180, 'cleanup_seconds':3,
    'local_metadata_directory_is_not_actual_ai_originals':True,
    'actual_request_pin':pin(request_raw),
    'all_four_source_leaves_equal_actual_request_inputs':True,
    'actual_ai_events_pin':pin(events_raw),
    'actual_ai_events_verified':168,
    'actual_ai_full_events_readback_pending':False,
    'four_original_product_suites_executed':False,
    'original_60_minute_job_qualification_pending':True,
    'source_pair_with_new_core_pending':True,
    'whole_product_qualified':False,
}
output = Path(__file__).with_suffix('.json')
output.write_text(json.dumps(review, indent=2, sort_keys=True) + '\n')
print(json.dumps({'review':str(output), 'pin':pin(output.read_bytes()),
                  'status':review['status'], 'tree':review['candidate_tree'],
                  'original_methods_preserved':49, 'controls':[55,29]}))
