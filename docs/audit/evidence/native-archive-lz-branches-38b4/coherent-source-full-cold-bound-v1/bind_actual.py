"""Bind actual immutable inputs into the reviewed original cold-chain observer."""
from pathlib import Path
import ast, difflib, gzip, hashlib, json, zipfile

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / 'cold-post-unbound-001/after'
DATA = ROOT.parent / 'construct-original-001'
HEAD = '27cf72205df9af0c740f13c1f54acc078ee2b0df'
CUSTODY = 'ae1af016c150582811954fb87f2f6a6d4e0dfd84'
PREFIX = 'docs/audit/evidence/native-archive-lz-branches-38b4/coherent-source-construct-original-v1/'

def pin(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
        git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

original = (BASE / 'observe_native_cold_post.py').read_bytes()
workflow = (BASE / 'hia-final-common-full-cold-post.yml').read_bytes()
assert pin(original)['git_blob'] == '92d4591e4d3fc2bb00d6cec82bc30e8d8a11daf3'
assert pin(workflow)['git_blob'] == 'bbede79ddc14e803f9e03e118c93413528283f06'
result = json.loads((DATA / 'readback-v1/RESULT.json').read_bytes())
domain = json.loads((DATA / 'CAPTURE_DOMAIN_READBACK.json').read_bytes())
projection = json.loads((DATA / 'cold-input/MANIFEST_PROJECTION_READBACK.json').read_bytes())
manifest_raw = (DATA / 'cold-input/readback/MANIFEST.json').read_bytes()
manifest = json.loads(manifest_raw)
assert result['status'] == 'PASS' and result['source_head'] == HEAD
assert domain['status'] == 'COMPLETE_ACTUAL_CAPTURE_DOMAIN_EQUAL'
assert domain['captured_input_count'] == 1951 and domain['actual_part_count'] == 5
assert projection['status'] == 'LOSSLESS_FIELD_PROJECTION_PASS'
assert pin(manifest_raw) == projection['cold_consumer_manifest']
assert result['archive'] == manifest['archive'] == projection['original_zip']
assert result['member_count'] == len(manifest['members']) == 2039
assert result['expanded_bytes'] == sum(x['bytes'] for x in manifest['members']) == 465140358
index = {x['path']: x for x in manifest['members']}
original_names = ('observation/RESULT.json', 'build/qualification.json',
    'export/qualification.json', 'inputs/preparation/report.json')
original_pins = {name: {key:index[name][key] for key in ('bytes','sha256')} for name in original_names}
with zipfile.ZipFile(DATA / 'original.zip') as z:
    outer = json.loads(z.read('observation/RESULT.json'))
    prep = json.loads(z.read('inputs/preparation/report.json'))
    contract = json.loads(z.read('export/run/source/docs/HIA_SELFHOST_CORE_SUPPORT.json'))
    metadata = json.loads(z.read('export/run/source/docs/HIA_NATIVE_SELFHOST_METADATA.json'))
    before = json.loads(gzip.decompress(z.read('observation/SOURCE_BEFORE.json.gz')))
    assert before == json.loads(gzip.decompress(z.read('observation/SOURCE_AFTER.json.gz')))
    source_index = {x['path']:x for x in before}
    assert prep['base_commit'] == outer['source_head'] == HEAD
    assert prep['changed_sources'] == prep['changed_development_artifacts'] == outer['changed_sources'] == []
    native = contract['native_cold_qualification']
    assert native['phase_plan_catalog'] == metadata['native_cold_qualification']['phase_plan_catalog']
    phase_count = len(native['phase_plan_catalog'])
    nodes = sum(x['node_count'] for x in native['phase_plan_catalog'])
    assert (phase_count, nodes) == (60, 479890)
    chain = source_index['tools/hia_native_cold_chain.py']
    assert {key:chain[key] for key in ('bytes','sha256','git_blob')} == dict(
        bytes=40341, sha256='fb49df0f0c99de6b39368c4465fd937c7997cd16e18e93dec27d40459e7f11cb',
        git_blob='2a173b1f21d6c168be659f4da62b59d543ada94e')
values = dict(HEAD=HEAD, TREE=result['source_tree'], COUNT=result['source_files'],
    SOURCE_BYTES=result['source_bytes'], ORIGINAL_RUN=result['run_id'], ORIGINAL_JOB=result['job_id'],
    ORIGINAL_RUNNER=result['runner_head'], ARTIFACT_ID=result['artifact_id'], ARTIFACT_PIN=result['archive'],
    ARCHIVE_MEMBERS=result['member_count'], ARCHIVE_BYTES=result['expanded_bytes'],
    CUSTODY_COMMIT=CUSTODY, CUSTODY_PREFIX=PREFIX, MANIFEST_PIN=pin(manifest_raw),
    ORIGINAL_PINS=original_pins, ORIGINAL_SUPPLIER='/home/runner/work/_temp/hia-authority-entry-construct-export-49670329044-1/evidence',
    EXPECTED_NODES=nodes, NATIVE_SOURCE_BYTES=result['exported_bytes'])
assert len(values) == 18
source = original.decode()
changes = []
for name, value in values.items():
    old = '\n'+name+' = None\n'
    expression = 'Path('+repr(value)+')' if name == 'ORIGINAL_SUPPLIER' else repr(value)
    new = '\n'+name+' = '+expression+'\n'
    assert source.count(old) == 1, name
    source = source.replace(old,new)
    changes.append((old,new))
reverse = source
for old,new in reversed(changes):
    assert reverse.count(new) == 1
    reverse = reverse.replace(new,old)
assert reverse.encode() == original
old_tree, new_tree = ast.parse(original), ast.parse(source)
old_functions = {n.name:ast.get_source_segment(original.decode(),n) for n in old_tree.body if isinstance(n,ast.FunctionDef)}
new_functions = {n.name:ast.get_source_segment(source,n) for n in new_tree.body if isinstance(n,ast.FunctionDef)}
assert old_functions == new_functions and len(old_functions) == 21
start = original.decode().index('    sys.path.insert(0, str(SOURCE))\n')
end = original.decode().index('\nexcept BaseException:\n    report',start)
execution = original.decode()[start:end]
assert execution in source and len(execution.encode()) == 3973
tail = original.decode()[original.decode().index('\nfinally:\n    errors = []\n'):]
assert source.endswith(tail) and len(tail.encode()) == 3308
new_workflow = workflow.decode().replace('UNBOUND_FINAL_PRODUCT_COMMIT',HEAD)
assert workflow.decode().count('UNBOUND_FINAL_PRODUCT_COMMIT') == 1
assert new_workflow.replace(HEAD,'UNBOUND_FINAL_PRODUCT_COMMIT').encode() == workflow
out = ROOT / 'bound'
out.mkdir(exist_ok=False)
(out / 'observe_native_cold_post.py').write_text(source)
(out / 'hia-final-common-full-cold-post.yml').write_text(new_workflow)
(out / 'SOURCE.diff').write_text(''.join(difflib.unified_diff(original.decode().splitlines(True),source.splitlines(True),fromfile='reviewed-unbound/observe_native_cold_post.py',tofile='actual-bound/observe_native_cold_post.py')))
(out / 'WORKFLOW.diff').write_text(''.join(difflib.unified_diff(workflow.decode().splitlines(True),new_workflow.splitlines(True),fromfile='reviewed-unbound/workflow.yml',tofile='actual-bound/workflow.yml')))
review = dict(schema='hepta.audit.same-source-full-cold-actual-binding.v1',status='STATIC_BOUND_NOT_ACTIVATED',
    source_head=HEAD, source_tree=result['source_tree'], bindings=values, actual_binding_count=len(values),
    complete_source_inverse=True, complete_workflow_inverse=True, entire_functions_byte_equal=21,
    original_execution=pin(execution.encode()), original_finally=pin(tail.encode()),
    observer=pin(source.encode()), workflow=pin(new_workflow.encode()),
    original_unbound_observer=pin(original), original_unbound_workflow=pin(workflow),
    actual_construct_readback=pin((DATA/'readback-v1/RESULT.json').read_bytes()),
    actual_capture_domain=pin((DATA/'CAPTURE_DOMAIN_READBACK.json').read_bytes()),
    member_manifest_projection=pin((DATA/'cold-input/MANIFEST_PROJECTION_READBACK.json').read_bytes()),
    source_and_preparation_and_construct_same_head=True, source_changes_empty=True,
    actual_cold_phase_count=phase_count, actual_cold_node_sum=nodes, construct_node_count_distinct=4751,
    original_inner_cold_seconds=180, original_inner_cleanup_seconds=3, original_ordinary_seconds=1800,
    original_stage_limits=[['full-cold',360],['post-bootstrap',360],['ordinary-release',1830],
        ['depot-install',360],['depot-verify',360],['installed-source-rebuild',1830]],
    original_aggregate_seconds=5400, extra_installed_entry_fixture_added=False,
    native_execution=False, native_qualification_transferred=False, whole_cold_qualified=False)
(out/'BOUND_REVIEW.json').write_text(json.dumps(review,sort_keys=True,indent=2)+'\n')
print(json.dumps(review,sort_keys=True,indent=2))
