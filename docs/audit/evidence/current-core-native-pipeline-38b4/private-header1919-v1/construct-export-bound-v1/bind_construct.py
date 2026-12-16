"""Bind only actual public fresh61/normal11 originals; never run a product."""
from pathlib import Path, PurePosixPath
import ast
import difflib
import hashlib
import json
import pprint
import zipfile

ROOT = Path(__file__).resolve().parent
ORIGINAL = Path('/tmp/runtime-private-header-fresh1919-result-49846639333')
OUT = ROOT / 'construct-bound'
COMMIT = '08f6038fe8eaa8d82a40bf4eba553b0edd02f6b4'
PREFIX = 'docs/audit/evidence/current-core-native-pipeline-38b4/private-header1919-v1/fresh-same-head-originals-v1/'

def pin(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

data = json.loads((ORIGINAL / 'ACTUAL_BINDINGS.json').read_bytes())
readback = json.loads((ORIGINAL / 'READBACK.json').read_bytes())
public = json.loads((ORIGINAL / 'PUBLIC_PARTS_READBACK.json').read_bytes())
assert readback['status'] == 'DATA_READBACK_PASS'
assert public['status'] == 'COMPLETE_PUBLIC_ORIGINAL_ZIP_READBACK_PASS'
assert public['public_commit'] == COMMIT and public['archive'] == data['archive'] == readback['archive']
assert public['parts_count'] == 4 and public['original_members'] == 333
assert data['source'] == '352d4edc034859c31fc18eb33c47b36e7d79ee65'
assert data['source_tree'] == '6af70ab8737fd0326fb34ca4b0a5728c84902939'
assert data['changed_sources'] == data['changed_development_artifacts'] == []
archive_raw = (ORIGINAL / 'original.zip').read_bytes()
assert pin(archive_raw) == data['archive']
with zipfile.ZipFile(ORIGINAL / 'original.zip') as archive:
    outer = json.loads(archive.read('RESULT.json'))
    seed = json.loads(archive.read('fresh-preseed/report.json'))
    seed_root = PurePosixPath(outer['fresh_preseed']['path']).parent
    roots = []
    for row in seed['initial_roots']:
        member = 'fresh-preseed/' + PurePosixPath(row['path']).relative_to(seed_root).as_posix()
        image = archive.read(member)
        assert {k:pin(image)[k] for k in ('bytes','sha256')} == {k:row[k] for k in ('bytes','sha256')}
        roots.append(dict(name=row['name'], original_path=row['path'], **pin(image)))
    observer_pin = pin(archive.read('DRIVER.py'))
assert observer_pin['git_blob'] == 'e670e0f2f7d34719db5ad1fc9edd408c4ba354eb'
parts = tuple(dict(commit=COMMIT, path=PREFIX+'artifact/'+x['path'],
                   **{k:x[k] for k in ('bytes','sha256','git_blob')}) for x in data['parts'])
manifest_raw = (ORIGINAL / 'ARTIFACT_MANIFEST.json').read_bytes()
public_inputs = {
    'normal/actions-original.zip': dict(**data['archive'], parts=parts),
    'normal/ARTIFACT_MANIFEST.json': dict(commit=COMMIT, path=PREFIX+'ARTIFACT_MANIFEST.json', **pin(manifest_raw)),
}
values = dict(PREPARED_FROM_TREE=data['source_tree'], PREPARED_FROM_BYTES=data['source_bytes'],
    ORIGINAL_NORMAL_RUN=data['run'], ORIGINAL_NORMAL_JOB=data['job'],
    ORIGINAL_NORMAL_RUNNER='e0897541ffd0c249ca58eb639d6e10d36ef39561',
    ORIGINAL_NORMAL_RUNNER_TREE='fa1a008f465120a1b871d481bf300be0a048f2dd',
    ORIGINAL_NORMAL_OBSERVER_PIN=observer_pin, NORMAL_ARCHIVE_MEMBER_COUNT=data['members'],
    NORMAL_ARCHIVE_PART_COUNT=len(parts), NORMAL_ARCHIVE_EXPANDED_BYTES=data['member_bytes'],
    NORMAL_OUTER_PIN=data['outer'], HEAD=data['source'], TREE=data['source_tree'],
    PREPARED_FROM=data['source'], COUNT=data['source_files'], SOURCE_BYTES=data['source_bytes'],
    PREPARATION_PIN=data['preparation'], PRESEED_PIN=data['preseed'], PUBLIC_INPUTS=public_inputs, ROOTS=roots)
base = (ROOT / 'construct-unbound/observe_native_construct_export.py').read_text()
assert pin(base.encode())['git_blob'] == '0f1dcd751caf3280f6deb302164739f886f99bd5'
current = base
edits = []
for name, value in values.items():
    before = '\n'+name+' = None\n'
    after = '\n'+name+' = '+pprint.pformat(value,sort_dicts=True,width=120)+'\n'
    assert current.count(before) == 1 and value is not None, name
    current = current.replace(before,after,1)
    edits.append(dict(name=name,before=before,after=after))
restored = current
for item in reversed(edits):
    assert restored.count(item['after']) == 1, item['name']
    restored = restored.replace(item['after'],item['before'],1)
assert restored == base
def functions(raw):
    lines=raw.splitlines(True)
    return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef)}
assert functions(base) == functions(current)
workflow = (ROOT / 'construct-unbound/hia-private-header-core-pipeline-construct-export.yml').read_text()
assert workflow.count('UNBOUND_FRESH_PREPARED_HEAD') == 1
bound_workflow = workflow.replace('UNBOUND_FRESH_PREPARED_HEAD',data['source'])
assert bound_workflow.replace(data['source'],'UNBOUND_FRESH_PREPARED_HEAD') == workflow
OUT.mkdir(exist_ok=True)
(OUT / 'observe_native_construct_export.py').write_text(current)
(OUT / 'hia-private-header-core-pipeline-construct-export.yml').write_text(bound_workflow)
(OUT / 'BOUND.diff').write_text(''.join(difflib.unified_diff(base.splitlines(True),current.splitlines(True),fromfile='unbound-observer',tofile='actual-fresh-originals-bound-observer')))
(OUT / 'WORKFLOW_BOUND.diff').write_text(''.join(difflib.unified_diff(workflow.splitlines(True),bound_workflow.splitlines(True),fromfile='unbound-workflow',tofile='352d-workflow')))
(OUT / 'EDITS.json').write_text(json.dumps(edits,sort_keys=True,indent=2)+'\n')
result = dict(schema='hepta.fresh1919-construct-actual-input-binding.v1',status='BOUND_SOURCE_ONLY_NOT_EXECUTED',
    source=data['source'], source_tree=data['source_tree'], source_files=data['source_files'],source_bytes=data['source_bytes'],
    original_run=data['run'], original_job=data['job'],original_artifact=data['artifact'],
    public_original_commit=COMMIT,public_original_archive=data['archive'],public_archive_full_readback=True,
    actual_fresh_calls=61,actual_normal_calls=11,same_head_zero_changes=True,
    bindings=values,observer=pin(current.encode()),workflow=pin(bound_workflow.encode()),
    complete_inverse=True,all_functions_unchanged=len(functions(current)),
    construct_export_executed=False,whole_cold_qualified=False,installed_qualified=False)
(OUT / 'BINDINGS.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ('status','source','source_tree','observer','workflow','all_functions_unchanged')}))
