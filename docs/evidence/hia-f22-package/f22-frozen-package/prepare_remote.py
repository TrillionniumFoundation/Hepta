import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

base = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f22-core-package-a0c846c577cc-v1')
prior = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f21-core-package-a0c846c577cc-v1/frozen-source')
root = base / 'frozen-source'
head = '11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9'
tree = '59f4552d0794d6c2a206624d8858bc62b90de410'
driver = sys.stdin.buffer.read()
assert len(driver) == 34290 and hashlib.sha256(driver).hexdigest() == '3978576385b0ec8f86fd940d6395660eef82514af996136870a90ec61175ae19'
env = {**os.environ, 'GIT_TERMINAL_PROMPT': '0', 'GIT_OPTIONAL_LOCKS': '0'}
def git(directory, *args, timeout=30):
    return subprocess.check_output(['/usr/bin/git', '-C', str(directory), *args], env=env, timeout=timeout)
assert git(prior, 'rev-parse', 'HEAD').decode().strip() == '398a5507e1b141028d8df4c5348bc968c4817dc9'
assert not git(prior, 'status', '--porcelain').strip()
assert not base.exists()
started = time.monotonic_ns()
base.mkdir(mode=0o700)
git(prior, 'fetch', '--no-tags', '--depth=1', 'https://github.com/TrillionniumFoundation/Hepta.git', 'refs/heads/codex/hia-unified-native-source-u22-20261204-a0c846c577cc', timeout=180)
assert git(prior, 'rev-parse', 'FETCH_HEAD').decode().strip() == head
git(prior, 'worktree', 'add', '--detach', str(root), head, timeout=120)
assert git(root, 'rev-parse', 'HEAD').decode().strip() == head
assert git(root, 'rev-parse', 'HEAD^{tree}').decode().strip() == tree
rows = []
for entry in git(root, 'ls-tree', '-rz', '--full-tree', 'HEAD').split(b'\0'):
    if not entry:
        continue
    meta, name = entry.split(b'\t', 1)
    mode, kind, sha = meta.decode().split()
    assert kind == 'blob'
    path = name.decode()
    target = root / path
    assert target.is_file() and not target.is_symlink()
    raw = target.read_bytes()
    actual = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    assert actual == sha, path
    rows.append({'path': path, 'mode': mode, 'git_blob': sha, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()})
assert len(rows) == 8597 and sum(row['bytes'] for row in rows) == 563607201
assert not git(root, 'status', '--porcelain').strip()
assert not git(prior, 'status', '--porcelain').strip()
assert git(prior, 'rev-parse', 'HEAD').decode().strip() == '398a5507e1b141028d8df4c5348bc968c4817dc9'
inventory = (json.dumps(rows, sort_keys=True, indent=2) + '\n').encode()
(base / 'source-before.json').write_bytes(inventory)
(base / 'run_original_five.py').write_bytes(driver)
report = {'schema': 'hepta.hia.f22.original-package-prepare.v1', 'head': head, 'tree': tree, 'worktree': str(root), 'source_files': len(rows), 'source_bytes': sum(row['bytes'] for row in rows), 'all_git_blobs_verified': True, 'prior_f21_head_unchanged_and_clean': True, 'source_inventory_bytes': len(inventory), 'source_inventory_sha256': hashlib.sha256(inventory).hexdigest(), 'driver_sha256': hashlib.sha256(driver).hexdigest(), 'elapsed_ns': time.monotonic_ns() - started, 'native_commands_started': False}
(base / 'prepare-result.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
print(json.dumps(report, sort_keys=True), flush=True)
