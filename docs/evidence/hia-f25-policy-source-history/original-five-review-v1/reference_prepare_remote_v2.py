import base64, hashlib, json, os, subprocess, sys, time
from pathlib import Path

BASE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f23-core-package-a0c846c577cc-v2')
PRIOR = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f22-core-package-a0c846c577cc-v1/frozen-source')
ROOT = BASE / 'frozen-source'
HEAD = '9bc700ad066756e89f02071f6796804fd7fb21d9'
TREE = '3bec677c931562458f2351f4bb98c9ef02bd0c32'
OLD = '11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9'
env = {**os.environ, 'GIT_TERMINAL_PROMPT': '0', 'GIT_OPTIONAL_LOCKS': '0', 'GIT_NO_LAZY_FETCH': '1'}
request = json.loads(sys.stdin.buffer.read())
pack = base64.b64decode(request['pack_base64'], validate=True)
driver = request['driver'].encode()
assert hashlib.sha256(pack).hexdigest() == request['pack_sha256']
assert hashlib.sha256(driver).hexdigest() == request['driver_sha256']
assert pack.startswith(b'PACK') and hashlib.sha1(pack[:-20]).digest() == pack[-20:]

def git(root, *args, data=None, timeout=60):
    return subprocess.check_output(['/usr/bin/git', '-C', str(root), *args], env=env, input=data, timeout=timeout)

assert git(PRIOR, 'rev-parse', 'HEAD').decode().strip() == OLD
assert not git(PRIOR, 'status', '--porcelain').strip()
assert not BASE.exists()
BASE.mkdir(mode=0o700)
started = time.monotonic_ns()
(BASE / 'source-transfer.pack').write_bytes(pack)
pack_result = git(PRIOR, 'index-pack', '--strict', '--stdin', data=pack, timeout=60).decode().strip()
assert git(PRIOR, 'cat-file', '-t', HEAD).strip() == b'commit'
assert git(PRIOR, 'rev-parse', HEAD + '^{tree}').decode().strip() == TREE
assert git(PRIOR, 'rev-parse', HEAD + '^').decode().strip() == OLD
git(PRIOR, 'worktree', 'add', '--detach', str(ROOT), HEAD, timeout=120)
assert git(ROOT, 'rev-parse', 'HEAD').decode().strip() == HEAD
assert git(ROOT, 'rev-parse', 'HEAD^{tree}').decode().strip() == TREE
rows = []
for entry in git(ROOT, 'ls-tree', '-rz', '--full-tree', 'HEAD').split(b'\0'):
    if not entry:
        continue
    meta, name = entry.split(b'\t', 1)
    mode, kind, sha = meta.decode().split()
    assert kind == 'blob'
    path = name.decode()
    target = ROOT / path
    assert target.is_file() and not target.is_symlink()
    raw = target.read_bytes()
    assert hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == sha, path
    rows.append({'path': path, 'mode': mode, 'git_blob': sha, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()})
assert len(rows) == 8599 and sum(row['bytes'] for row in rows) == 563683947
assert not git(ROOT, 'status', '--porcelain').strip()
assert not git(PRIOR, 'status', '--porcelain').strip()
assert git(PRIOR, 'rev-parse', 'HEAD').decode().strip() == OLD
venv = BASE / 'package-venv-v1'
subprocess.run(['/usr/bin/python3', '-m', 'venv', '--without-pip', str(venv)], env=env, check=True, timeout=60)
python_identity = subprocess.check_output([str(venv / 'bin/python'), '-I', '-c', 'import json,sys;print(json.dumps({"version":sys.version,"executable":sys.executable,"base_executable":sys._base_executable,"prefix":sys.prefix,"base_prefix":sys.base_prefix}))'], env=env, timeout=10)
assert Path('/usr/bin/clang-20').is_file()
(BASE / 'python-environment.json').write_bytes(python_identity)
inventory = (json.dumps(rows, sort_keys=True, indent=2) + '\n').encode()
(BASE / 'source-before.json').write_bytes(inventory)
(BASE / 'run_original_five.py').write_bytes(driver)
report = {'schema': 'hepta.hia.f23.original-package-prepare.v2', 'head': HEAD, 'tree': TREE, 'worktree': str(ROOT), 'source_files': len(rows), 'source_bytes': sum(row['bytes'] for row in rows), 'all_git_blobs_verified': True, 'prior_f22_head_unchanged_and_clean': True, 'source_inventory_bytes': len(inventory), 'source_inventory_sha256': hashlib.sha256(inventory).hexdigest(), 'driver_sha256': request['driver_sha256'], 'pack_sha256': request['pack_sha256'], 'pack_bytes': len(pack), 'strict_git_pack_result': pack_result, 'original_commit_byte_identity': True, 'elapsed_ns': time.monotonic_ns() - started, 'native_commands_started': False, 'prior_network_prepare_failure_preserved': True}
(BASE / 'prepare-result.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
print(json.dumps(report, sort_keys=True), flush=True)
