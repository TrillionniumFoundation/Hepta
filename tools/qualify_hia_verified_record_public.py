"""Exercise the native record through an isolated, ordinary public import.

This is a staged installation integration gate, not a new distribution or an
activation switch. The source reference and native command wheel are untouched.
The staged package retains the current verifier/decoder/runtime providers; this
gate qualifies only their public integration with the compiled record owner.
"""
from __future__ import annotations

import argparse
import ast
import copy
import dataclasses
import hashlib
import importlib
import importlib.util
import io
import json
import os
from pathlib import Path
import pickle
import subprocess
import sys
import time
import traceback
import types
import unittest

REFERENCE_SHA = '9ecd0fbdec86f5245d0dd7afeee94bfc1e7c55c2596f3bb7bea1077a2f5ba82d'
MODULE = 'hepta/hia_program.py'
TESTS = 'tests/test_hia_program.py'
PROTOCOL_NAMES = frozenset((
    '__init__', '__repr__', '__eq__', '__hash__', '__setattr__', '__delattr__',
    '_dataclass_getstate', '_dataclass_setstate', '_replace', 'canonical_json',
    'sha256', 'input_sha256', 'as_dict', 'scalar_entrypoints',
    'normalization_report', 'report',
))


def pin(path):
    raw = Path(path).read_bytes()
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def save(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')


def package_snapshot(root):
    return {p.relative_to(root).as_posix(): pin(p)
            for p in sorted((root / 'hepta').rglob('*')) if p.is_file()}


def stage_package(root, output, extension=None, *, reference_source=None):
    """Stage the fixed original oracle or the current providers with native record."""
    from tools.hia_verified_record_reference import resolve_reference, require_current_record
    reference_source = resolve_reference(root, reference_source)
    reference_raw = reference_source.read_bytes()
    current_raw = (root / MODULE).read_bytes()
    require_current_record(current_raw, reference_raw)
    output.mkdir(mode=0o700)
    files = sorted((root / 'hepta').rglob('*.py'))
    for source in files:
        if source.is_symlink() or not source.is_file():
            raise ValueError('staging requires ordinary Python source files')
        destination = output / source.relative_to(root)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open('xb') as stream:
            stream.write(source.read_bytes())
    if extension is not None:
        source = current_raw
        tree = ast.parse(source)
        candidates = [node for node in tree.body
                      if isinstance(node, ast.ClassDef) and node.name == 'VerifiedProgram']
        if len(candidates) != 1:
            raise AssertionError('expected one public record class definition')
        record = candidates[0]
        first = min([record.lineno, *[node.lineno for node in record.decorator_list]]) - 1
        lines = source.decode().splitlines(keepends=True)
        # A fresh PEP 489 module state on each execution preserves the original
        # class-identity transition before the existing reload guard refuses it.
        replacement = (
            'import importlib.util as _record_import\n'
            'from pathlib import Path as _RecordPath\n'
            '_record_spec = _record_import.spec_from_file_location(\n'
            "    'hepta._hia_verified_record_mechanical',\n"
            f'    _RecordPath(__file__).with_name({extension.name!r}))\n'
            '_record_native = _record_import.module_from_spec(_record_spec)\n'
            '_record_spec.loader.exec_module(_record_native)\n'
            'VerifiedProgram = _record_native.VerifiedProgram\n'
            '_record_native.bind_payload_globals(globals(), _decode.__builtins__)\n'
        )
        text = ''.join(lines[:first]) + replacement + ''.join(lines[record.end_lineno:])
        if any(isinstance(node, ast.ClassDef) and node.name == 'VerifiedProgram'
               for node in ast.walk(ast.parse(text))):
            raise AssertionError('old record class survived staged replacement')
        (output / MODULE).write_text(text)
        with (output / 'hepta' / extension.name).open('xb') as stream:
            stream.write(extension.read_bytes())
    else:
        (output / MODULE).write_bytes(reference_raw)
    if reference_source.read_bytes() != reference_raw or (root / MODULE).read_bytes() != current_raw:
        raise AssertionError('record staging inputs changed')
    return package_snapshot(output)


def child(stage, lane, test_source, expected_image, destination):
    stage = stage.resolve(strict=True)
    if not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        raise AssertionError('public import child must use -I -B')
    if any(name == 'hepta' or name.startswith('hepta.') for name in sys.modules):
        raise AssertionError('public package was already imported')
    sys.path.insert(0, str(stage))
    report = {'schema': 'hepta.verified-record-staged-public-child.v1',
              'lane': lane, 'passed': False, 'python': sys.version, 'observations': {},
              'module_files': {}, 'record_python_body_calls': [], 'unittest': {}}
    save(destination, report)
    from hepta.hia_program import VerifiedProgram, verify_program, verify_core
    import hepta.hia_program as program
    from hepta.hia_program_runtime import execute_program
    record_types = [VerifiedProgram]
    observations = report['observations']

    def observe(label, function):
        try:
            observations[label] = {'value': function()}
        except BaseException as error:
            observations[label] = {'error': {'type': type(error).__name__, 'args': list(error.args)}}

    def profile(frame, event, argument):
        if (event == 'call' and frame.f_code.co_name in PROTOCOL_NAMES
                and isinstance(frame.f_locals.get('self'), tuple(record_types))):
            report['record_python_body_calls'].append({
                'name': frame.f_code.co_name, 'filename': frame.f_code.co_filename})

    def imported_paths():
        result = {}
        for name, module in sorted(sys.modules.items()):
            if name != 'hepta' and not name.startswith('hepta.'):
                continue
            filename = getattr(module, '__file__', None)
            if filename is None:
                raise AssertionError('unexpected nonphysical public module: ' + name)
            path = Path(filename).resolve(strict=True)
            if not path.is_relative_to(stage):
                raise AssertionError('public package escaped its staged installation: ' + name)
            result[name] = {'path': path.relative_to(stage).as_posix(), **pin(path)}
            for package_path in getattr(module, '__path__', ()):
                if not Path(package_path).resolve(strict=True).is_relative_to(stage):
                    raise AssertionError('public package namespace escaped staging')
        return result

    try:
        methods = {name: value.fget if isinstance(value, property) else value
                   for name, value in vars(VerifiedProgram).items()
                   if name in PROTOCOL_NAMES or name in ('__getstate__', '__setstate__', '__replace__')}
        report['record_implementation'] = {name: type(value).__name__ for name, value in methods.items()}
        if lane == 'native':
            if not methods or any(isinstance(value, types.FunctionType) for value in methods.values()):
                raise AssertionError('native public class retains a Python method body')
            image = program._record_native.policy_image()
            report['embedded_image'] = {'bytes': len(image), 'sha256': hashlib.sha256(image).hexdigest()}
            if report['embedded_image']['sha256'] != expected_image:
                raise AssertionError('public import loaded a different record image')
        else:
            if any(not isinstance(value, types.FunctionType) for value in methods.values()):
                raise AssertionError('reference public class is not the original implementation')
        spec = importlib.util.spec_from_file_location('staged_original_program_tests', test_source)
        original_tests = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(original_tests)
        suite = unittest.defaultTestLoader.loadTestsFromModule(original_tests)
        def test_ids(test):
            if isinstance(test, unittest.TestSuite):
                return [name for nested in test for name in test_ids(nested)]
            return [test.id()]
        ids = test_ids(suite)
        transcript = io.StringIO()
        sys.setprofile(profile)
        try:
            result = unittest.TextTestRunner(stream=transcript, verbosity=2).run(suite)
            report['unittest'] = {
                'test_ids': ids, 'run': result.testsRun,
                'skipped': [[test.id(), reason] for test, reason in result.skipped],
                'failures': [[test.id(), text] for test, text in result.failures],
                'errors': [[test.id(), text] for test, text in result.errors],
                'expected_failures': [[test.id(), text] for test, text in result.expectedFailures],
                'unexpected_successes': [test.id() for test in result.unexpectedSuccesses],
                'successful': result.wasSuccessful(), 'transcript': transcript.getvalue(),
            }
            if not result.wasSuccessful() or result.testsRun != len(ids) or result.skipped:
                raise AssertionError('unchanged original public tests did not all pass')
            fixture = original_tests.m(original_tests.f('value', [], ['u32'], [], [
                original_tests.b('entry', [], [original_tests.c('x', 'u32', 7)], original_tests.ret('x'))]))
            checked = verify_program(fixture)
            if type(checked) is not VerifiedProgram:
                raise AssertionError('verify_program did not construct the imported public class')
            observations['public_identity'] = {
                'module': VerifiedProgram.__module__, 'qualname': VerifiedProgram.__qualname__,
                'dataclass': dataclasses.is_dataclass(VerifiedProgram),
                'fields': [field.name for field in dataclasses.fields(VerifiedProgram)],
                'slots': list(VerifiedProgram.__slots__), 'match_args': list(VerifiedProgram.__match_args__),
                'same_module_class': program.VerifiedProgram is VerifiedProgram,
                'verify_core_alias': verify_core is verify_program,
                'verify_core_type': type(verify_core(fixture)) is VerifiedProgram,
                'replace_present': hasattr(VerifiedProgram, '__replace__'),
            }
            observations['real_verification'] = {
                'as_dict': checked.as_dict(), 'report': checked.report(),
                'normalization': checked.normalization_report,
                'canonical_json': checked.canonical_json, 'sha256': checked.sha256,
                'input_sha256': checked.input_sha256, 'scalar': sorted(checked.scalar_entrypoints),
                'runtime_result': execute_program(checked, 'value', [])['result'],
            }
            composite = dict(fixture, schema=program.COMPOSITE_SCHEMA, types=[])
            structured = verify_program(composite)
            observations['structured_return'] = {
                'same_type': type(structured) is VerifiedProgram,
                'has_input': structured.structured_bytes is not None,
                'normalization': structured.normalization_report, 'report': structured.report(),
                'reverified': verify_program(structured) == structured,
            }
            for name, forged in (
                ('forged-malformed', VerifiedProgram(b'{}')),
                ('forged-structured-mismatch', VerifiedProgram(checked.canonical_bytes, b'{}')),
                ('forged-structured-core-mismatch', VerifiedProgram(checked.canonical_bytes, structured.structured_bytes)),
                ('forged-structured-type', VerifiedProgram(checked.canonical_bytes, bytearray(b'{}'))),
            ):
                observe(name, lambda forged=forged: verify_program(forged))
                if 'error' not in observations[name]:
                    raise AssertionError('public constructor bypassed real verification')
            observations['pickle'] = []
            shared = [b'public', {'nested': [1, 2]}]
            aliased = VerifiedProgram(shared, shared)
            for protocol in range(pickle.HIGHEST_PROTOCOL + 1):
                restored = pickle.loads(pickle.dumps(aliased, protocol))
                observations['pickle'].append({
                    'protocol': protocol, 'same_type': type(restored) is VerifiedProgram,
                    'fields_equal': restored.canonical_bytes == shared,
                    'alias_preserved': restored.canonical_bytes is restored.structured_bytes,
                    'new_object': restored is not aliased,
                })
            observations['copy'] = []
            for copier in (copy.copy, copy.deepcopy):
                copied = copier(aliased)
                observations['copy'].append({
                    'name': copier.__name__, 'same_type': type(copied) is VerifiedProgram,
                    'fields_equal': copied.canonical_bytes == shared,
                    'same_field': copied.canonical_bytes is shared,
                    'alias_preserved': copied.canonical_bytes is copied.structured_bytes,
                    'new_object': copied is not aliased,
                })
            if hasattr(copy, 'replace'):
                replaced = copy.replace(checked, structured_bytes=b'changed')
                observations['copy_replace'] = {
                    'same_type': type(replaced) is VerifiedProgram,
                    'canonical_alias': replaced.canonical_bytes is checked.canonical_bytes,
                    'changed': replaced.structured_bytes.hex(), 'new_object': replaced is not checked}
                observe('replace-unknown', lambda: copy.replace(checked, extra=1))
            class Subclass(VerifiedProgram):
                pass
            Subclass.__name__ = Subclass.__qualname__ = 'PublicRecordSubclass'
            Subclass.__module__ = program.__name__
            program.PublicRecordSubclass = Subclass
            subclass = Subclass(canonical_bytes=checked.canonical_bytes)
            subclass_copy = pickle.loads(pickle.dumps(subclass))
            observations['subclass'] = {
                'same_type': type(subclass_copy) is Subclass,
                'fields_equal': subclass_copy == subclass,
                'verify_returns_base': type(verify_program(subclass)) is VerifiedProgram,
            }
            events = []
            original_decode = program.decode_internal_canonical
            def selected_decode(raw, **kwargs):
                events.append({'raw': raw.hex(), 'keywords': kwargs})
                return {'selected': True}
            program.decode_internal_canonical = selected_decode
            try:
                observations['public_decoder_rebinding'] = {'result': checked.as_dict(), 'events': events}
            finally:
                program.decode_internal_canonical = original_decode
            previous_builtins = program.__builtins__
            program.__builtins__ = {}
            try:
                observe('captured_builtins', lambda: sorted(checked.scalar_entrypoints))
            finally:
                program.__builtins__ = previous_builtins
            # The existing source loader deliberately refuses reload. Its class
            # definition executes first, so both lanes must change class identity
            # and then preserve the same refusal and old-object pickle failure.
            observe('reload', lambda: importlib.reload(program))
            if 'error' not in observations['reload']:
                raise AssertionError('existing fail-closed reload policy was bypassed')
            record_types.append(program.VerifiedProgram)
            observations['reload_class_changed'] = program.VerifiedProgram is not VerifiedProgram
            observe('old_pickle_after_reload', lambda: pickle.dumps(checked))
        finally:
            sys.setprofile(None)
        report['module_files'] = imported_paths()
        calls = report['record_python_body_calls']
        if (lane == 'native' and calls) or (lane == 'reference' and not calls):
            raise AssertionError('record body-call detection did not distinguish implementation owners')
        report.update(passed=True, record_python_body_call_count=len(calls),
                      staged_public_import_qualified=True,
                      default_distribution_activated=False,
                      retained_provider_implementations_replaced=False,
                      whole_program_native_qualified=False)
        save(destination, report)
    except BaseException as error:
        sys.setprofile(None)
        report.update(error=repr(error), traceback=traceback.format_exc())
        save(destination, report)
        raise


def qualify(root, extension, image, output, *, reference_source=None):
    root, extension, image = [path.resolve(strict=True) for path in (root, extension, image)]
    output = output.absolute()
    if output == root or output.is_relative_to(root):
        raise ValueError('public qualification output must be outside the source tree')
    from tools.hia_verified_record_reference import resolve_reference, require_current_record
    reference_source = resolve_reference(root, reference_source)
    reference_pin = pin(reference_source)
    require_current_record((root / MODULE).read_bytes(), reference_source.read_bytes())
    output.mkdir(mode=0o700, exist_ok=False)
    sources = {p.relative_to(root).as_posix(): pin(p)
               for p in sorted((root / 'hepta').rglob('*.py'))}
    source_inputs = {name: pin(root / name) for name in
                     (TESTS, 'tools/qualify_hia_verified_record_public.py',
                      'tools/hia_verified_record_reference.py')}
    artifact_inputs = {'extension': pin(extension), 'image': pin(image)}
    report = {'schema': 'hepta.verified-record-staged-public.v1', 'passed': False,
              'scope': 'STAGED_PUBLIC_RECORD_IMPORT_WITH_RETAINED_PROVIDERS',
              'source_package': sources, 'source_inputs': source_inputs,
              'reference_source': {'path': str(reference_source), **reference_pin},
              'artifact_inputs': artifact_inputs, 'stages': {}, 'children': {},
              'default_distribution_activated': False, 'native_command_wheel_modified': False,
              'original_source_modified': False, 'whole_program_native_qualified': False,
              'full_cold_qualified': False}
    report_path = output / 'report.json'
    save(report_path, report)
    environment = {key: value for key, value in os.environ.items()
                   if key not in ('PYTHONPATH', 'PYTHONHOME', 'PYTHONOPTIMIZE')
                   and not key.startswith('HEPTA_HIA_')}
    started = time.monotonic_ns()
    try:
        for lane in ('reference', 'native'):
            stage = output / (lane + '-site-packages')
            snapshot = stage_package(root, stage, extension if lane == 'native' else None,
                                     reference_source=reference_source)
            report['stages'][lane] = {'path': str(stage), 'files': snapshot}
            destination = output / (lane + '.json')
            command = [sys.executable, '-I', '-B', str(Path(__file__).resolve()),
                       '--child', str(stage), '--lane', lane, '--test-source', str(root / TESTS),
                       '--image-sha', artifact_inputs['image']['sha256'], '--child-output', str(destination)]
            with (output / (lane + '.stdout')).open('xb') as stdout, (output / (lane + '.stderr')).open('xb') as stderr:
                process = subprocess.run(command, cwd=output, env=environment, stdin=subprocess.DEVNULL,
                                         stdout=stdout, stderr=stderr, timeout=180)
            observed = json.loads(destination.read_text())
            report['children'][lane] = {'argv': command, 'returncode': process.returncode, 'report': observed}
            save(report_path, report)
            if process.returncode != 0 or observed.get('passed') is not True:
                raise AssertionError('staged public child failed: ' + lane)
            if package_snapshot(stage) != snapshot:
                raise AssertionError('staged installation changed during qualification')
        # A missing native owner must fail the ordinary import, with no old-class
        # fallback. Restore the staged bytes before the final identity check.
        native_stage = output / 'native-site-packages'
        installed_extension = native_stage / 'hepta' / extension.name
        moved_extension = output / ('held-' + extension.name)
        installed_extension.rename(moved_extension)
        try:
            command = [sys.executable, '-I', '-B', '-c',
                       'import sys; sys.path.insert(0, ' + repr(str(native_stage)) + '); '
                       'from hepta.hia_program import VerifiedProgram']
            refusal = subprocess.run(command, cwd=output, env=environment, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
            text = refusal.stderr.decode(errors='backslashreplace')
            report['missing_native_owner_control'] = {
                'argv': command, 'returncode': refusal.returncode,
                'stdout': refusal.stdout.decode(errors='backslashreplace'), 'stderr': text}
            if refusal.returncode == 0 or 'ImportError' not in text or extension.name not in text:
                raise AssertionError('missing native owner did not fail ordinary import')
        finally:
            moved_extension.rename(installed_extension)
        if package_snapshot(native_stage) != report['stages']['native']['files']:
            raise AssertionError('native stage changed after import refusal control')
        reference = report['children']['reference']['report']
        native = report['children']['native']['report']
        if reference['observations'] != native['observations']:
            report['mismatches'] = [key for key in sorted(set(reference['observations']) | set(native['observations']))
                                    if reference['observations'].get(key) != native['observations'].get(key)]
            raise AssertionError('public observations differ: ' + ', '.join(report['mismatches']))
        for key in ('test_ids', 'run', 'skipped', 'failures', 'errors', 'expected_failures', 'unexpected_successes', 'successful'):
            if reference['unittest'][key] != native['unittest'][key]:
                raise AssertionError('unchanged original public test results differ: ' + key)
        if sources != {p.relative_to(root).as_posix(): pin(p) for p in sorted((root / 'hepta').rglob('*.py'))}:
            raise AssertionError('source package changed during qualification')
        if source_inputs != {name: pin(root / name) for name in source_inputs}:
            raise AssertionError('public qualification source changed')
        if pin(reference_source) != reference_pin:
            raise AssertionError('unchanged original record oracle changed')
        if artifact_inputs != {'extension': pin(extension), 'image': pin(image)}:
            raise AssertionError('native record artifact changed')
        report.update(passed=True, public_observation_pairs=len(native['observations']),
                      original_public_tests_per_lane=native['unittest']['run'],
                      native_record_python_body_calls=0, source_and_artifacts_unchanged=True,
                      elapsed_ns=time.monotonic_ns()-started)
        save(report_path, report)
        print(json.dumps({key: report[key] for key in ('passed', 'public_observation_pairs',
                         'original_public_tests_per_lane', 'native_record_python_body_calls')}), flush=True)
        return report
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc())
        save(report_path, report)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'extension', 'image', 'output', 'child', 'test-source', 'child-output'):
        parser.add_argument('--' + name, type=Path)
    parser.add_argument('--reference-source', type=Path)
    parser.add_argument('--lane', choices=('reference', 'native'))
    parser.add_argument('--image-sha')
    args = parser.parse_args()
    if args.child is not None:
        if any(value is None for value in (args.lane, args.test_source, args.image_sha, args.child_output)):
            parser.error('child requires its lane, original tests, image hash and output')
        child(args.child, args.lane, args.test_source, args.image_sha, args.child_output)
    else:
        if any(value is None for value in (args.root, args.extension, args.image, args.output)):
            parser.error('qualification requires root, extension, image and output')
        qualify(args.root, args.extension, args.image, args.output,
                reference_source=args.reference_source)


if __name__ == '__main__':
    main()
