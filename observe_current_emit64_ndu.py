"""Observe the current emit64 NDU constructor with the original component limits.

An external, separately reviewed data reader prepares the same seven roots.
This observer reads their complete new physical files, preserves the original
1200-second owner and all five 180-second phases plus 120/20/30-second calls.
"""
from pathlib import Path
import argparse
import ast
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

SOURCE_HEAD = '0cf296e856837b809e7d007f6f29575282e573f0'
SOURCE_TREE = 'f2a889c5c658694e379503d9bd5944eb467968f2'
SOURCE_COUNT = 11493
SOURCE_BYTES = 728246453
SOURCE_BASE = '62e2f964eee0d70fad1e8008377222e1eb5da619'
SOURCE_ENTRY = 'tools/build_hia_current_emit64_ndu.py'
SOURCE_ENTRY_PIN = {'bytes': 34198, 'sha256': 'b9a182a15ea7e2ab618ccd4c734fd11df2241a3e68028473e926ae56062106ee', 'git_blob': '6cdec5fc3e1e084931a24a3544c45d3c6aca2e71'}
RECEIPT_PIN = {'bytes': 1933, 'sha256': '08071317c377e5dfaff2defd9d2532787f8cf238b87db13fcd8afb47868e11c4', 'git_blob': '55ab658c9e632429dcb20884a811fc8d71a5008a'}
EVIDENCE = Path('/home/runner/work/_temp/hia-current-emit64-ndu-38b4-v1')
ROOTS = [{'bytes': 2253647, 'git_blob': 'd158dc426261df61635677f0a862cd93c7cf0fc6', 'mode': 320, 'name': 'hia-seed-assembly', 'path': '/home/runner/work/_temp/hia-current-emit64-ndu-38b4-v1/roots/hia-seed-assembly', 'sha256': '671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c'}, {'bytes': 418284, 'git_blob': 'bb7477ab9733433b89bcb825346544abdb82e0a0', 'mode': 320, 'name': 'hia-seed-projector', 'path': '/home/runner/work/_temp/hia-current-emit64-ndu-38b4-v1/roots/hia-seed-projector', 'sha256': 'bded06c364aa15811da6f3d005b31e06342df6261705db636692d73f41e37369'}, {'bytes': 150975, 'git_blob': 'c48a3608c635c4e4054f6495df3e954cc4024844', 'mode': 320, 'name': 'hia-seed-backend', 'path': '/home/runner/work/_temp/hia-current-emit64-ndu-38b4-v1/roots/hia-seed-backend', 'sha256': 'd7d02d3dcd889c18e95645857df2b36871319ed11734df2ab4d9a8f42a1b66fb'}, {'bytes': 14373, 'git_blob': 'f6a53305dc9ff5e92cd183f23d06155104973ee8', 'mode': 320, 'name': 'hia-seed-filter-pack', 'path': '/home/runner/work/_temp/hia-current-emit64-ndu-38b4-v1/roots/hia-seed-filter-pack', 'sha256': 'bd9f7c5d09a044737c549f860a581bb44e9d5e007fd9dd1ce15524cafff918f0'}, {'bytes': 515477, 'git_blob': 'cc578fbf18fc32649b19ac9b2c5d1d6c08fe83ba', 'mode': 320, 'name': 'hia-cold-qualification-driver', 'path': '/home/runner/work/_temp/hia-current-emit64-ndu-38b4-v1/roots/hia-cold-qualification-driver', 'sha256': 'a741e4a0bc27f7f5bd4820080913f80a999957e4fa51b49df1655c26977693de'}, {'bytes': 155730, 'git_blob': 'c6628c3cb45c245c02cfe3d529142cfed7f2c71b', 'mode': 320, 'name': 'hia-independent-subprocess', 'path': '/home/runner/work/_temp/hia-current-emit64-ndu-38b4-v1/roots/hia-independent-subprocess', 'sha256': '85d1e1a6b05351a4bc35ec210b69fa86d32ea7f63dfb629c477d93af606ee99b'}, {'bytes': 169691, 'git_blob': 'b5ee5bc2f9dd4d70ed3ce430d23f5d4511170d4c', 'mode': 320, 'name': 'hia-cold-process-owner', 'path': '/home/runner/work/_temp/hia-current-emit64-ndu-38b4-v1/roots/hia-cold-process-owner', 'sha256': 'c1afe45376530e8a59b40164b85ee54a129d158fccf33fc45d0f7f91818d49c6'}]
PHASES = ('independent-native-compiler', 'native-source-builder', 'current-discovery',
          'original-complete-construction-1', 'original-complete-construction-2')
