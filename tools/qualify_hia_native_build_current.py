"""Run the complete current build-coordinator caller and custody domains.

The original 114 method identities are fixed independently of discovery. Two
preexisting current caller updates are declared explicitly. The production
functions and native transport are never replaced by this observer. This gate
does not claim a complete cold release or an installed default wheel.
"""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack, contextmanager
from hashlib import sha1, sha256
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
import unittest

ROOT = Path(__file__).absolute().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from hepta.hia_current_checker_sources import SourceSnapshot, read_source_record
from hepta.hia_native_build_native import NativeBuild, SELECTOR, SOURCE
from hepta.hia_native_build_selection import (
    SOURCE_FILES, active_native_build, _admit, _verify,
)

_EXECUTED_PATH = Path(__file__).absolute()
_EXECUTED_RECORD = read_source_record(_EXECUTED_PATH)
FIXTURE = 'tests/fixtures/hia_native_build_current_callers_v1.json'
FIXTURE_SHA256 = 'a764ca1836af482128476c2e2d00f0a1d0f02533590140eb21764c267a1668d3'
PUBLIC_ENTRIES = (
    '_implementation_hash', 'validate_block_layout_plan', 'emit_program_machine',
    '_inspect_object', '_read_artifact', '_run_logged', '_host',
    'compile_program_machine', 'build_program_machine',
    '_emit_program_machine_with_encoding',
)
AUTHOR_INPUTS = (
    'tools/hia_native_build_policy.py', 'tools/hia_native_build_language.py',
    'tools/hia_native_build_function.py', 'tools/hia_native_build_control.py',
    'tools/hia_native_build_engine.py', 'tools/hia_native_build_table.py',
    'tools/generate_hia_native_build.py', 'tools/generate_hia_native_build_foreign.py',
    'tools/qualify_hia_native_build_current.py', FIXTURE,
)
CONTROL_MODULES = (
    'tests.test_hia_native_build_current_protocol',
    'tests.test_hia_native_build_current_selection',
)
CONTROL_METHODS = 21
BINDING_CONTROL_MODULE = 'tests.test_hia_native_build_current_binding'
BINDING_CONTROL_METHODS = 6
COMPILER_ENV = 'HEPTA_NATIVE_BUILD_CURRENT_COMPILER'
RECEIPT_ENV = 'HEPTA_NATIVE_BUILD_CURRENT_COMPILE_RECEIPT'


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('duplicate current native-build qualification field')
        result[key] = value
    return result


def _decoded(raw):
    return json.loads(raw, object_pairs_hook=_pairs)


def _executed_unchanged():
    if (Path(__file__).absolute() != _EXECUTED_PATH
            or read_source_record(_EXECUTED_PATH) != _EXECUTED_RECORD):
        raise ValueError('executing current native-build qualifier source changed')


def _git(*arguments):
    environment = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_NO_REPLACE_OBJECTS='1')
    result = subprocess.run(['git', '--no-replace-objects', '-C', str(ROOT), *arguments],
                            capture_output=True, env=environment, timeout=30)
    if result.returncode or result.stderr:
        raise ValueError('cannot read the actual current native-build Git identity')
    return result.stdout


def _git_state(expected_head):
    if (type(expected_head) is not str or len(expected_head) != 40
            or any(character not in '0123456789abcdef' for character in expected_head)):
        raise ValueError('current native-build binding requires a complete fixed Git head')
    if (_git('rev-parse', '--show-object-format') != b'sha1\n'
            or _git('rev-parse', '--show-toplevel').rstrip(b'\n').decode() != str(ROOT)
            or _git('rev-parse', 'HEAD') != (expected_head + '\n').encode()
            or _git('status', '--porcelain=v1', '--untracked-files=no')):
        raise ValueError('current native-build source is not the clean expected Git head')
    tree = _git('rev-parse', 'HEAD^{tree}').strip().decode('ascii')
    raw = _git('ls-tree', '-rz', '--full-tree', 'HEAD')
    entries = {}
    for row in raw.split(b'\0'):
        if not row:
            continue
        metadata, name = row.split(b'\t', 1)
        mode, kind, identity = metadata.decode('ascii').split(' ')
        name = name.decode('utf-8')
        if name in entries:
            raise ValueError('duplicate current native-build Git path')
        entries[name] = (mode, kind, identity)
    return tree, raw, entries


