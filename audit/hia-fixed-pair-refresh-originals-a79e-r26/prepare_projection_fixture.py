import ast
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path('/tmp/hia-root-recovered-a79e-r23')
BEFORE = ROOT / 'factory-environment-controls.py'
AFTER = ROOT / 'factory-environment-controls-after.py'
OLD_BLOB = '7ac1cf4b0d2a9118ade8cf45f39931422ae0cac6'
def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}
old = BEFORE.read_text()
anchor = 'BASE = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"}\n'
added = anchor + '# Complete pre-migration source retained by the full-history generation checkout.\n' + 'MIGRATION_EXPORTER_BLOB = "' + OLD_BLOB + '"\n'
assert old.count(anchor) == 1
read_before = '        raw = (ROOT / driver.ARM_EXPORTER).read_bytes()\n'
read_after = '        raw = driver.git(ROOT, "cat-file", "blob", MIGRATION_EXPORTER_BLOB)\n'
assert old.count(read_before) == 2
new = old.replace(anchor, added, 1).replace(read_before, read_after)
assert new.replace(read_after, read_before).replace(added, anchor, 1) == old
old_tree, new_tree = ast.parse(old), ast.parse(new)
def methods(tree):
    return {n.name: n for cls in tree.body if isinstance(cls, ast.ClassDef)
            for n in cls.body if isinstance(n, ast.FunctionDef)}
before_methods, after_methods = methods(old_tree), methods(new_tree)
assert before_methods.keys() == after_methods.keys()
changed = [key for key in before_methods if ast.dump(before_methods[key]) != ast.dump(after_methods[key])]
assert changed == ['test_arm_source_projection_preserves_complete_original_code', 'test_arm_source_projection_refuses_mutated_preimages']
for key in before_methods:
    a, b = before_methods[key], after_methods[key]
    if key in changed:
        assert ast.dump(ast.Module(body=a.body[1:] if key.endswith('mutated_preimages') else a.body[2:], type_ignores=[])) == ast.dump(ast.Module(body=b.body[1:] if key.endswith('mutated_preimages') else b.body[2:], type_ignores=[]))
    else:
        assert ast.dump(a) == ast.dump(b)
assert len(before_methods) == 7
raw = (ROOT / 'arm-exporter-original-migration-preimage.py').read_bytes()
assert raw == (ROOT / 'arm-exporter-historical-readback.py').read_bytes()
assert pin(raw) == {'bytes':114422, 'sha256':'84679ee86355d1d0706c9eede3f8be49dfc5b7d42c741900fd907222c42f1a2e', 'git_blob':OLD_BLOB}
AFTER.write_text(new)
candidate = {'schema':'hepta.runtime.cloud-projection-historical-fixture.v1',
    'base':'a568484798b8236f026b3cb557c928326d7aef75',
    'path':'.github/scripts/test_hia_cloud_source_pair_env.py',
    'before':{**pin(old.encode()),'text':old}, 'after':{**pin(new.encode()),'text':new},
    'historical_exporter':pin(raw),'original_tests':7,'changed_test_inputs':changed,
    'all_original_assertions_and_rejection_cases_preserved':True,
    'old_projectors_unchanged':True,'actual_product_execution':False}
(ROOT / 'projection-fixture-candidate.json').write_text(json.dumps(candidate,indent=2)+'\n')

work = ROOT / 'projection-fixture-controls'
assert not work.exists(), 'fresh local metadata fixture required'
work.mkdir()
mapping = {
 '.github/scripts/hia_cloud_source_pair.py':'same-core-new-factory.py',
 '.github/scripts/test_hia_cloud_source_pair_env.py':'factory-environment-controls.py',
 'scripts/local_qualification.py':'factory-local-qualification.py',
 'scripts/source_byte_boundary.py':'factory-source-byte-boundary.py',
 'scripts/qualification_path_fence.py':'factory-path-fence.py',
 'tests/hia_arm64_subject_export.py':'arm-exporter-current.py',
}
for dest, src in mapping.items():
    path=work/dest; path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes((ROOT/src).read_bytes())
commands=[]
for argv,request in [(['git','init','--quiet','--initial-branch=metadata'],None),(['git','hash-object','-w','--stdin'],raw)]:
    result=subprocess.run(argv,cwd=work,input=request,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
    assert result.returncode == 0, result.stderr
    if request is not None: assert result.stdout.strip().decode() == OLD_BLOB
    commands.append({'argv':argv,'returncode':result.returncode,'stdout':result.stdout.decode(),'stderr':result.stderr.decode()})
for label,source in [('before',old),('after',new)]:
    (work/'.github/scripts/test_hia_cloud_source_pair_env.py').write_text(source)
    argv=[sys.executable,'-I','-B',str(work/'.github/scripts/test_hia_cloud_source_pair_env.py')]
    start=time.monotonic()
    result=subprocess.run(argv,cwd=work,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90)
    elapsed=time.monotonic()-start
    (ROOT/('projection-fixture-'+label+'.stdout')).write_bytes(result.stdout)
    (ROOT/('projection-fixture-'+label+'.stderr')).write_bytes(result.stderr)
    commands.append({'label':label,'argv':argv,'returncode':result.returncode,'elapsed_seconds':elapsed,
                     'stdout':pin(result.stdout),'stderr':pin(result.stderr)})
    assert b'Ran 7 tests in ' in result.stderr
    if label=='before':
        assert result.returncode==1 and b'FAILED (errors=2)' in result.stderr
        assert result.stderr.count(b'RuntimeError: ARM exporter full preimage differs')==2
    else:
        assert result.returncode==0 and result.stderr.endswith(b'\nOK\n')
        assert b'skipped' not in result.stderr
result={'schema':'hepta.runtime.cloud-projection-historical-fixture-controls.v1',
 'status':'PASS_METADATA_REGRESSION_ONLY','python':sys.version,
 'source_candidate':{k:candidate[k] for k in ('before','after','historical_exporter')},
 'commands':commands,'original_test_count':7,'baseline':{'passed':5,'errors':2},
 'candidate':{'passed':7,'errors':0,'skipped':0},'generator_executed':False,'native_product_executed':False}
for k in ('before','after'): result['source_candidate'][k].pop('text')
(ROOT/'projection-fixture-controls.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
