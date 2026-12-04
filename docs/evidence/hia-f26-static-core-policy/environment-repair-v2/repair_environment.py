"""Restore only the original native CI's explicit host test dependencies."""
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

BASE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f26-core-package-a0c846c577cc-v1')
ROOT = BASE / 'frozen-source'
OLD = BASE / 'original-five-steps-v1'
OUT = BASE / 'environment-repair-jsonschema-v2'
PYTHON = BASE / 'package-venv-v1/bin/python'
HEAD = '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b'
TREE = 'a1e9a0546f6a5a4c5932a4d1535f991f50087266'
WORKFLOW_SHA = 'ec4c64da1c54518682bdd60eceb598c1717ae06daf224e6ccdb219c966e9227e'
PACKAGES = ['setuptools==78.1.1', 'wheel==0.46.3', 'z3-solver==4.15.4.0', 'jsonschema==4.26.0']
ORIGINAL_LINE = '      - run: python -m pip install ' + ' '.join(PACKAGES)
INPUT = json.loads(sys.stdin.buffer.read())

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def save(name, value):
    with (OUT / name).open('x') as stream:
        stream.write(json.dumps(value, sort_keys=True, indent=2) + '\n')

def git(*args):
    return subprocess.check_output(['/usr/bin/git', '-C', str(ROOT), *args],
                                   env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0', 'GIT_NO_LAZY_FETCH': '1'}, timeout=30).decode().strip()

def check_source():
    assert git('rev-parse', 'HEAD') == HEAD and git('rev-parse', 'HEAD^{tree}') == TREE
    assert git('status', '--porcelain', '--untracked-files=all') == ''
    inventory = json.loads((BASE / 'source-before.json').read_bytes())
    assert len(inventory) == 8602 and sum(row['bytes'] for row in inventory) == 563875787
    for row in inventory:
        assert pin((ROOT / row['path']).read_bytes()) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}, row['path']
    return {'head': HEAD, 'tree': TREE, 'files': len(inventory), 'bytes': 563875787,
            'inventory': pin((BASE/'source-before.json').read_bytes()), 'all_bytes_verified': True}

def check_old():
    names = ['request.json', 'result.json', 'github-env']
    names += [f'step-{step}.{ext}' for step in (7,8,9,10,11) for ext in ('sh','stdout','stderr')]
    result = {name: pin((OLD / name).read_bytes()) for name in names}
    assert result['result.json']['sha256'] == '5f79765e0085c03822b7a2b1258f6bcada6b0c01a3dedbed0aa0be6a97efa7f0'
    assert result['step-11.stderr']['sha256'] == '306b4a3b6da644c1564b4c64bb8be6290118dcc93d735672b8fa4ad491e73228'
    result['runtime/hia-cold.json'] = pin((OLD/'runtime/hia-cold.json').read_bytes())
    result['runtime/hia-cold.generations.json'] = pin((OLD/'runtime/hia-cold.generations.json').read_bytes())
    return result

INVENTORY_CODE = r'''
import hashlib, importlib.metadata as md, importlib.util, json, pathlib, sys
def digest(raw): return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
rows=[]
for dist in md.distributions():
    name=dist.metadata['Name']
    row={'name':name,'version':dist.version,'location':str(dist.locate_file('')),'metadata':{}}
    for n in ('METADATA','RECORD','INSTALLER','direct_url.json'):
        text=dist.read_text(n)
        if text is not None: row['metadata'][n]=digest(text.encode())
    rows.append(row)
rows.sort(key=lambda x:(x['name'].lower(),x['version'],x['location']))
seeds=[]
spec=importlib.util.find_spec('ensurepip')
if spec:
    import ensurepip
    roots=[pathlib.Path(ensurepip.__file__).parent/'_bundled']
    shared=getattr(ensurepip,'_WHEEL_PKG_DIR',None)
    if shared: roots.append(pathlib.Path(shared))
    for root in roots:
        if root.is_dir():
            for path in sorted(root.glob('*.whl')):
                seeds.append({'path':str(path),**digest(path.read_bytes())})
real=pathlib.Path(sys.executable).resolve()
print(json.dumps({'version':sys.version,'executable':sys.executable,'base_executable':sys._base_executable,
                  'prefix':sys.prefix,'base_prefix':sys.base_prefix,'python_image':{'path':str(real),**digest(real.read_bytes())},
                  'pip_available':importlib.util.find_spec('pip') is not None,'ensurepip_available':spec is not None,
                  'ensurepip_seed_wheels':seeds,'distributions':rows},sort_keys=True))
'''

OUT.mkdir(mode=0o700)
env = {'PATH': str(PYTHON.parent) + ':/usr/bin:/bin', 'HOME': str(OUT),
       'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8', 'TZ': 'UTC',
       'PYTHONDONTWRITEBYTECODE': '1', 'PIP_CONFIG_FILE': '/dev/null',
       'PIP_DISABLE_PIP_VERSION_CHECK': '1'}