def _git_record(name, record, entries):
    raw, mode = record
    blob = sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    expected_mode = '100755' if mode & 0o111 else '100644'
    if entries.get(name) != (expected_mode, 'blob', blob):
        raise ValueError('physical native-build input differs from the expected Git blob: ' + name)
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(), 'mode': mode,
            'git_blob': blob, 'git_mode': expected_mode}


@contextmanager
def current_build_binding(manifest_path, *, expected_head, compiler, compile_receipt):
    """Hold actual current Git, source, compiler, receipt and executable bytes.

    The three file arguments are paths, never caller-supplied decoded records.
    No active build scope is retained across the caller's tests. The yielded
    dictionary has no PASS field; source_bytes_modes_stable becomes true only
    after the context's complete physical terminal checks succeed.
    """
    _executed_unchanged()
    tree, tree_raw, entries = _git_state(expected_head)
    snapshot = SourceSnapshot(SOURCE_FILES)
    if snapshot.root != ROOT:
        raise ValueError('native-build checker belongs to another repository')
    held = {ROOT / name: (raw, snapshot.modes[name])
            for name, raw in snapshot.raw.items()}
    if any(Path(path) != ROOT / name for path, name in snapshot.physical.items()):
        raise ValueError('final source binding cannot substitute installed package resources')
    # Capture every repository Python producer, including lazy author imports.
    # The native policy inputs retain their actual declared role inventory.
    names = {name for name, entry in entries.items()
             if name.startswith(('hepta/', 'tools/')) and name.endswith('.py')}
    names.update(AUTHOR_INPUTS)
    names.update(('pyproject.toml', 'MANIFEST.in',
                  BINDING_CONTROL_MODULE.replace('.', '/') + '.py',
                  *(name.replace('.', '/') + '.py' for name in CONTROL_MODULES)))
    for name in sorted(names):
        path = ROOT / name
        record = read_source_record(path)
        if path in held and record != held[path]:
            raise ValueError('producer changed while entering current native-build binding')
        held[path] = record
    fixture_raw = held[ROOT / FIXTURE][0]
    if sha256(fixture_raw).hexdigest() != FIXTURE_SHA256:
        raise ValueError('current native-build caller authority differs')
    fixture = _decoded(fixture_raw)
    for name, digest in fixture['current_source_pins'].items():
        path = ROOT / name
        record = read_source_record(path)
        if sha256(record[0]).hexdigest() != digest:
            raise ValueError('current native-build caller input differs: ' + name)
        held[path] = record
    source_files = {str(path.relative_to(ROOT)): _git_record(str(path.relative_to(ROOT)), value, entries)
                    for path, value in sorted(held.items())}
    manifest_path = Path(manifest_path).absolute()
    compiler_path = Path(compiler).absolute()
    receipt_path = Path(compile_receipt).absolute()
    admission = _admit(manifest_path)
    for path, record in admission.physical:
        if path in held and held[path] != record:
            raise ValueError('native-build admission changed an already captured source')
        held[path] = record
    held[compiler_path] = read_source_record(compiler_path)
    held[receipt_path] = read_source_record(receipt_path)
    manifest = _decoded(held[manifest_path][0])
    if sha256(held[compiler_path][0]).hexdigest() != manifest['compiler_sha256']:
        raise ValueError('native-build compiler differs from the actual component manifest')
    reader_name = 'tools.build_hia_core_json_bytes'
    reader_path = ROOT / 'tools/build_hia_core_json_bytes.py'
    reader_raw = held[reader_path][0]
    reader = importlib.import_module(reader_name)
    expected_code = next(value for value in compile(reader_raw, str(reader_path), 'exec',
                         dont_inherit=True, optimize=sys.flags.optimize).co_consts
                         if hasattr(value, 'co_name') and value.co_name == 'admit_compile_receipt')
    receipt_validator = reader.admit_compile_receipt
    def reader_unchanged():
        if (sys.modules.get(reader_name) is not reader
                or Path(reader.__file__).absolute() != reader_path
                or reader.admit_compile_receipt is not receipt_validator
                or receipt_validator.__code__ != expected_code
                or receipt_validator.__globals__.get('sha256') is not sha256):
            raise ValueError('executing native-build compile receipt reader differs')
    reader_unchanged()
    receipt_validator(_decoded(held[receipt_path][0]), compiler_bytes=held[compiler_path][0],
                      source_bytes=held[Path(SOURCE).absolute()][0],
                      image_bytes=held[manifest_path.parent / manifest['image_path']][0])
    result = {
        'schema': 'hepta.hia.native-build-current-source-binding.v1',
        'source_head': expected_head, 'source_tree': tree,
        'source_bytes_modes_stable': False,
        'source_capture_scope': 'current runtime roles and all tracked package/tool Python producers',
        'source_files': source_files,
        'manifest_path': str(manifest_path),
        'manifest_pin': {'bytes': len(held[manifest_path][0]),
                         'sha256': sha256(held[manifest_path][0]).hexdigest()},
        'compiler_pin': {'bytes': len(held[compiler_path][0]),
                         'sha256': sha256(held[compiler_path][0]).hexdigest()},
        'compile_receipt_pin': {'bytes': len(held[receipt_path][0]),
                               'sha256': sha256(held[receipt_path][0]).hexdigest()},
        'manifest': manifest,
        'whole_native_cold_qualified': False,
    }
    sealed = json.dumps(result, sort_keys=True, separators=(',', ':'))
    if _git_state(expected_head)[:2] != (tree, tree_raw):
        raise ValueError('native-build Git tree changed before the bound operation')
    snapshot.check()
    _verify(admission)
    if any(read_source_record(path) != value for path, value in held.items()):
        raise ValueError('native-build input changed before the bound operation')
    try:
        yield result
    finally:
        if json.dumps(result, sort_keys=True, separators=(',', ':')) != sealed:
            raise ValueError('caller mutated the current native-build source binding')
        if _git_state(expected_head)[:2] != (tree, tree_raw):
            raise ValueError('native-build Git tree changed during the bound operation')
        reader_unchanged()
        snapshot.check()
        _verify(admission)
        _executed_unchanged()
        if any(read_source_record(path) != value for path, value in held.items()):
            raise ValueError('native-build source, compiler, receipt or executable changed')
        result['source_bytes_modes_stable'] = True


