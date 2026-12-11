"""Observe the three reviewed constructor checks with a closed host-tool domain."""
import ast
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time
import traceback
import unittest

SOURCE = Path('/workspace/scratch/aafc30a1b256/Hepta-schema-regeneration-804')
OUTPUT = Path('/workspace/scratch/aafc30a1b256/native_final_canonical_host_oracle_observation_95437')
HEAD = '95437a0d49caae6f001177cb157f9c2ea67abda0'
TREE = '59c36186d5f94cd306d95cb8dd1806421a0c62a0'
TESTS = [
    'tests.test_hia_native_final_publication.NativeFinalPublicationSelectionTests.test_native_preparation_emits_the_exact_final_cold_catalog',
    'tests.test_hia_native_final_publication.NativeFinalPublicationSelectionTests.test_canonical_selection_keeps_original_process_and_writer_bodies',
    'tests.test_hia_native_final_publication.NativeFinalPublicationSelectionTests.test_original_publication_asts_select_explicit_final_entries',
]
ENVIRONMENT = dict(os.environ)
OUTPUT.mkdir(mode=0o700, exist_ok=False)
PRIVATE = OUTPUT / 'temporary'
PRIVATE.mkdir(mode=0o700)
tempfile.tempdir = str(PRIVATE)
sys.path.insert(0, str(SOURCE))
original_run = subprocess.run

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def file_pin(path):
    return pin(Path(path).read_bytes())

metadata = {}
for label, arguments in (
        ('head', ['rev-parse', 'HEAD']),
        ('tree', ['rev-parse', 'HEAD^{tree}']),
        ('status', ['status', '--porcelain=v1'])):
    argv = ['/usr/bin/git', '--no-replace-objects', '-C', str(SOURCE), *arguments]
    result = original_run(argv, capture_output=True, check=True, timeout=20)
    metadata[label] = {'argv': argv, 'stdout': result.stdout.decode(),
                       'stdout_pin': pin(result.stdout), 'stderr_pin': pin(result.stderr),
                       'returncode': result.returncode}
assert metadata['head']['stdout'].strip() == HEAD
assert metadata['tree']['stdout'].strip() == TREE
assert metadata['status']['stdout'] == ''
assert os.readlink('/proc/self/fd/0') == '/dev/null'

NAMES = (
    'tools/hia_native_final_native_prepare.py', 'tools/hia_native_final_policy_prepare.py',
    'tests/test_hia_native_final_publication.py', 'tools/hia_native_final_source_profile.py',
    'tools/build_hia_sqlite_pager.py', 'tools/generate_hia_service_store_admission.py',
    'tools/generate_hia_prepare_admission.py', 'tools/hia_service_store_release_binding.py',
    'tools/generate_hia_relocatable_templates.py', 'tools/hia_prepare_admission_release_successor.py',
    'tools/hia_service_slot_lease_store_unique.S', 'tools/hia_generation_public_prepare_plumbing.S',
    'docs/HIA_COLD_NATIVE_SOURCE_FILES.json', 'docs/HIA_SELFHOST_CORE_SUPPORT.json',
    'tests/fixtures/hia_native_final_consumer_successor_v1.json',
    'tests/fixtures/hia_native_final_consumer_predecessors_v1.json.gz',
    'tools/hia_native_final_consumer_successor.py',
)
before_sources = {name: file_pin(SOURCE / name) for name in NAMES}
tool_names = ('/usr/bin/prlimit', '/usr/bin/as', '/usr/bin/objcopy')
tool_pins = {name: {'resolved_path': str(Path(name).resolve()), **file_pin(name)} for name in tool_names}
values = {}
for node in ast.parse((SOURCE / 'tools/generate_hia_prepare_admission.py').read_bytes()).body:
    if isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id in ('TRANSPORT', 'MAGIC', 'PLUMBING'):
                values[target.id] = ast.literal_eval(node.value)
prepare_text = values['TRANSPORT'].replace('MAGIC_WORD', str(int.from_bytes(values['MAGIC'], 'little'))).encode('ascii')
expected_sources = {
    'hia_service_slot_lease_store_unique.S': (SOURCE / 'tools/hia_service_slot_lease_store_unique.S').read_bytes(),
    'hia_generation_public_prepare_plumbing.S': prepare_text,
}
prefix = ['/usr/bin/prlimit', '--cpu=10:10', '--as=268435456:268435456',
          '--stack=8388608:8388608', '--fsize=1048576:1048576', '--core=0:0',
          '--', '/usr/bin/as', '--64', '-o']
