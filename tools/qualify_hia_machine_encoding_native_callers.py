"""Run complete selected Code callers with retained instruction encoders forbidden."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
import inspect
import json
import os
from pathlib import Path
import shutil
import sys
import time
import traceback
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

ORIGINAL_MODULES = (
    'tests.test_hia_machine_x64',
    'tests.test_hia_machine_plan',
    'tests.test_hia_machine_registers',
    'tests.test_hia_machine_leaf_registers',
    'tests.test_hia_agent_native_machine_choices',
)
COMPONENT_MODULES = ('tests.test_hia_machine_encoding_native',)


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


def strict_pass(result, loaded, executed):
    return bool(loaded and len(set(loaded)) == len(loaded) and loaded == executed
                and result.testsRun == len(loaded)
                and not any(getattr(result, name) for name in (
                    'failures', 'errors', 'skipped', 'expectedFailures', 'unexpectedSuccesses')))


def checked_release(directory, manifest, pin, expected_head):
    """Exercise both independent loaded-byte checks and fresh worker releases."""
    from tools.qualify_hia_scalar_calls_loaded import qualify
    from tools.qualify_hia_agent_scalar_call_execution import run_case

    options = dict(encoding_manifest=str(manifest), encoding_manifest_sha256=pin)
    loaded = qualify(directory / "loaded", expected_head, **options)
    if not loaded["ok"]:
        raise ValueError("loaded scalar checks failed: " + str(loaded.get("error")))
    identity = loaded["machine_encoding"]
    if identity["manifest_sha256"] != pin:
        raise ValueError("loaded scalar checks used a different encoder")
    result = {"head": expected_head, "machine_encoding": identity,
              "loaded_cases": [row["case"] for row in loaded["cases"]],
              "worker_cases": [], "runtime_mcp_qualified": False}
    for case in ("repeated", "depth4"):
        output = directory / ("worker-" + case)
        output.mkdir()
        worker = run_case(output, case, expected_head=expected_head, transport="worker", **options)
        if (worker.get("complete") is not True or worker.get("transport") != "worker"
                or worker.get("machine_encoding") != identity or not worker.get("acceptance_profile")
                or worker.get("released_lease_rejected") != "E_HIA_LEASE"):
            raise ValueError("incomplete checked encoder Worker release: " + case)
        result["worker_cases"].append(case)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument('--cold-report', type=Path)
    selection.add_argument('--development-manifest', type=Path)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--checked-release-head',
                        help='clean Git commit for loaded-byte and separate Worker checks (cold mode)')
    parser.add_argument('--source-builder-manifest', type=Path)
    parser.add_argument('--source-builder-manifest-sha256')
    args = parser.parse_args()
    head = args.checked_release_head
    if head is not None and args.cold_report is None:
        parser.error('--checked-release-head requires --cold-report')
    if args.cold_report is not None and os.environ.get('GITHUB_ACTIONS') == 'true':
        github_head = os.environ.get('GITHUB_SHA')
        if not github_head or (head is not None and head != github_head):
            parser.error('cold Actions qualification requires the current GITHUB_SHA')
        head = github_head
    builder = (args.source_builder_manifest, args.source_builder_manifest_sha256)
    if any(x is not None for x in builder) and (
            args.cold_report is None or any(x is None for x in builder)):
        parser.error('source-builder manifest and SHA256 require --cold-report together')
    directory = args.evidence.resolve()
    directory.mkdir(parents=True, exist_ok=False)
    from hepta import hia_machine_x64 as reference
    from hepta.hia_machine_encoding_native import SOURCE, SELECTOR, installed_machine_encoding, NativeMachineEncoding
    from tools.hia_selfhost_contract import CONTRACT_PATH, file_digests
    def source_pins():
        result = file_digests(ROOT)
        for name in (CONTRACT_PATH, 'tools/generate_hia_machine_encoding.py',
                     'tools/build_hia_machine_encoding.py', 'tools/qualify_hia_machine_encoding_native_callers.py',
                     'hepta/hia_machine_encoding_native.py', 'examples/hia_bootstrap/machine_encoding.hepta',
                     'tests/test_hia_machine_encoding_native.py', 'tests/test_hia_agent_checked_release.py'):
            result[name] = sha256((ROOT / name).read_bytes()).hexdigest()
        return result
    before = source_pins()
    report = {'schema': 'hepta.hia.machine-encoding-selected-callers.v1', 'status': 'STARTED',
              'scope': 'MATCHING_SOURCE_COLD_SELECTED_CALLERS' if args.cold_report else 'EXPLICIT_DEVELOPMENT_ONLY',
              'source_before': before, 'groups': [], 'retained_encoding_entries': [],
              'default_or_whole_stack_claimed': False, 'python': sys.version}
    started = time.monotonic()
    native_entries, per_test = Counter(), Counter()
    active_test = ['outside-test']
    original_encode = NativeMachineEncoding.encode
    def tracked(owner, command, **values):
        if hasattr(owner, 'image_sha256'):
            native_entries[command] += 1
            per_test[active_test[0]] += 1
        return original_encode(owner, command, **values)
    def forbidden(name):
        def fail(*args, **kwargs):
            report['retained_encoding_entries'].append(name)
            raise AssertionError('retained machine byte encoding entered: ' + name)
        return fail
    manifest_before = image_before = None
    try:
        if args.cold_report:
            from tools.build_hia_machine_encoding import build
            outer = json.loads(args.cold_report.read_bytes())
            nested = json.loads(Path(outer['nested_report']).read_bytes())
            manifest = build(directory / 'build', Path(nested['generations'][-1]['produced_image']),
                             args.cold_report, source_builder_manifest=builder[0],
                             source_builder_manifest_sha256=builder[1])
            if builder[0] is not None:
                record = json.loads((manifest.parent / 'build.json').read_bytes())
                receipt = (manifest.parent / 'native-source-builder/receipt.json').read_bytes()
                if (record.get('schema') != 'hepta.hia.machine-encoding-build.v2'
                        or record.get('bootstrap_compile_transport') != 'sealed-native-source-cli'
                        or record.get('source_builder_manifest_sha256') != builder[1]
                        or record.get('source_builder_receipt_sha256') != sha256(receipt).hexdigest()
                        or record.get('native_compile_receipt') != json.loads(receipt)
                        or record.get('manifest') != json.loads(manifest.read_bytes())
                        or type(record.get('python_compiler_children_started')) is not int
                        or record['python_compiler_children_started'] != 0):
                    raise ValueError('selected source-builder receipt differs')
                report.update(bootstrap_compile_transport=record['bootstrap_compile_transport'],
                              source_builder_manifest_sha256=builder[1],
                              source_builder_receipt_sha256=sha256(receipt).hexdigest(),
                              python_compiler_children_started=0)
        else:
            original_manifest = args.development_manifest.resolve(strict=True)
            raw = original_manifest.read_bytes()
            value = json.loads(raw)
            original_image = original_manifest.parent / value['image_path']
            bundle = directory / 'development-input'
            bundle.mkdir()
            image_bytes = original_image.read_bytes()
            if sha256(image_bytes).hexdigest() != value['image_sha256']:
                raise ValueError('development image bytes differ')
            destination = bundle / original_image.name
            destination.write_bytes(image_bytes)
            value['image_path'] = destination.name
            manifest = bundle / 'manifest.json'
            manifest.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')
            (bundle / 'original-manifest.json').write_bytes(raw)
            report['original_development_manifest'] = str(original_manifest)
            report['original_development_manifest_sha256'] = sha256(raw).hexdigest()
        owner = installed_machine_encoding(str(manifest))
        manifest_before = manifest.read_bytes()
        value = json.loads(manifest_before)
        image = manifest.parent / value['image_path']
        image_before = image.read_bytes()
        report['manifest'] = value
        report['manifest_sha256'] = sha256(manifest_before).hexdigest()
        report['native_image_sha256'] = owner.image_sha256
        with patch.object(NativeMachineEncoding, 'encode', tracked):
            for label, modules, guard_reference in (
                    ('component', COMPONENT_MODULES, False),
                    ('original-callers', ORIGINAL_MODULES, True),
                    ('checked-release', ('tests.test_hia_agent_checked_release',), True)):
                loader = unittest.TestLoader()
                if label == 'checked-release':
                    from tests.test_hia_agent_checked_release import checked_encoding_case
                    suite = loader.loadTestsFromTestCase(checked_encoding_case(manifest))
                else:
                    suite = loader.loadTestsFromNames(modules)
                entries_before = native_entries.copy()
                active_test[0] = label + '.setUpClass'
                loaded = [test.id() for test in flatten(suite)]
                executed = []
                class Result(unittest.TextTestResult):
                    def startTest(self, test):
                        active_test[0] = test.id()
                        executed.append(test.id())
                        super().startTest(test)
                row = {'label': label, 'modules': list(modules),
                       'loaded_ids': loaded, 'loader_errors': list(loader.errors)}
                report['groups'].append(row)
                if loader.errors or not loaded or len(set(loaded)) != len(loaded):
                    raise AssertionError('complete unique caller suite did not load')
                with ExitStack() as guards:
                    if guard_reference:
                        if label == 'original-callers':
                            guards.enter_context(patch.dict(os.environ, {SELECTOR: str(manifest)}))
                        for name, member in reference.Code.__dict__.items():
                            if inspect.isfunction(member) and name not in {'__new__', '__init__', '_reg', 'emit', 'label'}:
                                guards.enter_context(patch.object(reference.Code, name, forbidden(name)))
                    else:
                        guards.enter_context(patch.dict(os.environ, {
                            SELECTOR: '', 'HEPTA_HIA_MACHINE_ENCODING_COLD_REPORT': '',
                            'HEPTA_HIA_MACHINE_ENCODING_DEVELOPMENT_MANIFEST': str(manifest),
                            'HEPTA_HIA_MACHINE_ENCODING_FIXTURE_EVIDENCE': str(directory / 'component-fixture')}))
                    at = time.monotonic()
                    with (directory / (label + '.unittest.log')).open('x') as stream:
                        result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=Result).run(suite)
                    row['seconds'] = time.monotonic() - at
                row['executed_ids'], row['tests_run'] = executed, result.testsRun
                for key in ('failures', 'errors', 'skipped', 'expectedFailures'):
                    row[key] = [[test.id(), detail] for test, detail in getattr(result, key)]
                row['unexpectedSuccesses'] = [test.id() for test in result.unexpectedSuccesses]
                row['native_entries'] = dict(native_entries - entries_before)
                row['strict_pass'] = strict_pass(result, loaded, executed) and bool(row['native_entries'])
                if not row['strict_pass']:
                    raise AssertionError('selected caller group failed: ' + label)
        if report['retained_encoding_entries'] or not native_entries:
            raise AssertionError('native byte ownership not established')
        if head is not None:
            report['checked_release'] = checked_release(directory, manifest, report['manifest_sha256'], head)
        report['status'] = 'PASS'
    except BaseException:
        report['status'] = 'FAIL'
        report['exception'] = traceback.format_exc()
    report['native_entries'] = dict(native_entries)
    report['per_test_native_entries'] = dict(per_test)
    report['source_after'] = source_pins()
    report['source_stable'] = before == report['source_after']
    report['manifest_image_stable'] = (manifest_before is not None and manifest.read_bytes() == manifest_before
                                        and image.read_bytes() == image_before)
    if not report['source_stable'] or not report['manifest_image_stable']:
        report['status'] = 'FAIL'
    report['seconds'] = time.monotonic() - started
    (directory / 'report.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps({key: report[key] for key in ('schema', 'scope', 'status', 'source_stable', 'manifest_image_stable', 'seconds')}
        | {'groups': [{'label': row['label'], 'tests_run': row.get('tests_run'), 'strict_pass': row.get('strict_pass')}
                      for row in report['groups']], 'exception': report.get('exception')}))
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