def _flat(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from _flat(item)
        else:
            yield item.id()


@contextmanager
def _observe_preparations(manifest, counts):
    """Observe only the actual transport entry; do not trace AST/source reads."""
    monitoring = getattr(sys, 'monitoring', None)
    if monitoring is None:
        raise RuntimeError('current qualification requires interpreter code-local monitoring')
    available = [number for number in (3, 4, 5, 2, 1, 0)
                 if monitoring.get_tool(number) is None]
    if not available:
        raise RuntimeError('no independent interpreter monitoring slot is available')
    number = available[0]
    code = NativeBuild.prepare.__code__
    def observed(actual, offset):
        frame = sys._getframe(1)
        if actual is not code or frame.f_code is not code:
            raise AssertionError('native build observer did not receive its actual invocation')
        name = frame.f_locals['name']
        owner = frame.f_locals['self']
        if (type(owner) is not NativeBuild or owner.image_sha256 != manifest['image_sha256']
                or owner.admitted_source_sha256 != manifest['source_sha256']):
            raise AssertionError('caller used a different native build image or source')
        if type(name) is str:
            counts[name] += 1
    monitoring.use_tool_id(number, 'hia-current-native-build-qualification')
    try:
        monitoring.register_callback(number, monitoring.events.PY_START, observed)
        monitoring.set_local_events(number, code, monitoring.events.PY_START)
        try:
            yield
        finally:
            monitoring.set_local_events(number, code, 0)
    finally:
        monitoring.register_callback(number, monitoring.events.PY_START, None)
        monitoring.free_tool_id(number)


def _suite(modules, expected, path):
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromNames(modules)
    planned = list(_flat(suite))
    if loader.errors or planned != expected:
        raise ValueError('complete caller discovery differs from its fixed method inventory')
    for name in modules:
        module = sys.modules[name]
        if Path(module.__file__).absolute() != ROOT / (name.replace('.', '/') + '.py'):
            raise ValueError('caller was imported from another physical source root')
    row = {'planned': planned, 'started': [], 'stopped': [], 'passed': False}
    class Result(unittest.TextTestResult):
        def startTest(self, test):
            row['started'].append(test.id())
            super().startTest(test)
        def stopTest(self, test):
            row['stopped'].append(test.id())
            super().stopTest(test)
    before = time.monotonic()
    with path.open('w') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=Result).run(suite)
    row['elapsed_seconds'] = time.monotonic() - before
    row['actual'] = result.testsRun
    row['counts'] = {key: len(getattr(result, key)) for key in (
        'errors', 'failures', 'skipped', 'expectedFailures', 'unexpectedSuccesses')}
    row['errors'] = [(test.id(), detail) for test, detail in result.errors]
    row['failures'] = [(test.id(), detail) for test, detail in result.failures]
    row['passed'] = (result.testsRun == len(expected) and row['started'] == expected
                     and row['stopped'] == expected and not any(row['counts'].values()))
    return row


