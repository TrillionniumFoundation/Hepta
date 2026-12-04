"""Create one exact D30 reference through configured gh; execute no native product."""
import base64
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import time
import traceback
import zlib

BASE = Path('/home/alex/HeptaRuntimeTasks/hia-d30-cold-private-dictionary-source-a0c846c577cc-v1')
REFERENCE = BASE / 'reference'
OUT = BASE / 'prepare-evidence-v2'
HEAD = 'cebadcf62caa95c50ba989751963c5edc82b42de'
TREE = 'a9d166a94f1398bee7841a74c4b65b53fece69af'
BRANCH = 'codex/hia-unified-native-delivery-d30-20261204-a0c846c577cc'
INVENTORY_GIT = 'e718acb63274bb4f5a16eddfcdcb3b7fd41a101c'
INVENTORY_BYTES = 1503979
OWNER_GIT = '6f600ab75894859b9840c0311cc8891a67b6c53a'
FIELDS = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}
def save(name, value, compressed=False):
    raw = value if isinstance(value, bytes) else (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
    decoded = pin(raw)
    if compressed:
        raw = gzip.compress(raw, mtime=0)
    target = OUT / name
    with target.open('xb') as stream:
        assert stream.write(raw) == len(raw)
    assert target.read_bytes() == raw
    return {'path': str(target), 'stored': pin(raw), 'decoded': decoded}
def stamp(info):
    return {name: str(getattr(info, name)) for name in FIELDS}
def resource_snapshot():
    result = {'time_ns': time.time_ns(), 'monotonic_ns': time.monotonic_ns(),
              'python': sys.version, 'executable': sys.executable,
              'cpu_count': os.cpu_count(), 'storage': shutil.disk_usage(BASE)._asdict()}
    for name in ('sys/kernel/random/boot_id', 'pressure/cpu', 'pressure/io', 'pressure/memory', 'meminfo', 'loadavg'):
        result[name] = (Path('/proc') / name).read_text()
    return result
def capture(inventory):
    records = []
    for row in inventory:
        path = REFERENCE / row['path']
        assert path.resolve(strict=True) == path
        first = path.lstat()
        assert stat.S_ISREG(first.st_mode) and first.st_nlink == 1
        assert stat.S_IMODE(first.st_mode) == (0o755 if row['mode'] == '100755' else 0o644)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        sha = hashlib.sha256()
        git = hashlib.sha1(b'blob ' + str(row['bytes']).encode() + b'\0')
        count = 0
        try:
            assert stamp(os.fstat(fd)) == stamp(first)
            while True:
                data = os.read(fd, 1024 * 1024)
                if not data:
                    break
                count += len(data)
                sha.update(data)
                git.update(data)
            assert stamp(os.fstat(fd)) == stamp(first)
        finally:
            os.close(fd)
        assert stamp(path.lstat()) == stamp(first)
        assert count == row['bytes'] and git.hexdigest() == row['git_blob'], row['path']
        records.append({'path': row['path'], 'mode': row['mode'], 'bytes': count,
                        'sha256': sha.hexdigest(), 'git_blob': git.hexdigest(), 'stamp': stamp(first)})
    return records
def main():
    assert BASE.resolve(strict=True) == BASE and (BASE / 'request').is_dir()
    assert not REFERENCE.exists() and not REFERENCE.is_symlink()
    OUT.mkdir(mode=0o700, exist_ok=False)
    os.umask(0o022)
    report = {'schema': 'hepta.d30.private-dictionary.clean-reference-preparation.v1',
              'status': 'NOT_COMPLETE', 'native_executed': False,
              'head': HEAD, 'tree': TREE, 'reference': str(REFERENCE),
              'source_clone_only': True, 'old_source_modified': False,
              'credential_files_read_or_copied': False, 'workflow_dispatched': False}
    started = time.monotonic_ns()
    try:
        report['resource_before'] = save('resource-before.json', resource_snapshot())
        script_raw = Path(__file__).read_bytes()
        report['script'] = save('prepare_clean_d30.py', script_raw)
        carrier_raw = (BASE / 'request/inventory-carrier.json').read_bytes()
        carrier = json.loads(carrier_raw)
        assert set(carrier) == {'schema', 'decoded', 'compressed', 'base64'}
        assert carrier['schema'] == 'hepta.d30.clean-reference-inventory-carrier.v1'
        packed = base64.b64decode(carrier['base64'], validate=True)
        assert pin(packed) == carrier['compressed']
        decoder = zlib.decompressobj(31)
        raw = decoder.decompress(packed, INVENTORY_BYTES + 1)
        assert decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
        assert pin(raw) == carrier['decoded'] and len(raw) == INVENTORY_BYTES
        assert pin(raw)['git_blob'] == INVENTORY_GIT
        inventory = json.loads(raw)
        assert len(inventory) == 8603 and sum(row['bytes'] for row in inventory) == 563979288
        assert len({row['path'] for row in inventory}) == 8603
        assert all(row['mode'] in ('100644', '100755') and not row['path'].startswith('/')
                   and all(part not in ('', '.', '..', '.git') for part in row['path'].split('/')) for row in inventory)
        report['inventory'] = save('baseline-inventory.json.gz', raw, True)
        owner_path = BASE / 'request/process_owner.py'
        owner_raw = owner_path.read_bytes()
        assert pin(owner_raw)['git_blob'] == OWNER_GIT
        spec = importlib.util.spec_from_file_location('exact_source_checkout_owner', owner_path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        assert owner_path.read_bytes() == owner_raw
        report['owner_source'] = save('process_owner.py', owner_raw)
        env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GIT_OPTIONAL_LOCKS='0', PYTHONDONTWRITEBYTECODE='1')
        version = subprocess.run(['/usr/bin/gh', '--version'], stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=10)
        report['gh_version'] = save('gh-version.stdout', version.stdout)
        report['gh_version_stderr'] = save('gh-version.stderr', version.stderr)
        assert version.returncode == 0
        help_result = subprocess.run(['/usr/bin/gh', 'repo', 'clone', '--help'], stdin=subprocess.DEVNULL,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=10)
        report['gh_clone_help'] = save('gh-clone-help.stdout', help_result.stdout)
        report['gh_clone_help_stderr'] = save('gh-clone-help.stderr', help_result.stderr)
        assert help_result.returncode == 0 and b'gitflags' in help_result.stdout
        command = ['/usr/bin/gh', 'repo', 'clone', 'TrillionniumFoundation/Hepta', str(REFERENCE), '--',
                   '--depth=1', '--single-branch', '--no-tags', '--branch', BRANCH]
        report['argv'] = command
        report['clone_data_budget_seconds'] = 180
        report['clone_cleanup_seconds'] = 3
        result = module.run_owned(command, cwd=str(BASE), env=env,
                                  stdout_path=OUT / 'clone.stdout', stderr_path=OUT / 'clone.stderr',
                                  receipt_path=OUT / 'clone.owner.json', qualification_seconds=180, cleanup_seconds=3)
        report['clone'] = result
        assert result['status'] == 'OWNED_PROCESS_COMPLETED' and result['returncode'] == 0 and not result['timed_out']
        cleanup = result['cleanup']
        assert cleanup['complete'] and cleanup['observed_echild'] and cleanup['leader_reaped']
        assert not cleanup['deadline_exceeded'] and not cleanup['remaining_direct_children'] and not cleanup['errors']
        assert cleanup['elapsed_ns'] <= 3000000000
        def git(*args):
            return subprocess.check_output(['/usr/bin/git', '-C', str(REFERENCE), *args], env=env, timeout=30)
        assert git('rev-parse', 'HEAD').decode().strip() == HEAD
        assert git('rev-parse', 'HEAD^{tree}').decode().strip() == TREE
        assert git('status', '--porcelain', '--untracked-files=all') == b''
        git_rows = []
        for record in git('ls-tree', '-rz', '--full-tree', 'HEAD').split(b'\0'):
            if not record:
                continue
            header, path = record.split(b'\t', 1)
            mode, kind, oid = header.decode().split()
            assert kind == 'blob'
            git_rows.append({'path': path.decode(), 'mode': mode, 'git_blob': oid})
        expected_git_rows = [{key: row[key] for key in ('path', 'mode', 'git_blob')} for row in inventory]
        assert sorted(git_rows, key=lambda row: row['path']) == expected_git_rows
        first = capture(inventory)
        report['complete_source_first'] = save('complete-source-first.json.gz', first, True)
        second = capture(inventory)
        report['complete_source_second'] = save('complete-source-second.json.gz', second, True)
        assert second == first
        assert git('rev-parse', 'HEAD').decode().strip() == HEAD
        assert git('rev-parse', 'HEAD^{tree}').decode().strip() == TREE
        assert git('status', '--porcelain', '--untracked-files=all') == b''
        report.update(status='PASS_CLEAN_D30_REFERENCE_DATA_ONLY', source_count=len(first),
                      source_bytes=sum(row['bytes'] for row in first), full_content_modes_and_nine_attributes_unchanged=True)
    except BaseException:
        report['error'] = traceback.format_exc()
        raise
    finally:
        report['resource_after'] = save('resource-after.json', resource_snapshot())
        report['elapsed_ns'] = time.monotonic_ns() - started
        saved = save('report.json', report)
        print(json.dumps({'status': report['status'], 'report': saved,
                          'source_count': report.get('source_count'), 'native_executed': False}, sort_keys=True), flush=True)
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
