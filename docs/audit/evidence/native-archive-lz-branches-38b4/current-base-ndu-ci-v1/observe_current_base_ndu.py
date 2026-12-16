"""Run the selected normal NDU constructor with its original component limits.

Only fixed root transport and an outer 1200-second observer are added here.
The source module keeps all five 180-second phases and 120/20/30-second calls.
"""
from pathlib import Path
import argparse
import ast
import base64
from collections import Counter
import hashlib
import json
import os
import platform
import signal
import stat
import subprocess
import sys
import time
import traceback
import urllib.request

SOURCE_HEAD = '47e6609d0df60ba7862f833e6908a290274ee57e'
SOURCE_TREE = '281f06ed0551e0798d785901596a020c6d308e5c'
SOURCE_COUNT = 11348
SOURCE_BYTES = 722402927
SOURCE_BASE = '1c220c2be4a640d2861fea48610cb55d8998d1d3'
SOURCE_ENTRY = 'tools/build_hia_current_base_ndu.py'
SOURCE_ENTRY_PIN = {'bytes': 34092, 'sha256': '5a8b6b787d19cc50639c2bf0490a0ab447f0cd9cf9367650ba508eb72904b113', 'git_blob': 'e70f47ac2a257fb8febb27ee6c9640bc1ff6de4e'}
RECEIPT_PIN = {'bytes': 1919, 'sha256': '17911a1aed245c9f3409817046301aca805aa976126c84bd52d06902f1ded51c', 'git_blob': '712b349fa9e0c1057358205498e6848224a90611'}
EVIDENCE = Path('/home/runner/work/_temp/hia-current-base-ndu-38b4-v1')
ROOTS = [{"bytes":2253647,"git_blob":"d158dc426261df61635677f0a862cd93c7cf0fc6","mode":320,"name":"hia-seed-assembly","path":"/home/runner/work/_temp/hia-current-base-ndu-38b4-v1/roots/hia-seed-assembly","sha256":"671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c"},{"bytes":418284,"git_blob":"bb7477ab9733433b89bcb825346544abdb82e0a0","mode":320,"name":"hia-seed-projector","path":"/home/runner/work/_temp/hia-current-base-ndu-38b4-v1/roots/hia-seed-projector","sha256":"bded06c364aa15811da6f3d005b31e06342df6261705db636692d73f41e37369"},{"bytes":150975,"git_blob":"c48a3608c635c4e4054f6495df3e954cc4024844","mode":320,"name":"hia-seed-backend","path":"/home/runner/work/_temp/hia-current-base-ndu-38b4-v1/roots/hia-seed-backend","sha256":"d7d02d3dcd889c18e95645857df2b36871319ed11734df2ab4d9a8f42a1b66fb"},{"bytes":14373,"git_blob":"f6a53305dc9ff5e92cd183f23d06155104973ee8","mode":320,"name":"hia-seed-filter-pack","path":"/home/runner/work/_temp/hia-current-base-ndu-38b4-v1/roots/hia-seed-filter-pack","sha256":"bd9f7c5d09a044737c549f860a581bb44e9d5e007fd9dd1ce15524cafff918f0"},{"bytes":515477,"git_blob":"cc578fbf18fc32649b19ac9b2c5d1d6c08fe83ba","mode":320,"name":"hia-cold-qualification-driver","path":"/home/runner/work/_temp/hia-current-base-ndu-38b4-v1/roots/hia-cold-qualification-driver","sha256":"a741e4a0bc27f7f5bd4820080913f80a999957e4fa51b49df1655c26977693de"},{"bytes":155730,"git_blob":"c6628c3cb45c245c02cfe3d529142cfed7f2c71b","mode":320,"name":"hia-independent-subprocess","path":"/home/runner/work/_temp/hia-current-base-ndu-38b4-v1/roots/hia-independent-subprocess","sha256":"85d1e1a6b05351a4bc35ec210b69fa86d32ea7f63dfb629c477d93af606ee99b"},{"bytes":169691,"git_blob":"b5ee5bc2f9dd4d70ed3ce430d23f5d4511170d4c","mode":320,"name":"hia-cold-process-owner","path":"/home/runner/work/_temp/hia-current-base-ndu-38b4-v1/roots/hia-cold-process-owner","sha256":"c1afe45376530e8a59b40164b85ee54a129d158fccf33fc45d0f7f91818d49c6"}]
PHASES = ('independent-native-compiler', 'native-source-builder', 'current-discovery',
          'original-complete-construction-1', 'original-complete-construction-2')
