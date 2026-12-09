#!/usr/bin/env python3
"""Read fixed failed evidence and both PATH selections; never run a product."""
from pathlib import Path
import argparse
import hashlib
import io
import json
import os
import shutil
import stat
import sys
import tarfile
import time

BASE = Path('/home/qian-qi/hia-audit-96e358051fdd-runtime-campaign')
SOURCE = BASE / 'runtime-current-v6-warm-rust42-v1'
OUT = BASE / 'runtime-current-v6-warm-rust42-failure-evidence-v1'
PYTHON = BASE / 'python31214-v3/install/bin/python3.12'
RESULT_PIN = (92752, 'c9789261f7d374296515b9903107a253abf27cf18d9c947baacf90193d8263ff')
PREFLIGHT = BASE / 'runtime-mcp-typed-v3-contract-input-preflight-v4/RESULT.json'
PREFLIGHT_PIN = (49952, 'a71e2f6454f92663cdca01eeefc87cac513fae0cb2a76ed8537b0ce56546a11a')
OWNER = BASE / 'run-current-v6-warm-rust42-v1.py'
OWNER_PIN = (85378, '8bedd227839be70de8bbce636066a7a3ae50078860aa7051ba185a02b611f962')
BUDGET = 180
MAX_TOTAL_LOG_BYTES = 16 * 1024 * 1024