CALL_COUNTS = {'native-source-builder': 5, 'current-discovery': 64,
               'original-complete-construction-1': 68, 'original-complete-construction-2': 68}
RUNNER_FILES = ('.github/workflows/hia-current-emit64-ndu.yml', 'observe_current_emit64_ndu.py', 'root-transport-locators.json', 'prepare_roots.py', 'prepare_roots_ci.sh')

PREPARE_PIN = {'bytes': 18300, 'sha256': '14d5911c81b15c6bc93445f6c4657d1a78b367a9d0b594fa4650beb0f674afb8', 'git_blob': 'c1643353d1df320b2e066391325792faf6971147'}
CUSTODY_HEAD = '4b934c1e400d4e7561d0cff6ba1c7bb64623843b'
CUSTODY_TREE = '9e68f95250a282f1ada4f27adf7f876b30f39ce1'
CUSTODY_FILES = {'docs/audit/evidence/current-core-native-pipeline-38b4/private-header1919-v1/fresh-same-head-originals-v1/ARTIFACT_MANIFEST.json': {'bytes': 111359, 'git_blob': '33f77532d3f37f1a2efcef8aea7ff0176056c92e', 'sha256': '50efd19779963a76c56ddf6adb386989bcf793fe75ec23b3708388f4ab1e5f4e'}, 'docs/audit/evidence/current-core-native-pipeline-38b4/private-header1919-v1/fresh-same-head-originals-v1/artifact/part-000.bin': {'bytes': 3145728, 'sha256': 'd4325e2d02bc0b6dd5e95ffa4868942317a7a2475b79654f52c4d651a792a8e8', 'git_blob': '34c33bfd5daaf14c200aa7cd079e20c4cf7d4152'}, 'docs/audit/evidence/current-core-native-pipeline-38b4/private-header1919-v1/fresh-same-head-originals-v1/artifact/part-001.bin': {'bytes': 3145728, 'sha256': 'ad90f9402c685a285046bb7ce4f8bc943f270e77b5a889217f3d43c478ce2617', 'git_blob': '69028e54a86185c1186146f4a16c1445f7ff312b'}, 'docs/audit/evidence/current-core-native-pipeline-38b4/private-header1919-v1/fresh-same-head-originals-v1/artifact/part-002.bin': {'bytes': 3145728, 'sha256': 'f11466473fc4e8b203a828e50b5520874f3b4a2aad6ac22d4c0b2fdf46f36ee8', 'git_blob': '09328d5007c67d51e4ed4863809d2a055fbd19fd'}, 'docs/audit/evidence/current-core-native-pipeline-38b4/private-header1919-v1/fresh-same-head-originals-v1/artifact/part-003.bin': {'bytes': 282403, 'sha256': '602b6d87a283500df7ffa23a5ad02a5ffce30065610ea2cb6877f5b309c52784', 'git_blob': '30b51c4bb9fba8efd89e4a9317644328047b2fe9'}}
PHYSICAL_FIELDS = ('dev', 'ino', 'mode', 'nlink', 'uid', 'gid', 'size', 'mtime_ns', 'ctime_ns')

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
    parser.add_argument('--custody-root', type=Path, required=True)
    args = parser.parse_args()
    source, audit = args.source.resolve(strict=True), args.audit_root.resolve(strict=True)
    custody = args.custody_root.resolve(strict=True)
    require(sys.platform == 'linux' and platform.machine() == 'x86_64' and sys.version_info[:3] == (3, 12, 12),
            'original fixed Linux/CPython host differs')
    require(Path(os.environ['RUNNER_TEMP']).resolve(strict=True) == EVIDENCE.parent,
            'fixed root-locator parent differs')
    require(os.environ.get('GITHUB_REPOSITORY') == 'TrillionniumFoundation/Hepta'
            and os.environ.get('GITHUB_RUN_ATTEMPT') == '1', 'unique original run/repository differs')
    require(EVIDENCE.is_dir() and {path.name for path in EVIDENCE.iterdir()}
            == {'roots', 'ci', 'root-transport-locators.json', 'PREPARE_READBACK.json'},
            'fresh external root preparation inventory differs')
    require(source != audit and source != custody and audit != custody
            and all(not left.is_relative_to(right) for left, right in
                    ((source, audit), (audit, source), (source, custody), (custody, source),
                     (audit, custody), (custody, audit), (EVIDENCE, source),
                     (EVIDENCE, audit), (EVIDENCE, custody))), 'source/output separation differs')
    os.umask(0o022)
    (EVIDENCE / 'inputs').mkdir(mode=0o700)
    env = dict(os.environ)
    for name in ('GITHUB_TOKEN', 'GH_TOKEN', 'HIA_ARTIFACT_TOKEN', 'ACTIONS_RUNTIME_TOKEN',
                 'ACTIONS_ID_TOKEN_REQUEST_TOKEN', 'PYTHONPATH', 'PYTHONHOME', 'GIT_DIR',
                 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES'):
        env.pop(name, None)
    env.update(PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1', GIT_NO_LAZY_FETCH='1',
               GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0',
               GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null')
    captured = {}
    report = {'schema': 'hepta.audit.current-emit64-ndu-normal-actions.v1', 'status': 'RUNNING',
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
        require(Path(__file__).resolve() == audit / 'observe_current_emit64_ndu.py', 'selected observer path differs')
        require(git(custody, 'rev-parse', 'HEAD').decode().strip() == CUSTODY_HEAD
                and git(custody, 'rev-parse', 'HEAD^{tree}').decode().strip() == CUSTODY_TREE,
                'fixed public root-custody checkout differs')
        require(not git(custody, 'status', '--porcelain=v1', '--untracked-files=all')
                and not git(custody, 'ls-files', '--others', '-z'), 'root-custody checkout changed')
        prep_raw = retain(EVIDENCE / 'PREPARE_READBACK.json')
        prep = json.loads(prep_raw)
        require(prep['schema'] == 'hepta.hia.emit64-ndu-seven-root-data-preparation.v1'
                and prep['passed'] is True and prep['scope'] == 'DATA_PREPARATION_ONLY'
                and prep['input_mode'] == 'FIXED_PUBLIC_CONTENT_DIRECTORY'
                and prep['custody_commit_content_locator'] == CUSTODY_HEAD
                and prep['prepared_root_count'] == 7 and prep['prepared_root_bytes'] == 3678177
                and prep['member_count'] == 333 and prep['member_bytes'] == 47911927
                and prep['selected_root_member_prefix'] == 'inputs/original-roots/'
                and prep['current_bootstrap_selected'] is False
                and prep['complete_input_readback_unchanged'] is True
                and prep['complete_prepared_output_readback_unchanged'] is True,
                'external root data preparation differs')
        require(all(prep[key] is False for key in ('root_execution', 'historical_61_calls_reused',
                    'historical_ndu_qualification_reused', 'whole_cold_qualified',
                    'whole_native_release_qualified', 'installed_release_qualified', 'worker_qualified'))
                and all(prep[key] == 0 for key in ('native_calls', 'network_calls', 'subprocess_calls')),
                'external data preparation granted execution or qualification')
        expected_inputs = {str(audit / 'prepare_roots.py'): PREPARE_PIN,
                           **{str(custody / name): value for name, value in CUSTODY_FILES.items()}}
        require(prep['explicit_file_inputs_before'] == prep['explicit_file_inputs_after']
                and set(prep['explicit_file_inputs_before']) == set(expected_inputs),
                'complete external preparation input inventory differs')
        for name, expected in expected_inputs.items():
            retain(Path(name), expected)
            declared = prep['explicit_file_inputs_before'][name]
            actual = captured[name]
            require(declared['path'] == name
                    and {key: declared[key] for key in ('bytes', 'sha256', 'git_blob')} == actual['pin']
                    and declared['physical'] == dict(zip(PHYSICAL_FIELDS, actual['physical'], strict=True)),
                    'external preparation input physical continuity differs')
        expected_outputs = {str(EVIDENCE / 'roots' / row['name']) for row in ROOTS}
        expected_outputs |= {str(EVIDENCE / 'root-transport-locators.json'),
                             str(EVIDENCE / 'ci/root-transport-locators.json'),
                             str(EVIDENCE / 'ci/DECLARATION.json')}
        require(prep['prepared_outputs_before'] == prep['prepared_outputs_after']
                and set(prep['prepared_outputs_before']) == expected_outputs,
                'complete external preparation output inventory differs')
        for name, declared in prep['prepared_outputs_before'].items():
            retain(Path(name), declared)
            require(declared['path'] == name
                    and declared['physical'] == dict(zip(PHYSICAL_FIELDS, captured[name]['physical'], strict=True)),
                    'external prepared root/receipt physical continuity differs')
        require(prep['ci_receipt_declaration']['physical_ci_roots_observed'] is False
                and prep['ci_receipt_declaration']['declared_receipt'] == RECEIPT_PIN,
                'input declaration is not the fixed unqualified new locator')
        report.update(external_root_preparation=pin(prep_raw),
                      external_root_preparation_execution=False,
                      fixed_public_root_custody_head=CUSTODY_HEAD,
                      fixed_public_root_custody_tree=CUSTODY_TREE,
                      external_root_physical_continuity_observed=True)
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
        require(retain(EVIDENCE / 'root-transport-locators.json', RECEIPT_PIN) == receipt_raw
                and retain(EVIDENCE / 'ci/root-transport-locators.json', RECEIPT_PIN) == receipt_raw,
                'both new physical receipts differ from the fixed declaration')
        require({path.name for path in (EVIDENCE / 'roots').iterdir()}
                == {row['name'] for row in ROOTS}, 'new root physical inventory differs')
        receipt = json.loads(receipt_raw)
        require(len(receipt['bootstrap']) == len(ROOTS) == 7, 'original seven roots required')
        for row, expected in zip(receipt['bootstrap'], ROOTS, strict=True):
            require(all(row[key] == expected[key] for key in ('name', 'path', 'bytes', 'sha256')),
                    'root receipt differs from fixed original inventory')
            require(row['path'] == str(EVIDENCE / 'roots' / row['name']), 'root escapes fixed destination')
            destination = Path(row['path'])
            raw = retain(destination, expected)
            require(stat.S_IMODE(destination.stat().st_mode) == 0o500,
                    'root complete physical bytes or mode differ')
            report['root_transports'].append({'name': row['name'],
                                              'origin': 'external-complete-data-preparation',
                                              'actual': pin(raw), 'mode': 0o500})
            save()
        receipt_path = EVIDENCE / 'inputs/root-transport-locators.json'
        with receipt_path.open('xb') as stream:
            stream.write(receipt_raw)
        retain(receipt_path, RECEIPT_PIN)
        product = EVIDENCE / 'product'
        argv = [sys.executable, '-B', '-m', 'tools.build_hia_current_emit64_ndu',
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