CALL_COUNTS = {'native-source-builder': 5, 'current-discovery': 64,
               'original-complete-construction-1': 68, 'original-complete-construction-2': 68}
RUNNER_FILES = ('.github/workflows/hia-current-base-ndu.yml', 'observe_current_base_ndu.py',
                'root-transport-locators.json')

def require(condition, message):
    if not condition:
        raise ValueError(message)

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()

def stamp(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_uid,
            info.st_gid, info.st_size, info.st_mtime_ns, info.st_ctime_ns]

def ordinary(path):
    path = Path(path)
    require(path.is_absolute() and all(not p.is_symlink() for p in (path, *path.parents)),
            'symlink or relative input: ' + str(path))
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1, 'not a single-link regular input')
    raw = path.read_bytes()
    require(stamp(before) == stamp(path.lstat()) and len(raw) == before.st_size, 'input changed while read')
    return raw, stamp(before)

def check(raw, expected):
    actual = pin(raw)
    require(all(actual[key] == expected[key] for key in actual if key in expected), 'complete input pin differs')

def main():
    require(all(value is not None for value in (SOURCE_HEAD, SOURCE_TREE, SOURCE_COUNT, SOURCE_BYTES)),
            'actual source bindings are UNBOUND; no product can run')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--audit-root', type=Path, required=True)
    args = parser.parse_args()
    source, audit = args.source.resolve(strict=True), args.audit_root.resolve(strict=True)
    require(sys.platform == 'linux' and platform.machine() == 'x86_64' and sys.version_info[:3] == (3, 12, 12),
            'original fixed Linux/CPython host differs')
    require(Path(os.environ['RUNNER_TEMP']).resolve(strict=True) == EVIDENCE.parent,
            'fixed root-locator parent differs')
    require(os.environ.get('GITHUB_REPOSITORY') == 'TrillionniumFoundation/Hepta'
            and os.environ.get('GITHUB_RUN_ATTEMPT') == '1', 'unique original run/repository differs')
    require(not EVIDENCE.exists() and source != audit and not source.is_relative_to(audit)
            and not audit.is_relative_to(source) and not EVIDENCE.is_relative_to(source)
            and not EVIDENCE.is_relative_to(audit), 'source/output separation differs')
    os.umask(0o022)
    EVIDENCE.mkdir(mode=0o700)
    (EVIDENCE / 'roots').mkdir(mode=0o700)
    (EVIDENCE / 'inputs').mkdir(mode=0o700)
    (EVIDENCE / 'root-api').mkdir(mode=0o700)
    env = dict(os.environ)
    for name in ('GITHUB_TOKEN', 'GH_TOKEN', 'HIA_ARTIFACT_TOKEN', 'ACTIONS_RUNTIME_TOKEN',
                 'ACTIONS_ID_TOKEN_REQUEST_TOKEN', 'PYTHONPATH', 'PYTHONHOME', 'GIT_DIR',
                 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES'):
        env.pop(name, None)
    env.update(PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1', GIT_NO_LAZY_FETCH='1',
               GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0',
               GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null')
    captured = {}
    report = {'schema': 'hepta.audit.current-base-ndu-normal-actions.v1', 'status': 'RUNNING',
              'source_head': SOURCE_HEAD, 'source_tree': SOURCE_TREE,
              'source_base': SOURCE_BASE, 'source': str(source),
              'run_id': int(os.environ['GITHUB_RUN_ID']), 'run_attempt': 1,
              'runner_head': os.environ['GITHUB_SHA'], 'native_constructor_started': False,
              'original_component_seconds': 180, 'original_call_seconds': 120,
              'original_flat_seconds': 20, 'original_seed_seconds': 30,
              'outer_observer_seconds': 1200, 'outer_term_seconds': 3, 'outer_kill_seconds': 3,
              'whole_cold_qualified': False, 'installed_entry_executed': False,
              'historical_qualification_reused': False, 'root_transports': []}
    started = time.monotonic()
    child = None
    runner_before = None
    def save():
        (EVIDENCE / 'RESULT.json').write_bytes(encoded(report))
    def retain(path, expected=None):
        raw, identity = ordinary(path)
        if expected is not None:
            check(raw, expected)
        value = {'pin': pin(raw), 'physical': identity}
        require(str(path) not in captured or captured[str(path)] == value, 'captured input changed')
        captured[str(path)] = value
        return raw
    def git(root, *argv):
        process = subprocess.run(['/usr/bin/git', '--no-replace-objects', '-C', str(root), *argv],
                                 env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, timeout=30)
        require(process.returncode == 0, 'read-only Git failed: ' + process.stderr.decode(errors='replace'))
        return process.stdout
    def runner_snapshot():
        require(git(audit, 'rev-parse', 'HEAD').decode().strip() == os.environ['GITHUB_SHA'], 'runner HEAD differs')
        require(not git(audit, 'status', '--porcelain=v1', '--untracked-files=all')
                and not git(audit, 'ls-files', '--others', '-z'), 'runner source changed')
        names = [name.decode() for name in git(audit, 'ls-files', '-z').split(b'\0') if name]
        require(tuple(sorted(names)) == tuple(sorted(RUNNER_FILES)), 'runner file inventory differs')
        return {name: pin(retain(audit / name)) for name in names}
    def cleanup_group():
        if child is None:
            return
        try:
            os.killpg(child.pid, 0)
        except ProcessLookupError:
            if child.returncode is None:
                child.wait(timeout=3)
            return
        term_end = time.monotonic() + 3
        os.killpg(child.pid, signal.SIGTERM)
        while time.monotonic() < term_end:
            child.poll()
            try:
                os.killpg(child.pid, 0)
            except ProcessLookupError:
                return
            time.sleep(0.02)
        kill_end = time.monotonic() + 3
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        if child.returncode is None:
            child.wait(timeout=max(0.001, kill_end - time.monotonic()))
        while time.monotonic() < kill_end:
            try:
                os.killpg(child.pid, 0)
            except ProcessLookupError:
                return
            time.sleep(0.02)
        raise RuntimeError('outer constructor group still exists after cleanup')
    try:
        runner_before = runner_snapshot()
        report['runner_before'] = runner_before
        require(Path(__file__).resolve() == audit / 'observe_current_base_ndu.py', 'selected observer path differs')
        require(git(source, 'rev-parse', 'HEAD').decode().strip() == SOURCE_HEAD
                and git(source, 'rev-parse', 'HEAD^{tree}').decode().strip() == SOURCE_TREE,
                'complete actual source identity differs')
        require(not git(source, 'status', '--porcelain=v1', '--untracked-files=all')
                and not git(source, 'ls-files', '--others', '-z'), 'source is not clean')
        require(git(source, 'diff', '--name-only', '--no-renames', SOURCE_BASE, SOURCE_HEAD, '--').decode().splitlines()
                == [SOURCE_ENTRY], 'source does not contain exactly one declared constructor addition')
        require(git(source, 'show', '-s', '--format=%P', SOURCE_HEAD).decode().strip() == SOURCE_BASE,
                'actual source must have its declared unique base parent')
        entries = [entry for entry in git(source, 'ls-tree', '-r', '-z', SOURCE_HEAD).split(b'\0') if entry]
        require(len(entries) == SOURCE_COUNT, 'source file count differs')
        entry_raw = retain(source / SOURCE_ENTRY, SOURCE_ENTRY_PIN)
        (EVIDENCE / 'inputs/constructor.py').write_bytes(entry_raw)
        constants = {}
        for node in ast.parse(entry_raw).body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                try:
                    constants[node.targets[0].id] = ast.literal_eval(node.value)
                except (TypeError, ValueError):
                    pass
        require(constants['SOURCE_BASE'] == SOURCE_BASE
                and constants['ROOT_RECEIPT'] == {key: RECEIPT_PIN[key] for key in ('bytes', 'sha256')},
                'selected constructor/receipt relation differs')
        receipt_raw = retain(audit / 'root-transport-locators.json', RECEIPT_PIN)
        receipt = json.loads(receipt_raw)
        require(len(receipt['bootstrap']) == len(ROOTS) == 7, 'original seven roots required')
        for row, expected in zip(receipt['bootstrap'], ROOTS, strict=True):
            require(all(row[key] == expected[key] for key in ('name', 'path', 'bytes', 'sha256')),
                    'root receipt differs from fixed original inventory')
            require(row['path'] == str(EVIDENCE / 'roots' / row['name']), 'root escapes fixed destination')
            url = 'https://api.github.com/repos/TrillionniumFoundation/Hepta/git/blobs/' + expected['git_blob']
            request = urllib.request.Request(url, headers={
                'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28',
                'Authorization': 'Bearer ' + os.environ['GH_TOKEN'],
                'User-Agent': 'Hepta-fixed-normal-NDU-root-transport'})
            with urllib.request.urlopen(request, timeout=30) as response:
                require(response.status == 200, 'fixed public root blob GET failed')
                response_raw = response.read()
            (EVIDENCE / 'root-api' / (row['name'] + '.json')).write_bytes(response_raw)
            value = json.loads(response_raw)
            require(value['sha'] == expected['git_blob'] and value['size'] == expected['bytes']
                    and value['encoding'] == 'base64', 'root API metadata differs')
            raw = base64.b64decode(''.join(value['content'].split()), validate=True)
            check(raw, expected)
            destination = Path(row['path'])
            with destination.open('xb') as stream:
                stream.write(raw)
            destination.chmod(0o500)
            require(retain(destination, expected) == raw and stat.S_IMODE(destination.stat().st_mode) == 0o500,
                    'root complete physical bytes or mode differ')
            report['root_transports'].append({'name': row['name'], 'api_response': pin(response_raw),
                                              'actual': pin(raw), 'mode': 0o500})
            save()
        receipt_path = EVIDENCE / 'inputs/root-transport-locators.json'
        with receipt_path.open('xb') as stream:
            stream.write(receipt_raw)
        retain(receipt_path, RECEIPT_PIN)
        product = EVIDENCE / 'product'
        argv = [sys.executable, '-B', '-m', 'tools.build_hia_current_base_ndu',
                '--source-root', str(source), '--root-receipt', str(receipt_path),
                '--output', str(product), '--expected-head', SOURCE_HEAD]
        report['argv'] = argv
        save()
        begin = time.monotonic()
        timed_out = False
        with (EVIDENCE / 'stdout').open('xb') as stdout, (EVIDENCE / 'stderr').open('xb') as stderr:
            child = subprocess.Popen(argv, cwd=source, env=env, stdin=subprocess.DEVNULL,
                                     stdout=stdout, stderr=stderr, start_new_session=True)
            report['native_constructor_started'] = True
            report['pid'] = child.pid
            save()
            try:
                code = child.wait(timeout=1200)
            except subprocess.TimeoutExpired:
                timed_out = True
                cleanup_group()
                code = child.returncode
        cleanup_group()
        try:
            os.killpg(child.pid, 0)
            absent = False
        except ProcessLookupError:
            absent = True
        try:
            waiting = os.waitpid(-1, os.WNOHANG)
            echild = False
        except ChildProcessError:
            waiting, echild = None, True
        report['outer_process'] = {'returncode': code, 'timed_out': timed_out,
                                   'seconds': time.monotonic() - begin, 'leader_reaped': child.returncode is not None,
                                   'process_group_absent': absent, 'echild': echild, 'waitpid': waiting}
        require(code == 0 and not timed_out and absent and echild, 'original constructor process did not complete')
        original_raw = retain(product / 'report.json')
        original = json.loads(original_raw)
        calls_raw = retain(product / 'native-calls.json')
        calls = json.loads(calls_raw)
        require(original['passed'] is True and original['construction_completed'] is True
                and original['source_head'] == SOURCE_HEAD and original['source_tree'] == SOURCE_TREE
                and original['source_base'] == SOURCE_BASE and original['source_unchanged'] is True
                and original['source_modified'] is False, 'original constructor qualification differs')
        require([row['name'] for row in original['phases']] == list(PHASES)
                and all(row['passed'] and row['original_limit_seconds'] == 180
                        and 0 <= row['seconds'] < 180 for row in original['phases']), 'original phase limits differ')
        require(original['native_calls'] == len(calls) == 205
                and [row['ordinal'] for row in calls] == list(range(205))
                and dict(Counter(row['phase'] for row in calls)) == CALL_COUNTS
                and all(row['status'] == 'returned' and row['returncode'] == 0
                        and 0 <= row['seconds'] < 120 for row in calls), 'original native call inventory differs')
        require(original['original_call_seconds'] == 120 and original['original_component_seconds'] == 180
                and original['original_flat_observation_seconds'] == 20 and original['original_seed_call_seconds'] == 30,
                'original budgets differ')
        require(original['independent_seed_invocations'] == 11 and original['independent_constructions'] == 2
                and original['independent_normalizer_constructions'] == 3 and original['all_eight_complete_products_equal'],
                'original independent construction boundary differs')
        require(all(original[key] is False for key in ('whole_cold_qualified', 'whole_native_release_qualified',
                    'installed_release_qualified', 'worker_qualified', 'historical_qualification_reused')),
                'component observation gained broader qualification')
        for label in ('SOURCE_BEFORE', 'SOURCE_AFTER'):
            raw = retain(product / (label + '.json'))
            value = json.loads(raw)
            require(len(value['files']) == SOURCE_COUNT and sum(row['bytes'] for row in value['files']) == SOURCE_BYTES
                    and not value['errors'], 'complete original source map differs')
        report.update(original_report=pin(original_raw), original_calls=pin(calls_raw),
                      original_native_calls=205, original_phases=5,
                      original_successor_contract=pin(retain(product / 'successor-contract.json')),
                      status='PASS')
    except BaseException:
        report['status'] = 'FAIL'
        report['error'] = traceback.format_exc()
        traceback.print_exc()
    finally:
        errors = []
        try:
            cleanup_group()
        except BaseException:
            errors.append({'phase': 'outer-group-cleanup', 'error': traceback.format_exc()})
        after = {}
        for path, previous in list(captured.items()):
            try:
                raw, identity = ordinary(Path(path))
                after[path] = {'pin': pin(raw), 'physical': identity}
                require(after[path] == previous, 'final captured bytes or physical identity differ')
            except BaseException:
                errors.append({'phase': 'captured-input', 'path': path, 'error': traceback.format_exc()})
        if runner_before is not None:
            try:
                report['runner_after'] = runner_snapshot()
                require(report['runner_after'] == runner_before, 'runner changed')
            except BaseException:
                errors.append({'phase': 'runner-after', 'error': traceback.format_exc()})
        for name in ('stdout', 'stderr'):
            if (EVIDENCE / name).is_file():
                report[name] = pin(ordinary(EVIDENCE / name)[0])
        report.update(captured_inputs_before=captured, captured_inputs_after=after,
                      all_captured_inputs_attempted=True, postflight_errors=errors,
                      seconds=time.monotonic() - started)
        if errors:
            report['status'] = 'FAIL'
        save()
        print(json.dumps({key: report.get(key) for key in ('status', 'source_head', 'native_constructor_started',
                          'original_native_calls', 'original_phases', 'seconds')}, sort_keys=True), flush=True)
    raise SystemExit(0 if report['status'] == 'PASS' else 1)

if __name__ == '__main__':
    main()