def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def physical(value):
    return [value.st_dev, value.st_ino, value.st_mode, value.st_uid, value.st_gid,
            value.st_nlink, value.st_size, value.st_mtime_ns, value.st_ctime_ns]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--self-sha256', required=True)
    args = ap.parse_args()
    started = time.monotonic()
    deadline = started + BUDGET
    inputs = {}

    def check_time():
        if time.monotonic() >= deadline:
            raise TimeoutError('fixed data evidence budget expired')

    def read(path, expected=None, *, retain=True, maximum=64 * 1024 * 1024):
        check_time()
        path = Path(path)
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            before = os.fstat(descriptor)
            if not stat.S_ISREG(before.st_mode) or before.st_size > maximum:
                raise ValueError('not a bounded regular evidence file: ' + str(path))
            pieces, digest, size = [], hashlib.sha256(), 0
            while True:
                check_time()
                chunk = os.read(descriptor, 262144)
                if not chunk:
                    break
                size += len(chunk)
                if size > maximum:
                    raise ValueError('evidence grew beyond fixed capacity')
                digest.update(chunk)
                if retain:
                    pieces.append(chunk)
            after = os.fstat(descriptor)
            if physical(before) != physical(after) or physical(os.lstat(path)) != physical(after):
                raise ValueError('evidence changed while completely reading: ' + str(path))
        finally:
            os.close(descriptor)
        record = {'bytes': size, 'sha256': digest.hexdigest(), 'physical': physical(after)}
        if expected is not None and (size, digest.hexdigest()) != tuple(expected):
            raise ValueError('fixed evidence pin differs: ' + str(path))
        inputs[str(path)] = record
        return b''.join(pieces) if retain else record

    def write(path, raw):
        check_time()
        with Path(path).open('xb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())

    if Path(sys.executable) != PYTHON:
        raise ValueError('not the previously pinned private Python')
    read(Path(__file__), (Path(__file__).stat().st_size, args.self_sha256))
    if OUT.exists() or OUT.is_symlink():
        raise ValueError('new evidence output already exists; do not overwrite')
    OUT.mkdir(mode=0o700)
    os.umask(0o077)
    report = {'schema': 'hepta.audit.rust42-failure-and-python-path-evidence.v1',
              'status': 'RUNNING', 'data_budget_seconds': BUDGET,
              'source_job': '1a25c6316c6-e37d-245bd',
              'Rust_products_executed': 0, 'cache_copied_or_modified': False,
              'private_install_or_venv_modified': False, 'process_children_started': 0,
              'source_failures_replaced': False}
    try:
        failed_raw = read(SOURCE / 'RESULT.json', RESULT_PIN)
        preflight_raw = read(PREFLIGHT, PREFLIGHT_PIN)
        owner_raw = read(OWNER, OWNER_PIN)
        failed, preflight = json.loads(failed_raw), json.loads(preflight_raw)
        if (failed['status'] != 'FAILED' or failed['modes'] != []
                or len(failed['commands']) != 13 or any(c['product_command'] for c in failed['commands'])
                or failed['tools_before'] != failed['tools_after']
                or failed['tools_before'] != preflight['tools_before']):
            raise ValueError('failed attempt scope or finite tool identities differ')
        members = {'original/RESULT.json': failed_raw, 'original/PREFLIGHT.json': preflight_raw,
                   'original/run-current-v6-warm-rust42-v1.py': owner_raw}
        log_rows = []
        total = 0
        for index, command in enumerate(failed['commands']):
            for stream_name in ('stdout', 'stderr'):
                row = command[stream_name]
                path = Path(row['path'])
                expected_name = f'{index:03d}-{command["label"]}.{stream_name}'
                if path != SOURCE / 'logs' / expected_name:
                    raise ValueError('log path is not the exact fixed owner label')
                total += row['bytes']
                if total > MAX_TOTAL_LOG_BYTES:
                    raise ValueError('failed log inventory exceeds fixed capacity')
                raw = read(path, (row['bytes'], row['sha256']), maximum=8 * 1024 * 1024)
                if inputs[str(path)]['physical'] != row['physical']:
                    raise ValueError('failed log physical identity differs')
                member = 'logs/' + expected_name
                members[member] = raw
                log_rows.append({'member': member, 'path': str(path), **inputs[str(path)]})
        python_expected = failed['tools_after'][str(PYTHON)]
        python_record = read(PYTHON, (python_expected['bytes'], python_expected['sha256']), retain=False)
        if python_record['physical'] != python_expected['physical']:
            raise ValueError('private Python physical identity differs from actual failed run')

        def observe_path(search_path):
            found = shutil.which('python3', path=search_path)
            if found is None:
                return {'PATH': search_path, 'found': None, 'samefile_private_python': False}
            path = Path(found)
            chain = []
            seen = set()
            for _ in range(16):
                key = str(path)
                if key in seen:
                    raise ValueError('Python alias cycle')
                seen.add(key)
                value = os.lstat(path)
                row = {'path': str(path), 'physical': physical(value)}
                if stat.S_ISLNK(value.st_mode):
                    target = os.readlink(path)
                    row['link_target'] = target
                    chain.append(row)
                    path = Path(target) if os.path.isabs(target) else path.parent / target
                    path = Path(os.path.abspath(path))
                else:
                    if not stat.S_ISREG(value.st_mode):
                        raise ValueError('Python PATH target is not ordinary ELF')
                    chain.append(row)
                    break
            else:
                raise ValueError('Python alias depth exceeds fixed bound')
            return {'PATH': search_path, 'found': found, 'symlink_chain': chain,
                    'resolved': str(Path(found).resolve(strict=True)),
                    'samefile_private_python': os.path.samefile(found, PYTHON)}

        failed_path = failed['environment']['selected_environment']['PATH']
        original_path = preflight['environment']['selected_environment']['PATH']
        if original_path.split(':')[0] != str(BASE / 'python31214-v3/venv/bin'):
            raise ValueError('historical venv PATH differs')
        first = {'failed_path': observe_path(failed_path), 'historical_venv_path': observe_path(original_path)}
        if (first['failed_path']['samefile_private_python'] is not False
                or first['historical_venv_path']['samefile_private_python'] is not True):
            raise ValueError('current alias observations do not explain the exact PATH failure')
        report['path_before'] = first
        report['private_python_complete_sha256'] = python_record
        report['six_tools_equal_to_historical_preflight'] = True
        report['failed_actual_method_executions'] = 0
        report['failed_inputs_before_count'] = len(failed['inputs_before'])
        report['failed_inputs_after_count'] = len(failed['inputs_after'])
        report['failed_input_keys_missing_terminal_read'] = sorted(set(failed['inputs_before']) - set(failed['inputs_after']))
        report['complete_original_log_inventory'] = log_rows
        report['complete_original_log_bytes'] = total
        fixed_inputs = dict(inputs)
        for path, before in fixed_inputs.items():
            after = read(path, (before['bytes'], before['sha256']), retain=False)
            if after != before:
                raise ValueError('terminal complete input readback differs: ' + path)
        report['inputs_before'] = fixed_inputs
        report['inputs_after'] = dict(inputs)
        if report['inputs_before'] != report['inputs_after']:
            raise ValueError('complete data evidence input key/value domain differs')
        last = {'failed_path': observe_path(failed_path), 'historical_venv_path': observe_path(original_path)}
        if first != last:
            raise ValueError('Python aliases changed during evidence capture')
        report['path_after'] = last
        report['complete_input_and_alias_readback_equal'] = True
        try:
            os.waitpid(-1, os.WNOHANG)
        except ChildProcessError:
            report['terminal_ECHILD_no_children_started'] = True
        else:
            raise ValueError('unexpected child exists in data-only collector')
        report['status'] = 'PASS_DATA_EVIDENCE_ONLY'
        report['elapsed_seconds'] = time.monotonic() - started
        members['COLLECTION-RESULT.json'] = wire(report)
        members['MANIFEST.json'] = wire({'schema': 'hepta.audit.rust42-failed-raw-log-archive.v1',
            'files': [{'path': name, **pin(raw)} for name, raw in sorted(members.items())],
            'Rust_qualified': False, 'old_failure_erased': False})
        archive = OUT / 'EVIDENCE.tar.xz'
        with archive.open('xb') as stream:
            with tarfile.open(fileobj=stream, mode='w:xz', preset=6) as target:
                for name, raw in sorted(members.items()):
                    check_time()
                    info = tarfile.TarInfo(name)
                    info.size, info.mode, info.mtime = len(raw), 0o600, 0
                    target.addfile(info, io.BytesIO(raw))
            stream.flush()
            os.fsync(stream.fileno())
        with tarfile.open(archive, 'r:xz') as target:
            if target.getnames() != sorted(members):
                raise ValueError('archive member extent differs')
            for member in target:
                check_time()
                if target.extractfile(member).read() != members[member.name]:
                    raise ValueError('complete archived member differs')
        check_time()
        report['archive'] = {'path': str(archive), **pin(archive.read_bytes()), 'members': len(members),
                             'expanded_bytes': sum(len(raw) for raw in members.values())}
        report['elapsed_seconds'] = time.monotonic() - started
        write(OUT / 'RESULT.json', wire(report))
        print(json.dumps({'status': report['status'], 'elapsed_seconds': report['elapsed_seconds'],
                          'archive': report['archive'], 'result': str(OUT / 'RESULT.json')}, sort_keys=True))
        return 0
    except BaseException as error:
        report['status'] = 'FAILED_DATA_EVIDENCE'
        report['error'] = {'type': type(error).__name__, 'message': str(error)}
        report['elapsed_seconds'] = time.monotonic() - started
        raw = wire(report)
        with (OUT / 'FAILED.json').open('xb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        print(json.dumps({'status': report['status'], 'error': report['error']}, sort_keys=True))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