report = {'schema': 'hepta.f26-original-ci-host-dependencies.v1', 'passed': False,
          'product_head': HEAD, 'product_tree': TREE, 'original_dependency_line': ORIGINAL_LINE,
          'original_packages': PACKAGES, 'venv': str(PYTHON.parent.parent), 'calls': [],
          'environment': env, 'native_commands_executed': False, 'original_gate_budgets_changed': False,
          'tmpdir_override_added': False, 'old_failure_relabelled': False}
started = time.monotonic_ns()

def call(name, argv, timeout):
    before = time.monotonic_ns()
    with (OUT/(name+'.stdout')).open('xb') as stdout, (OUT/(name+'.stderr')).open('xb') as stderr:
        child = subprocess.run(argv, cwd=ROOT, env=env, stdout=stdout, stderr=stderr, timeout=timeout, check=False)
    item = {'name': name, 'argv': argv, 'timeout_seconds': timeout, 'returncode': child.returncode,
            'elapsed_ns': time.monotonic_ns()-before,
            'stdout': pin((OUT/(name+'.stdout')).read_bytes()), 'stderr': pin((OUT/(name+'.stderr')).read_bytes())}
    report['calls'].append(item)
    assert child.returncode == 0, item
    return (OUT/(name+'.stdout')).read_bytes()

try:
    workflow = (ROOT/'.github/workflows/hia-core.yml').read_bytes()
    assert pin(workflow)['sha256'] == WORKFLOW_SHA and workflow.decode().splitlines().count(ORIGINAL_LINE) == 1
    report['source_before'] = check_source()
    report['old_failure_before'] = check_old()
    before = json.loads(call('before-packages', [str(PYTHON), '-I', '-B', '-c', INVENTORY_CODE], 30))
    save('before-packages.json', before)
    if not before['pip_available']:
        assert before['ensurepip_available'], 'venv has neither pip nor original interpreter ensurepip'
        call('ensurepip', [str(PYTHON), '-I', '-B', '-m', 'ensurepip', '--upgrade'], 60)
    install_argv = [str(PYTHON), '-m', 'pip', 'install', *PACKAGES, '--report', str(OUT/'pip-install-report.json'), '--log', str(OUT/'pip-debug.log')]
    call('pip-install', install_argv, 600)
    install_report = json.loads((OUT/'pip-install-report.json').read_bytes())
    report['pip_report'] = pin((OUT/'pip-install-report.json').read_bytes())
    report['downloaded_distributions'] = [{'name': item['metadata']['name'], 'version': item['metadata']['version'],
                                           'download_info': item['download_info'], 'requested': item.get('requested')}
                                          for item in install_report['install']]
    after = json.loads(call('after-packages', [str(PYTHON), '-I', '-B', '-c', INVENTORY_CODE], 30))
    save('after-packages.json', after)
    versions = {row['name'].lower().replace('_','-'): row['version'] for row in after['distributions']}
    for requirement in PACKAGES:
        name, version = requirement.split('==')
        assert versions[name] == version
    assert after['executable'] == before['executable'] and after['python_image'] == before['python_image']
    assert all(Path(row['location']).is_relative_to(PYTHON.parent.parent) for row in after['distributions'])
    call('required-import', [str(PYTHON), '-I', '-B', '-c', 'from jsonschema import Draft202012Validator; import importlib.metadata as m; print(m.version("jsonschema")); print(Draft202012Validator.__name__)'], 30)
    driver = base64.b64decode(INPUT['driver_base64'], validate=True)
    assert pin(driver) == INPUT['driver']
    original = (BASE/'run_original_five.py').read_bytes()
    old_line = b"OUT = BASE / 'original-five-steps-v1'"
    new_line = b"OUT = BASE / 'original-five-steps-v2'"
    assert original.count(old_line) == 1 and driver == original.replace(old_line,new_line)
    with (BASE/'run_original_five_v2.py').open('xb') as stream:
        stream.write(driver)
    report['next_driver'] = {'path': str(BASE/'run_original_five_v2.py'), **pin(driver)}
    report['source_after'] = check_source()
    report['old_failure_after'] = check_old()
    assert report['source_before'] == report['source_after']
    assert report['old_failure_before'] == report['old_failure_after']
    report.update(passed=True, all_source_bytes_unchanged=True, old_failure_all_recorded_bytes_unchanged=True,
                  only_original_explicit_host_dependencies_installed=True, actual_before=before, actual_after=after)
except BaseException:
    report['error'] = traceback.format_exc()
    raise
finally:
    report['elapsed_ns'] = time.monotonic_ns()-started
    save('report.json', report)
    print(json.dumps({k:v for k,v in report.items() if k not in ('calls','actual_before','actual_after','old_failure_before','old_failure_after','downloaded_distributions')},sort_keys=True),flush=True)
