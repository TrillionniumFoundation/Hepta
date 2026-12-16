"""Pure stdlib source and inverse checks; do not import project modules."""
from pathlib import Path
import ast
import difflib
import hashlib
import json

HERE = Path(__file__).resolve().parent
OLD = 'tools/hia_current_composition_ndu_profile.py'
NEW = 'tools/hia_current_base_ndu_profile.py'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def definition(raw, name):
    text = raw.decode()
    module = ast.parse(text)
    node, = [n for n in module.body if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == name]
    return ast.get_source_segment(text, node)

def inverse_delta(old, new):
    # Build an exact edit script from complete byte lines, then replay both ways.
    before, after = old.splitlines(keepends=True), new.splitlines(keepends=True)
    edits = difflib.SequenceMatcher(a=before, b=after, autojunk=False).get_opcodes()
    rebuilt_old, rebuilt_new = [], []
    for tag, a, b, c, d in edits:
        if tag == 'equal':
            assert before[a:b] == after[c:d]
        rebuilt_old.extend(before[a:b] if tag != 'equal' else after[c:d])
        rebuilt_new.extend(after[c:d] if tag != 'equal' else before[a:b])
    assert b''.join(rebuilt_old) == old and b''.join(rebuilt_new) == new
    return [{'tag': tag, 'before_lines': [a,b], 'after_lines': [c,d]}
            for tag,a,b,c,d in edits if tag != 'equal']

old = (HERE/'original'/OLD).read_bytes()
new = (HERE/'source'/NEW).read_bytes()
previous = json.loads((HERE/'STATIC.json').read_bytes())
preserved = previous['whole_definition_bytes_preserved']
assert all(definition(old,name) == definition(new,name) for name in preserved)
assert definition(new,'package_policy').replace('    _require_bound()\n','',1) == definition(old,'package_policy')
assert definition(new,'main').replace('    _require_bound()\n','',1) == definition(old,'main')

worker_path = 'tools/generate_hia_native_worker_sources.py'
worker_old = (HERE/'original'/worker_path).read_bytes()
worker_new = (HERE/'source'/worker_path).read_bytes()
inverse = worker_new.decode().replace("choices=('current-composition-ndu-v1', 'current-base-ndu-v1')",
                                    "choices=('current-composition-ndu-v1',)")
inverse = inverse.replace("            selector = ('tools.hia_current_base_ndu_profile'\n                        if args.ndu_profile == 'current-base-ndu-v1'\n                        else 'tools.hia_current_composition_ndu_profile')\n            command = [sys.executable, '-m', selector, '--profile', args.ndu_profile]",
                          "            command = [sys.executable, '-m', 'tools.hia_current_composition_ndu_profile',\n                       '--profile', args.ndu_profile]")
assert inverse.encode() == worker_old
cold_path = 'tools/hia_native_cold_prepare.py'
cold_old = (HERE/'original'/cold_path).read_bytes()
cold_new = (HERE/'source'/cold_path).read_bytes()
assert cold_new.replace(b'choices=("current-composition-ndu-v1", "current-base-ndu-v1")',
                        b'choices=("current-composition-ndu-v1",)') == cold_old

for path in ('MANIFEST.in','tools/hia_selfhost_contract.py'):
    before = (HERE/'original'/path).read_bytes()
    after = (HERE/'source'/path).read_bytes()
    for name in previous['registrations']:
        line = ('include '+name+'\n') if path == 'MANIFEST.in' else ('    '+repr(name)+',\n')
        assert after.count(line.encode()) == 1
        after = after.replace(line.encode(),b'',1)
    assert after == before

files = {}
diffs = []
for path in sorted((HERE/'source').rglob('*')):
    if not path.is_file():
        continue
    name = str(path.relative_to(HERE/'source'))
    raw = path.read_bytes()
    files[name] = pin(raw)
    if path.suffix == '.py':
        compile(raw, name, 'exec', dont_inherit=True)
    baseline = HERE/'original'/name
    before = baseline.read_bytes() if baseline.is_file() else b''
    diffs.append(''.join(difflib.unified_diff(before.decode().splitlines(True), raw.decode().splitlines(True),
                 fromfile=name if baseline.is_file() else '/dev/null', tofile=name)))

tests = ast.parse((HERE/'source/tests/test_hia_current_base_ndu_profile.py').read_bytes())
methods = [n.name for n in ast.walk(tests) if isinstance(n,ast.FunctionDef) and n.name.startswith('test_')]
assert len(methods) == 8
current = ast.parse(new)
bindings = {node.targets[0].id: node.value for node in current.body if isinstance(node,ast.Assign)
            and len(node.targets)==1 and isinstance(node.targets[0],ast.Name)}
pending_names = ['REPORT_EXPANDED','CALLS_EXPANDED','OBSERVED_HEAD','OBSERVED_TREE','OBSERVED_SOURCE_MAP',
                 'OBSERVED_SOURCE_FILES','OBSERVED_SOURCE_MAP_BYTES','OBSERVED_CAPTURE_COUNT']
assert all(isinstance(bindings[name],ast.Constant) and bindings[name].value is None for name in pending_names)
pins = bindings['PINS']
assert isinstance(pins,ast.Dict)
for name in ('RANK','REPORT','CALLS','OBSERVER'):
    values = [v for k,v in zip(pins.keys,pins.values,strict=True) if isinstance(k,ast.Name) and k.id==name]
    assert len(values)==1 and isinstance(values[0],ast.Constant) and values[0].value is None

result = {'schema':'hepta.audit.current-base-ndu-selector-source-check.v1',
          'status':'STATIC_SOURCE_AND_INVERSE_PASS_UNBOUND', 'project_imported':False,
          'product_executed':False, 'tests_executed':0, 'normal_author_executed':False,
          'native_executed':False, 'bound_profile':False, 'draft_files':files,
          'whole_definitions_exact':preserved,
          'package_policy_exact_after_removing_initial_binding_guard':True,
          'main_exact_after_removing_initial_binding_guard':True,
          'worker_whole_inverse_exact':True,'cold_prepare_whole_inverse_exact':True,
          'host_registrations_whole_inverse_exact':True,
          'selector_complete_diff_inverse':inverse_delta(old,new),
          'planned_source_methods':methods,
          'pending_actual_evidence':['complete new constructor terminal and source identity',
            'complete raw report, native calls and successor contract',
            'all original source/capture postflight maps and all eight products',
            'new consumer eight controls and normal package author/check']}
(HERE/'SOURCE.diff').write_text(''.join(diffs))
(HERE/'DRAFT_REVIEW.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
print(json.dumps(result,indent=2,sort_keys=True))
