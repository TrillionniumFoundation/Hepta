"""Source-only bounded diagnostic controller; no product/native gate is rerun."""
from __future__ import annotations
import base64
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

BASE = Path('/home/alex/HeptaRuntimeTasks/hia-source49-reference-v4-profile-a0c846c577cc-v1')
SOURCE = Path('/home/alex/HeptaRuntimeTasks/hia-source49-reference-v4-controls-a0c846c577cc-v1/source')
PYTHON = Path('/home/alex/HeptaRuntimeTasks/hia-f29-core-source-integration-fix-a0c846c577cc-v1/original393-venv-v1/venv/bin/python')
INPUT_SHA = 'a66dcf537af6fc3c485de927d2698ae3c5b54c6f1a435adbcff61cfc1acf365d'
OWNER_GIT = '6f600ab75894859b9840c0311cc8891a67b6c53a'
CHILD_GIT = '35dd4ff2637060c9f3907e1fed50860e5430ab48'
PYTHON_SHA = '52e0a13e60a981d8c4b6478be2ba5176f69da07948a056bf49cf6f077e30cb41'
FIELDS = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
          'st_size', 'st_mtime_ns', 'st_ctime_ns')
EVIDENCE = BASE / 'evidence'


def need(value, message):
    if not value:
        raise ValueError(message)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def attrs(value):
    return {name: str(getattr(value, name)) for name in FIELDS}


def stable_read(path, maximum=None):
    need(path.resolve(strict=True) == path, 'unexpected source link: ' + str(path))
    before = path.lstat()
    need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1, 'not a private regular input')
    need(maximum is None or before.st_size <= maximum, 'bounded input is oversized')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        need(attrs(before) == attrs(os.fstat(fd)), 'input identity changed before open')
        digest, git = hashlib.sha256(), hashlib.sha1(b'blob ' + str(before.st_size).encode() + b'\0')
        size = 0
        while True:
            block = os.read(fd, 1 << 20)
            if not block:
                break
            digest.update(block); git.update(block); size += len(block)
        need(size == before.st_size and attrs(before) == attrs(os.fstat(fd)), 'input changed while reading')
    finally:
        os.close(fd)
    need(attrs(before) == attrs(path.lstat()), 'input changed after reading')
    return {'bytes': size, 'sha256': digest.hexdigest(), 'git_blob': git.hexdigest()}, attrs(before)


def save(name, value, compressed=False):
    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
    stored = gzip.compress(raw, mtime=0) if compressed else raw
    path = EVIDENCE / name
    with path.open('xb') as stream:
        need(stream.write(stored) == len(stored), 'short diagnostic evidence write')
    need(path.read_bytes() == stored, 'diagnostic evidence changed after write')
    return {'decoded': pin(raw), 'stored': pin(stored), 'path': name}


def git_state():
    environment = {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C.UTF-8',
                   'GIT_OPTIONAL_LOCKS': '0', 'GIT_CONFIG_NOSYSTEM': '1'}
    def run(*arguments):
        p = subprocess.run(['git', '--no-optional-locks', '-C', str(SOURCE), *arguments],
                           env=environment, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=10, check=False)
        need(p.returncode == 0 and not p.stderr, 'read-only Git observation failed')
        return p.stdout
    return {'head': run('rev-parse', 'HEAD').decode().strip(),
            'tree': run('rev-parse', 'HEAD^{tree}').decode().strip(),
            'status': run('status', '--porcelain=v1', '--untracked-files=no').decode(),
            'tracked': run('ls-files', '-z').decode().split('\0')[:-1]}


def content_tree(rows):
    root = {}
    for row in rows:
        node = root
        parts = row['path'].split('/')
        need(not any(part in ('', '.', '..', '.git') for part in parts), 'invalid source path')
        for part in parts[:-1]:
            node = node.setdefault(part, {})
            need(type(node) is dict, 'source tree path collision')
        need(parts[-1] not in node, 'duplicate source file')
        node[parts[-1]] = row['mode'], row['pin']['git_blob']
    def visit(node):
        entries = []
        for name, value in node.items():
            directory = type(value) is dict
            mode, digest = ('40000', visit(value)) if directory else value
            entries.append((name.encode() + (b'/' if directory else b''),
                            mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(digest)))
        raw = b''.join(value for _, value in sorted(entries))
        return hashlib.sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return visit(root)