records, blocked, object_rows = [], [], {}
pending = None
active_test = None

def owned_directory(path):
    path = Path(path)
    assert path.is_absolute() and path.resolve() == path and path.is_relative_to(PRIVATE)
    info = path.stat()
    assert stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
    assert path.parent == PRIVATE
    return path

def owned_file(path):
    path = Path(path)
    owned_directory(path.parent)
    info = path.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.getuid()
    assert not path.is_symlink()
    return path.read_bytes()

def audit(event, args):
    if event == 'subprocess.Popen':
        executable, argv, cwd, environment = args
        actual = {'executable': os.fspath(executable), 'argv': list(argv),
                  'cwd': None if cwd is None else os.fspath(cwd), 'environment': environment}
        expected = None if pending is None else pending['dispatch']
        if expected != actual or pending['dispatch_count'] != 0:
            blocked.append({'event': event, 'test': active_test, 'actual': actual})
            raise RuntimeError('unregistered child dispatch refused')
        pending['dispatch_count'] += 1
    elif event in ('os.system', 'os.posix_spawn', 'os.posix_spawnp', 'os.fork', 'os.exec'):
        blocked.append({'event': event, 'test': active_test})
        raise RuntimeError('other process entry refused: ' + event)
    elif active_test is not None and event in ('ctypes.dlopen', 'ctypes.dlsym', 'ctypes.call_function', 'mmap.__new__'):
        blocked.append({'event': event, 'test': active_test})
        raise RuntimeError('generated native image entry refused: ' + event)

def observed_run(*args, **kwargs):
    global pending
    assert active_test in TESTS[:2] and pending is None
    assert len(args) == 1 and type(args[0]) is list
    command = args[0]
    row = {'index': len(records), 'test': active_test, 'argv': list(command),
           'started_monotonic_ns': time.monotonic_ns(), 'dispatch_count': 0,
           'original_timeout_present': 'timeout' in kwargs, 'original_timeout_seconds': kwargs.get('timeout')}
    if len(command) == 12 and command[:10] == prefix:
        name = command[-1]
        assert name in expected_sources and command[-2] == name + '.o'
        assert set(kwargs) == {'input', 'stdout', 'stderr', 'cwd', 'env', 'timeout', 'check'}
        assert kwargs['input'] == b'' and kwargs['stdout'] == subprocess.DEVNULL
        assert kwargs['env'] == {'PATH': '', 'LANG': 'C', 'LC_ALL': 'C'}
        assert kwargs['timeout'] == 20 and kwargs['check'] is True
        directory = owned_directory(kwargs['cwd'])
        source_path, result_path = directory / name, directory / (name + '.o')
        source_bytes = owned_file(source_path)
        assert source_bytes == expected_sources[name] and not result_path.exists()
        stderr_path = Path(kwargs['stderr'].name)
        assert stderr_path == directory / (name + '.stderr')
        row.update(kind='fixed_assembler_oracle', source_path=str(source_path), source=pin(source_bytes),
                   stdin={'mode': 'explicit-empty-bytes', **pin(b'')},
                   stdout={'mode': 'discarded-by-original-helper', 'bytes': None, 'sha256': None},
                   environment=kwargs['env'], cwd=str(directory), tool_paths=['/usr/bin/prlimit', '/usr/bin/as'])
    elif len(command) == 7 and command[:5] == ['/usr/bin/objcopy', '-O', 'binary', '-j', '.text']:
        assert set(kwargs) == {'check', 'capture_output'}
        assert kwargs['check'] is True and kwargs['capture_output'] is True
        source_path, result_path = Path(command[5]), Path(command[6])
        directory = owned_directory(source_path.parent)
        assert source_path.name == 'admission-transport.o'
        assert result_path == directory / 'admission-transport.bin' and not result_path.exists()
        source_bytes = owned_file(source_path)
        assert object_rows[str(directory)]['basename'] == 'hia_generation_public_prepare_plumbing.S'
        assert pin(source_bytes) == object_rows[str(directory)]['output']
        assert os.readlink('/proc/self/fd/0') == '/dev/null'
        row.update(kind='fixed_object_text_reader', source_path=str(source_path), source=pin(source_bytes),
                   stdin={'mode': 'inherited-dev-null', **pin(b'')}, environment=ENVIRONMENT,
                   cwd=str(SOURCE), tool_paths=['/usr/bin/objcopy'])
        stderr_path = None
    else:
        blocked.append({'event': 'subprocess.run', 'test': active_test, 'argv': command})
        raise RuntimeError('unregistered host tool command refused')
    for name in row['tool_paths']:
        assert file_pin(name) == {key: tool_pins[name][key] for key in ('bytes', 'sha256')}
    row['dispatch'] = {'executable': command[0], 'argv': list(command),
                       'cwd': None if kwargs.get('cwd') is None else os.fspath(kwargs['cwd']),
                       'environment': kwargs.get('env')}
    records.append(row)
    pending = row
    result = None
    try:
        result = original_run(*args, **kwargs)
        row['returncode'] = result.returncode
        assert row['dispatch_count'] == 1
        row['output_path'] = str(result_path)
        row['output'] = pin(owned_file(result_path))
        if row['kind'] == 'fixed_assembler_oracle':
            assert owned_file(source_path) == source_bytes
            row['stderr'] = pin(owned_file(stderr_path))
            object_rows[str(directory)] = {'basename': command[-1], 'output': row['output']}
        else:
            row['stdout'] = pin(result.stdout)
            row['stderr'] = pin(result.stderr)
        return result
    except BaseException as error:
        row['error'] = repr(error)
        row['returncode'] = getattr(error, 'returncode', None)
        raise
    finally:
        row['elapsed_ns'] = time.monotonic_ns() - row['started_monotonic_ns']
        pending = None
        (OUTPUT / 'calls.json').write_text(json.dumps(records, indent=2, sort_keys=True) + '\n')

