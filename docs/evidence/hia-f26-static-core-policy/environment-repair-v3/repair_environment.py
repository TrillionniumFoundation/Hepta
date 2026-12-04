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
OUT = BASE / 'environment-repair-jsonschema-v3'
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

WHEEL_SOURCE = '"""Resume exact original CI wheels into an owned wheelhouse; execute no wheel."""\nimport hashlib\nimport json\nimport os\nfrom pathlib import Path\nimport shutil\nimport stat\nimport subprocess\nimport time\nimport traceback\nimport urllib.parse\nimport urllib.request\n\nBASE = Path(\'/home/qian-qi/HeptaRuntimeTasks/hia-f26-core-package-a0c846c577cc-v1\')\nOUT = BASE / \'environment-repair-jsonschema-v3\'\nWHEELS = OUT / \'wheelhouse\'\nSEED = Path(\'/var/tmp/pip-unpack-ttld78gr\')\nEXPECTED = (\n (\'setuptools\',\'78.1.1\',\'setuptools-78.1.1-py3-none-any.whl\'),\n (\'wheel\',\'0.46.3\',\'wheel-0.46.3-py3-none-any.whl\'),\n (\'z3-solver\',\'4.15.4.0\',\'z3_solver-4.15.4.0-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl\'),\n (\'jsonschema\',\'4.26.0\',\'jsonschema-4.26.0-py3-none-any.whl\'),\n)\nFIELDS = (\'st_dev\',\'st_ino\',\'st_mode\',\'st_uid\',\'st_gid\',\'st_nlink\',\'st_size\',\'st_mtime_ns\',\'st_ctime_ns\')\n\ndef pin(path):\n    h=hashlib.sha256();n=0\n    with path.open(\'rb\') as stream:\n        while raw:=stream.read(1<<20): h.update(raw);n+=len(raw)\n    return {\'bytes\':n,\'sha256\':h.hexdigest()}\n\ndef stamp(info): return {key:getattr(info,key) for key in FIELDS}\n\nstarted=time.monotonic_ns();deadline=started+2400*10**9\nWHEELS.mkdir(mode=0o700)\nreport={\'schema\':\'hepta.f26-original-ci-verified-wheelhouse.v1\',\'passed\':False,\'wheels\':[],\n        \'native_product_execution\':False,\'original_fixed_versions_changed\':False,\n        \'old_partial_files_modified\':False,\'qualification_budget_changed\':False}\ntry:\n    previous=json.loads((BASE/\'environment-repair-jsonschema-v2/report.json\').read_bytes())\n    assert previous[\'passed\'] is False and \'timed out after 600 seconds\' in previous[\'error\']\n    report[\'prior_setup_report\']=pin(BASE/\'environment-repair-jsonschema-v2/report.json\')\n    assert SEED.resolve()==SEED and stat.S_ISDIR(SEED.lstat().st_mode)\n    assert SEED.lstat().st_uid==os.geteuid() and stat.S_IMODE(SEED.lstat().st_mode)==0o700\n    version=subprocess.run([\'/usr/bin/curl\',\'--version\'],capture_output=True,timeout=10,check=True)\n    (OUT/\'curl-version.stdout\').write_bytes(version.stdout)\n    (OUT/\'curl-version.stderr\').write_bytes(version.stderr)\n    report[\'curl_version\']=version.stdout.decode()\n    for name,version,filename in EXPECTED:\n        metadata_url=f\'https://pypi.org/pypi/{name}/{version}/json\'\n        with urllib.request.urlopen(metadata_url,timeout=30) as response:\n            assert response.status==200\n            metadata=response.read(2*1024*1024+1)\n            assert len(metadata)<=2*1024*1024\n        metadata_path=OUT/(name+\'.pypi.json\')\n        with metadata_path.open(\'xb\') as stream: stream.write(metadata)\n        doc=json.loads(metadata)\n        assert doc[\'info\'][\'version\']==version and doc[\'info\'][\'name\'].lower().replace(\'_\',\'-\')==name\n        entries=[row for row in doc[\'urls\'] if row[\'filename\']==filename]\n        assert len(entries)==1\n        artifact=entries[0];url=artifact[\'url\'];parsed=urllib.parse.urlsplit(url)\n        assert parsed.scheme==\'https\' and parsed.hostname==\'files.pythonhosted.org\'\n        assert not parsed.username and not parsed.password and parsed.path.endswith(\'/\'+filename)\n        assert artifact[\'packagetype\']==\'bdist_wheel\' and 0<artifact[\'size\']<=50*1024*1024\n        expected_hash=artifact[\'digests\'][\'sha256\']\n        assert len(expected_hash)==64 and all(c in \'0123456789abcdef\' for c in expected_hash)\n        partial=WHEELS/(filename+\'.part\');target=WHEELS/filename;source=SEED/filename\n        row={\'name\':name,\'version\':version,\'filename\':filename,\'metadata_url\':metadata_url,\n             \'metadata\':pin(metadata_path),\'download_url\':url,\'expected_bytes\':artifact[\'size\'],\n             \'expected_sha256\':expected_hash,\'seed_bytes\':0}\n        with partial.open(\'xb\') as output:\n            if source.exists():\n                descriptor=os.open(source,os.O_RDONLY|os.O_NOFOLLOW)\n                try:\n                    before=os.fstat(descriptor)\n                    assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid==os.geteuid()\n                    assert before.st_size<=artifact[\'size\']\n                    with os.fdopen(os.dup(descriptor),\'rb\') as stream: shutil.copyfileobj(stream,output,1<<20)\n                    assert stamp(before)==stamp(os.fstat(descriptor))==stamp(source.lstat())\n                    row.update(seed_bytes=before.st_size,seed_path=str(source),seed_stamp=stamp(before))\n                finally: os.close(descriptor)\n        row[\'copied_seed\']=pin(partial)\n        assert row[\'copied_seed\'][\'bytes\']==row[\'seed_bytes\']\n        if row[\'seed_bytes\']<artifact[\'size\']:\n            remaining=max(1,(deadline-time.monotonic_ns())//10**9)\n            assert remaining>0\n            argv=[\'/usr/bin/curl\',\'--fail\',\'--location\',\'--proto\',\'=https\',\'--proto-redir\',\'=https\',\n                  \'--retry\',\'3\',\'--retry-delay\',\'2\',\'--connect-timeout\',\'30\',\'--max-time\',str(remaining),\n                  \'--silent\',\'--show-error\',\'--continue-at\',\'-\',\'--output\',str(partial),\n                  \'--write-out\',\'%{http_code} %{url_effective} %{size_download} %{time_total}\\n\',url]\n            call_started=time.monotonic_ns()\n            with (OUT/(name+\'.curl.stdout\')).open(\'xb\') as stdout, (OUT/(name+\'.curl.stderr\')).open(\'xb\') as stderr:\n                child=subprocess.run(argv,stdout=stdout,stderr=stderr,timeout=remaining+3,check=False)\n            row[\'download\']={\'argv\':argv,\'returncode\':child.returncode,\'elapsed_ns\':time.monotonic_ns()-call_started,\n                             \'stdout\':pin(OUT/(name+\'.curl.stdout\')),\'stderr\':pin(OUT/(name+\'.curl.stderr\'))}\n            assert child.returncode==0,row[\'download\']\n        actual=pin(partial)\n        assert actual=={\'bytes\':artifact[\'size\'],\'sha256\':expected_hash},(filename,actual,expected_hash)\n        assert not target.exists()\n        partial.rename(target)\n        row.update(path=str(target),actual=actual,whole_official_sha256_verified=True)\n        report[\'wheels\'].append(row)\n        (OUT/\'wheelhouse-progress.json\').write_text(json.dumps(report,sort_keys=True,indent=2)+\'\\n\')\n        print(json.dumps({\'package\':name,\'version\':version,\'bytes\':actual[\'bytes\'],\n                          \'sha256\':actual[\'sha256\'],\'seed_bytes\':row[\'seed_bytes\']},sort_keys=True),flush=True)\n    report[\'passed\']=True\nexcept BaseException:\n    report[\'error\']=traceback.format_exc()\n    raise\nfinally:\n    report[\'elapsed_ns\']=time.monotonic_ns()-started\n    (OUT/\'wheelhouse-report.json\').write_text(json.dumps(report,sort_keys=True,indent=2)+\'\\n\')\n'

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
    call('wheelhouse', [str(PYTHON), '-I', '-B', '-c', WHEEL_SOURCE], 2403)
    wheels = json.loads((OUT/'wheelhouse-report.json').read_bytes())
    assert wheels['passed'] is True and len(wheels['wheels']) == 4
    assert [(r['name'], r['version']) for r in wheels['wheels']] == [tuple(p.split('==')) for p in PACKAGES]
    report['verified_wheelhouse'] = pin((OUT/'wheelhouse-report.json').read_bytes())
    install_argv = [str(PYTHON), '-m', 'pip', 'install', *[r['path'] for r in wheels['wheels']], '--report', str(OUT/'pip-install-report.json'), '--log', str(OUT/'pip-debug.log')]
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