def snapshot(inventory):
    rows = []
    for expected in inventory:
        path = SOURCE / expected['path']
        actual, stamp = stable_read(path)
        need(actual['bytes'] == expected['bytes'] and actual['git_blob'] == expected['git_blob'],
             'full frozen source differs: ' + expected['path'])
        executable = bool(int(stamp['st_mode']) & 0o111)
        need(executable == (expected['mode'] == '100755'), 'source executable bit differs')
        rows.append({'path': expected['path'], 'mode': expected['mode'],
                     'pin': actual, 'stamp': stamp})
    return rows


def main():
    started = time.monotonic_ns()
    need(BASE.is_dir() and not EVIDENCE.exists(), 'new private diagnostic output required')
    EVIDENCE.mkdir(mode=0o700)
    report = {'schema': 'hepta.reference-dispatch.slot-vm-profile.owner.v4', 'status': 'NOT_COMPLETE',
              'scope': 'source-only diagnostic; unchanged complete eight-case objects',
              'original49_qualified': False, 'native_qualification': False,
              'qualification_seconds': 60, 'cleanup_seconds': 3, 'outer_seconds': 180,
              'original49_shared_seconds_unchanged': 1800, 'original49_cases_unchanged': 7574,
              'specialized_worker43_or_dynamic_write_alias_experiments': False}
    before = None
    python_pin = python_stamp = None
    diagnostic_before = None
    try:
        diagnostic_before = {name: stable_read(BASE / name) for name in
                             ('profile_controller.py', 'profile_child.py', 'inputs.base64')}
        need(diagnostic_before['profile_child.py'][0]['git_blob'] == CHILD_GIT,
             'profile child source differs from the reviewed source')
        encoded = (BASE / 'inputs.base64').read_bytes()
        need(encoded.endswith(b'\n') and b'\n' not in encoded[:-1], 'noncanonical complete carrier')
        packed = base64.b64decode(encoded[:-1], validate=True)
        need(hashlib.sha256(packed).hexdigest() == INPUT_SHA, 'full input payload differs')
        with (BASE / 'inputs.json.gz').open('xb') as stream:
            need(stream.write(packed) == len(packed), 'short owned payload write')
        inputs = json.loads(gzip.decompress(packed))
        need(inputs['schema'] == 'hepta.f30.slot-vm-profile.inputs.v1'
             and len(inputs['source_files']) == 8603, 'whole source inventory differs')
        source_root_before = attrs(SOURCE.lstat())
        state_before = git_state()
        expected_git = inputs['expected_reference_git']
        need(state_before['head'] == expected_git['head'] and state_before['tree'] == expected_git['tree'],
             'existing reference HEAD/index does not match its retained source provenance')
        need(sorted(state_before['tracked']) == sorted(row['path'] for row in inputs['source_files']),
             'complete tracked source domain differs')
        need(state_before['status'] == ''.join(' M ' + name + '\n' for name in expected_git['dirty_paths']),
             'existing two-path source delta differs')
        before = snapshot(inputs['source_files'])
        need(content_tree(before) == inputs['source_tree'], 'physical complete D30 plus reviewed reference-dispatch tree differs')
        report['source_before'] = save('source-before.json.gz', before, True)
        report['reference_git_before'] = save('reference-git-before.json', state_before)
        report['source_root_before'] = source_root_before
        report['diagnostic_inputs_before'] = diagnostic_before
        freeze = base64.b64decode(inputs['qualification_freeze_base64'], validate=True)
        need(pin(freeze) == inputs['qualification_freeze_pin'], 'original 130-file freeze differs')
        freeze_rows = json.loads(freeze)['files']
        by_name = {row['path']: row for row in before}
        need(len(freeze_rows) == 130 and all(
             {key: by_name[name]['pin'][key] for key in ('bytes', 'sha256')} == value
             for name, value in freeze_rows.items()), 'original 130 source authority differs')
        with (EVIDENCE / 'qualification-source-freeze.json').open('xb') as stream:
            need(stream.write(freeze) == len(freeze), 'short original source-freeze write')
        python_pin, python_stamp = stable_read(PYTHON.resolve(strict=True))
        need(python_pin['sha256'] == PYTHON_SHA, 'existing private diagnostic interpreter differs')
        report['python_before'] = {'path': str(PYTHON), 'resolved': str(PYTHON.resolve()),
                                   'pin': python_pin, 'stamp': python_stamp}
        owner_path = SOURCE / 'tools/hia_selfhost_process_owner.py'
        owner_pin, owner_stamp = stable_read(owner_path)
        need(owner_pin['git_blob'] == OWNER_GIT, 'original 60+3 owner implementation differs')
        specification = importlib.util.spec_from_file_location('fixed_diagnostic_owner', owner_path)
        owner = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(owner)
        command = [str(PYTHON), '-I', '-B', str(BASE / 'profile_child.py')]
        environment = {'PATH': str(PYTHON.parent) + ':/usr/bin:/bin',
                       'LC_ALL': 'C.UTF-8', 'LANG': 'C.UTF-8'}
        report['command'] = command
        report['environment'] = environment
        report['actual_owner'] = owner.run_owned(command, cwd=str(SOURCE), env=environment,
                    stdout_path=EVIDENCE / 'child.stdout', stderr_path=EVIDENCE / 'child.stderr',
                    receipt_path=EVIDENCE / 'owner.json', qualification_seconds=60, cleanup_seconds=3)
        actual = report['actual_owner']
        need(actual['status'] == 'OWNED_PROCESS_COMPLETED' and actual['returncode'] == 0
             and actual['cleanup']['complete'] is True and actual['cleanup']['observed_echild'] is True
             and actual['cleanup']['remaining_direct_children'] == [], 'diagnostic owner did not close')
        diagnostic = json.loads((EVIDENCE / 'observation/diagnostic-result.json').read_bytes())
        need(diagnostic['status'] == 'DIAGNOSTIC_COMPLETED' and diagnostic['original49_qualified'] is False,
             'diagnostic terminal changed its scope')
        report['diagnostic'] = diagnostic
        report['status'] = 'SOURCE_DIAGNOSTIC_COMPLETED'
    except BaseException as error:
        report['error'] = {'type': type(error).__name__, 'message': str(error)}
        report['status'] = 'DIAGNOSTIC_HOLD'
    finally:
        if before is not None:
            try:
                after = snapshot(inputs['source_files'])
                report['source_after'] = save('source-after.json.gz', after, True)
                state_after = git_state()
                report['reference_git_after'] = save('reference-git-after.json', state_after)
                report['source_root_after'] = attrs(SOURCE.lstat())
                need(before == after and source_root_before == report['source_root_after']
                     and state_before == state_after, 'original full source or metadata changed')
                if python_pin is not None:
                    need(stable_read(PYTHON.resolve(strict=True)) == (python_pin, python_stamp),
                         'diagnostic interpreter changed')
                diagnostic_after = {name: stable_read(BASE / name) for name in diagnostic_before}
                report['diagnostic_inputs_after'] = diagnostic_after
                need(diagnostic_before == diagnostic_after, 'diagnostic input changed')
                report['full_source_bytes_and_nine_fields_unchanged'] = True
            except BaseException as error:
                report['source_terminal_error'] = {'type': type(error).__name__, 'message': str(error)}
                report['status'] = 'DIAGNOSTIC_HOLD'
        report['elapsed_ns'] = str(time.monotonic_ns() - started)
        save('controller-report.json', report)
        print(json.dumps({'status': report['status'], 'elapsed_ns': report['elapsed_ns'],
                          'original49_qualified': False}, sort_keys=True), flush=True)
    return 0 if report['status'] == 'SOURCE_DIAGNOSTIC_COMPLETED' else 1


if __name__ == '__main__':
    raise SystemExit(main())