def qualify(manifest_path, output, *, expected_head, compiler, compile_receipt):
    _executed_unchanged()
    output = Path(output).absolute()
    output.mkdir(mode=0o700, exist_ok=False)
    report = {'schema': 'hepta.hia.native-build-current-qualification.v1', 'passed': False,
              'scope': 'current-public-original114-ids-and-current21-controls',
              'original_byte_identical114_claimed': False,
              'whole_native_cold_qualified': False, 'installed_default_wheel_qualified': False,
              'production_entry_replacement_by_observer': False}
    start = time.monotonic()
    held = {}
    snapshot = None
    previous_selectors = {name: value for name, value in os.environ.items()
                          if name.startswith('HEPTA_HIA_') and name.endswith('_MANIFEST')}
    previous_component_inputs = {name: os.environ.get(name) for name in (COMPILER_ENV, RECEIPT_ENV)}
    qualified_selectors = None
    counts = Counter()
    binding_stack = ExitStack()
    source_binding = None
    try:
        source_binding = binding_stack.enter_context(current_build_binding(
            manifest_path, expected_head=expected_head, compiler=compiler,
            compile_receipt=compile_receipt))
        os.environ[COMPILER_ENV] = str(Path(compiler).absolute())
        os.environ[RECEIPT_ENV] = str(Path(compile_receipt).absolute())
        fixture_raw = read_source_record(ROOT / FIXTURE)
        if sha256(fixture_raw[0]).hexdigest() != FIXTURE_SHA256:
            raise ValueError('current caller authority identity differs')
        fixture = _decoded(fixture_raw[0])
        if (fixture['schema'] != 'hepta.hia.native-build-current-callers.v1'
                or len(fixture['expected_ids']) != 114
                or len(set(fixture['expected_ids'])) != 114):
            raise ValueError('current caller authority does not declare the full 114 methods')
        modules = fixture['modules']
        if any(name in sys.modules for name in (*modules, *CONTROL_MODULES, BINDING_CONTROL_MODULE)):
            raise ValueError('qualification requires its own first import of the fixed caller modules')
        for name in (*AUTHOR_INPUTS, *fixture['current_source_pins'],
                     BINDING_CONTROL_MODULE.replace('.', '/') + '.py',
                     *(name.replace('.', '/') + '.py' for name in CONTROL_MODULES)):
            path = ROOT / name
            held[path] = read_source_record(path)
        for name, expected in fixture['current_source_pins'].items():
            if sha256(held[ROOT / name][0]).hexdigest() != expected:
                raise ValueError('current caller whole-file identity differs: ' + name)
        manifest_path = Path(manifest_path).absolute()
        held[manifest_path] = read_source_record(manifest_path)
        manifest = _decoded(held[manifest_path][0])
        if set(manifest) != {'schema', 'source_sha256', 'image_path', 'image_sha256', 'compiler_sha256'}:
            raise ValueError('native build component manifest fields differ')
        image_name = manifest['image_path']
        if type(image_name) is not str or Path(image_name).name != image_name:
            raise ValueError('native build component image must be an adjacent basename')
        image_path = manifest_path.parent / image_name
        held[image_path] = read_source_record(image_path)
        if sha256(held[image_path][0]).hexdigest() != manifest['image_sha256']:
            raise ValueError('native build component image differs before use')
        os.environ[SELECTOR] = str(manifest_path)
        qualified_selectors = {name: value for name, value in os.environ.items()
                               if name.startswith('HEPTA_HIA_') and name.endswith('_MANIFEST')}
        snapshot = SourceSnapshot(SOURCE_FILES)
        from hepta import hia_program_native as public
        public_entries = {name: getattr(public, name) for name in PUBLIC_ENTRIES}
        if active_native_build() is not None:
            raise ValueError('qualification cannot inherit an active build call')
        report['current_method_updates'] = fixture['current_method_updates']
        report['caller_source_pins'] = fixture['current_source_pins']
        report['manifest'] = manifest
        report['manifest_path'] = str(manifest_path)
        with _observe_preparations(manifest, counts):
            report['current114'] = _suite(modules, fixture['expected_ids'], output / 'current114.stderr.log')
        control_loader = unittest.TestLoader()
        control_ids = list(_flat(control_loader.loadTestsFromNames(CONTROL_MODULES)))
        if control_loader.errors or len(control_ids) != CONTROL_METHODS:
            raise ValueError('complete current control discovery differs')
        report['controls21'] = _suite(CONTROL_MODULES, control_ids, output / 'controls21.stderr.log')
        binding_loader = unittest.TestLoader()
        binding_ids = list(_flat(binding_loader.loadTestsFromName(BINDING_CONTROL_MODULE)))
        if binding_loader.errors or len(binding_ids) != BINDING_CONTROL_METHODS:
            raise ValueError('complete current Git/source binding control discovery differs')
        report['binding_controls6'] = _suite((BINDING_CONTROL_MODULE,), binding_ids,
                                            output / 'binding-controls6.stderr.log')
        report['native_operation_counts'] = dict(counts)
        report['public_entries_unchanged'] = all(getattr(public, name) is entry
                                                 for name, entry in public_entries.items())
        if active_native_build() is not None:
            raise ValueError('native build context was not restored')
        report['passed'] = (report['current114']['passed'] and report['controls21']['passed']
                             and report['binding_controls6']['passed']
                             and report['public_entries_unchanged']
                             and all(counts[name] > 0 for name in PUBLIC_ENTRIES))
    except BaseException:
        report['error'] = traceback.format_exc()
    finally:
        try:
            if snapshot is not None:
                snapshot.check()
                report['production_source_identity'] = snapshot._identity
            if any(read_source_record(path) != value for path, value in held.items()):
                raise ValueError('physical qualifier, caller, manifest, image or author input changed')
            if qualified_selectors is not None and qualified_selectors != {
                    name: value for name, value in os.environ.items()
                    if name.startswith('HEPTA_HIA_') and name.endswith('_MANIFEST')}:
                raise ValueError('qualified native selector environment changed')
            if source_binding is not None and (
                    os.environ.get(COMPILER_ENV) != str(Path(compiler).absolute())
                    or os.environ.get(RECEIPT_ENV) != str(Path(compile_receipt).absolute())):
                raise ValueError('qualified compiler or receipt environment changed')
            _executed_unchanged()
            binding_stack.close()
            if source_binding is None or source_binding['source_bytes_modes_stable'] is not True:
                raise ValueError('complete current native-build source binding did not finish')
            report.update({key: source_binding[key] for key in (
                'source_head', 'source_tree', 'source_bytes_modes_stable',
                'manifest_pin', 'source_files')})
            report['source_binding'] = source_binding
            report['source_inputs_unchanged'] = True
        except BaseException:
            report['passed'] = False
            report['terminal_error'] = traceback.format_exc()
        finally:
            # An earlier terminal failure still releases and checks a binding
            # that had entered successfully. Its failure cannot retain PASS.
            try:
                binding_stack.close()
            except BaseException:
                report['passed'] = False
                report['binding_terminal_error'] = traceback.format_exc()
            for name in tuple(os.environ):
                if name.startswith('HEPTA_HIA_') and name.endswith('_MANIFEST'):
                    os.environ.pop(name)
            os.environ.update(previous_selectors)
            for name, value in previous_component_inputs.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value
        report['elapsed_seconds'] = time.monotonic() - start
        report['input_pins'] = {str(path): {'bytes': len(value[0]),
            'sha256': sha256(value[0]).hexdigest(), 'mode': value[1]} for path, value in held.items()}
        temporary = output / 'qualification.pending.json'
        temporary.write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
        os.replace(temporary, output / 'qualification.json')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--head', required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--compile-receipt', type=Path, required=True)
    args = parser.parse_args()
    report = qualify(args.manifest, args.output, expected_head=args.head,
                     compiler=args.compiler, compile_receipt=args.compile_receipt)
    print(json.dumps({key: report[key] for key in ('schema', 'passed', 'scope', 'elapsed_seconds')}))
    raise SystemExit(0 if report['passed'] else 1)


if __name__ == '__main__':
    main()