class Result(unittest.TextTestResult):
    def startTest(self, test):
        global active_test
        active_test = test.id()
        super().startTest(test)
    def stopTest(self, test):
        global active_test
        super().stopTest(test)
        active_test = None

subprocess.run = observed_run
sys.addaudithook(audit)
started = time.monotonic_ns()
stream = io.StringIO()
result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=Result).run(
    unittest.defaultTestLoader.loadTestsFromNames(TESTS))
(OUTPUT / 'tests.log').write_text(stream.getvalue())
after_sources = {name: file_pin(SOURCE / name) for name in NAMES}
after_tools = {name: file_pin(name) for name in tool_names}
summary = {
    'schema': 'hepta.audit.canonical-constructor-host-oracle-observation.v1',
    'head': HEAD, 'tree': TREE, 'source': str(SOURCE), 'observer_metadata_git_reads': metadata,
    'tests': TESTS, 'tests_run': result.testsRun, 'failures': len(result.failures),
    'errors': len(result.errors), 'skips': len(result.skipped), 'successful': result.wasSuccessful(),
    'elapsed_ns': time.monotonic_ns() - started, 'host_tool_process_calls': len(records),
    'host_tool_counts': {kind: sum(row['kind'] == kind for row in records)
                         for kind in ('fixed_assembler_oracle', 'fixed_object_text_reader')},
    'blocked_events': blocked, 'tool_pins': tool_pins,
    'tools_unchanged': all(after_tools[name] == {key: tool_pins[name][key] for key in ('bytes', 'sha256')} for name in tool_names),
    'admitted_assembly_inputs': {name: pin(raw) for name, raw in expected_sources.items()},
    'source_pins': before_sources, 'source_pins_unchanged': before_sources == after_sources,
    'whole_test_is_pure_memory': False, 'whole_test_is_process_free': False,
    'system_assembly_oracle_used': True, 'generated_objects_used_only_as_data': True,
    'generated_hia_workload_executed': False, 'native_production_qualified': False,
    'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
    'other_child_dispatch_refused': True, 'native_image_ctypes_and_mmap_entry_refused_during_tests': True,
    'original_assembler_timeout_seconds': 20, 'original_objcopy_timeout_seconds': None,
    'stdout_caveat': 'Assembler stdout remains DEVNULL as in the original helper; its discarded bytes are not assigned a fabricated hash. Object outputs and stderr are hashed.',
}
(OUTPUT / 'summary.json').write_text(json.dumps(summary, indent=2, sort_keys=True) + '\n')
print(stream.getvalue())
print(json.dumps({key: summary[key] for key in ('tests_run', 'failures', 'errors', 'skips', 'successful', 'host_tool_process_calls', 'host_tool_counts', 'blocked_events', 'source_pins_unchanged')}, sort_keys=True))
raise SystemExit(0 if result.wasSuccessful() and not blocked and summary['source_pins_unchanged'] and summary['tools_unchanged'] else 1)
