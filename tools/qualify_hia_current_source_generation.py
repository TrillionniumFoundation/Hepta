"""Run explicit retained source-control domains from complete current custody.

The four product/source successors and the appended composition reader have
explicit fixed complete predecessors. Original test IDs, method bodies,
assertions, all 47 selectors and the original 900-second budget are retained.
The explicit Store view restores reviewed Store, Budget, lifecycle selector
and Journal predecessors while retaining complete live inputs through readback.
A separate caller-qualifier domain runs its two fixed methods and all 278
original observations through the existing cold-to-installed source relation.
The evaluation-worker domain retains the four exact terminal source methods
with an exact reader-import relation back to the complete original module.
Its existing Journal predecessor path and 900-second observer budget are retained.
A successful historical gate does not qualify current product execution.
"""
from __future__ import annotations
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

SELECTORS = (
    "tests.test_hia_cold_caller_selection_history",
    "tests.test_hia_store_source_history",
    "tests.test_hia_store_native_delivery.StoreNativeDeliverySourceTests",
    "tests.test_hia_caller_terminal_admission.CallerTerminalAdmissionSourceTests",
    "tests.test_hia_caller_terminal_readback.CallerTerminalReadbackSourceTests",
    "tests.test_hia_release_contract",
    "tests.test_hia_store_file_capture_native_readback",
    "tests.test_hia_history_fixture_custody",
    "tests.test_hia_integrated_caller_history",
    "tests.test_hia_integrated_caller_source_admission",
    "tests.test_hia_current_caller_source_history",
    "tests.test_hia_native_result_caller_history",
    "tests.test_hia_artifact_caller_source_history",
    "tests.test_hia_cost_artifact_caller_admission",
    "tests.test_hia_caller_diagnostics_admission",
    "tests.test_hia_current_terminal_admission_history",
    "tests.test_hia_service_bootstrap_caller_admission",
    "tests.test_hia_scoped_caller_source_history",
    "tests.test_hia_evaluation_window_history",
    "tests.test_hia_installed_evaluation_source_history",
    "tests.test_hia_evaluation_caller_capture_history",
    "tests.test_hia_evaluation_caller_admission",
    "tests.test_hia_current_store_source_history",
    "tests.test_hia_cold_compiler",
    "tests.test_hia_native_cold_ci",
    "tests.test_hia_component_input_custody",
    "tests.test_hia_native_cold_custody_readers",
    "tests.test_hia_cold_native_transport.ColdNativeTransportSourceTests",
    "tests.test_hia_cold_native_transport.ColdNativeTransportLibraryPathTests",
    "tests.test_hia_cold_native_transport_controls.ColdNativeTransportControlsSourceTests",
    "tests.test_hia_component_cold_readback",
    "tests.test_hia_current_component_authoring_history",
    "tests.test_hia_evaluation_cold_source_history",
    "tests.test_hia_current_store_broad_cold",
    "tests.test_hia_native_cold_caller_sources",
    "tests.test_hia_native_cold_caller_integration",
    "tests.test_hia_transport_native_cold_source_admission",
    "tests.test_hia_native_cold_caller_physical_history",
    "tests.test_hia_slot_cold_selection_history",
    "tests.test_hia_slot_integration_component_history",
    "tests.test_hia_native_cold_composition_history",
    "tests.test_hia_native_cold_original_fixture",
    "tests.test_hia_worker_install_owner_generation",
    "tests.test_hia_scoped_evaluation_cold_admission",
    "tests.test_hia_transport_history_views",
    "tests.test_hia_scoped_caller_admission_history",
    "tests.test_hia_scoped_store_diagnostic_history",
)
EXPECTED_TESTS = 393
ORIGINAL_TIMEOUT = 900

QUALIFIER_SELECTOR = "tests.test_hia_caller_qualifier_successor.CallerQualifierSuccessorSourceTests"
QUALIFIER_SOURCE = "tests/test_hia_caller_qualifier_successor.py"
QUALIFIER_PIN = {"bytes": 34209,
                 "sha256": "3d3ef94e841a7b3e29da749993b7d85e2aae7361d0602b0ca470353b529aeb2a"}
QUALIFIER_METHODS = (
    "test_01_complete_qualifier_matrix_and_absent_authority_preserve_old_boundary",
    "test_02_whole_source_authorities_exact_splices_and_actual_terminal_rereads",
)
QUALIFIER_IDS = tuple(QUALIFIER_SELECTOR + "." + name for name in QUALIFIER_METHODS)
QUALIFIER_SUBTESTS = dict(zip(QUALIFIER_IDS, (108, 170)))

EVALUATION_WORKER_SELECTOR = "tests.test_hia_evaluation_worker_successor.EvaluationWorkerSuccessorSourceTests"
EVALUATION_WORKER_SOURCE = "tests/test_hia_evaluation_worker_successor.py"
# Every domain keeps its own exact selectors, count, budget, and qualification
# scope. No historical result qualifies current product execution.
DOMAINS = {
    "original393": (SELECTORS, EXPECTED_TESTS, ORIGINAL_TIMEOUT,
        "hepta.hia.current-physical-original393-source-controls.v1",
        "EXPLICIT_RETAINED_393_SOURCE_CONTROL_DOMAIN"),
    "caller-qualifier": ((QUALIFIER_SELECTOR,), 2, 1800,
        "hepta.hia.current-physical-original-caller-qualifier-source2.v1",
        "EXPLICIT_ORIGINAL_CALLER_QUALIFIER_SOURCE2_DOMAIN"),
    "evaluation-worker": ((EVALUATION_WORKER_SELECTOR,), 4, ORIGINAL_TIMEOUT,
        "hepta.hia.current-physical-original-evaluation-worker-source4.v1",
        "EXPLICIT_ORIGINAL_EVALUATION_WORKER_SOURCE4_DOMAIN"),
}


class _QualifierEvents(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.started, self.finished, self.successes, self.subtests = [], [], [], []

    def startTest(self, test):
        self.started.append(test.id())
        super().startTest(test)

    def stopTest(self, test):
        self.finished.append(test.id())
        super().stopTest(test)

    def addSuccess(self, test):
        self.successes.append(test.id())
        super().addSuccess(test)

    def addSubTest(self, test, subtest, err):
        self.subtests.append({"test_id": test.id(), "subtest_id": subtest.id(),
                             "status": "success" if err is None else "failed"})
        super().addSubTest(test, subtest, err)


def _qualifier_complete(record):
    return (all(record.get(name) == list(QUALIFIER_IDS) for name in
                ("planned", "started", "finished", "successes"))
            and type(record.get("tests_run")) is int and record["tests_run"] == 2
            and not any(record.get(name) for name in
                        ("errors", "failures", "skipped", "expected_failures", "unexpected_successes"))
            and isinstance(record.get("subtests"), list)
            and Counter(row.get("test_id") for row in record["subtests"]) == QUALIFIER_SUBTESTS
            and all(row.get("status") == "success" for row in record["subtests"]))


def _run_qualifier_suite(suite, *, stream=None):
    def flatten(group):
        for item in group:
            if isinstance(item, unittest.TestSuite):
                yield from flatten(item)
            elif isinstance(item, unittest.TestCase):
                yield item.id()
            else:
                raise ValueError("non-TestCase qualifier source plan")
    planned = list(flatten(suite))
    if planned != list(QUALIFIER_IDS):
        raise ValueError("qualifier source entry requires its exact original two method IDs")
    actual = unittest.TextTestRunner(verbosity=2, stream=stream,
                                     resultclass=_QualifierEvents).run(suite)
    record = {"schema": "hepta.hia.original-caller-qualifier-source-consumption.v1",
              "planned": planned, "started": actual.started, "finished": actual.finished,
              "successes": actual.successes, "tests_run": actual.testsRun,
              "subtests": actual.subtests,
              "errors": [(test.id(), text) for test, text in actual.errors],
              "failures": [(test.id(), text) for test, text in actual.failures],
              "skipped": [(test.id(), text) for test, text in actual.skipped],
              "expected_failures": [(test.id(), text) for test, text in actual.expectedFailures],
              "unexpected_successes": [test.id() for test in actual.unexpectedSuccesses]}
    record["complete_pass"] = _qualifier_complete(record)
    return record


def _qualifier_child(receipt):
    from tools.run_hia_unittest_gate import load_declared_suite
    path = ROOT / QUALIFIER_SOURCE
    before = path.read_bytes()
    if {"bytes": len(before), "sha256": sha256(before).hexdigest()} != QUALIFIER_PIN:
        raise ValueError("original qualifier complete module changed")
    suite, planned = load_declared_suite((QUALIFIER_SELECTOR,))
    if planned != QUALIFIER_IDS:
        raise ValueError("original qualifier declared inventory changed")
    module = sys.modules["tests.test_hia_caller_qualifier_successor"]
    if Path(module.__file__).resolve() != path:
        raise ValueError("original qualifier imported outside its physical view")
    record = _run_qualifier_suite(suite)
    if path.read_bytes() != before:
        raise ValueError("original qualifier module changed during execution")
    record["original_module"] = QUALIFIER_PIN
    with Path(receipt).open("x") as stream:
        json.dump(record, stream, sort_keys=True, indent=2)
        stream.write("\n")
    return 0 if record["complete_pass"] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--domain', choices=tuple(DOMAINS), default='original393')
    parser.add_argument('--child-qualifier', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--python', type=Path, default=Path(sys.executable))
    args = parser.parse_args()
    if args.child_qualifier is not None:
        if args.source is not None or args.output is not None or args.domain != 'original393':
            parser.error('inconsistent private qualifier child arguments')
        raise SystemExit(_qualifier_child(args.child_qualifier))
    if args.source is None or args.output is None:
        parser.error('--source and --output are required')
    selectors, expected_tests, timeout_seconds, schema, scope = DOMAINS[args.domain]
    source = args.source.resolve(strict=True)
    output = args.output.absolute()
    output.mkdir(mode=0o700, exist_ok=False)
    from tools import hia_current_source_generation as history
    if (source / history.SELF).read_bytes() != Path(history.__file__).read_bytes():
        raise ValueError('original-source supervisor loaded another current reader')
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=source).decode().strip()
    paths = [p.decode() for p in subprocess.check_output(
        ['git', 'ls-files', '-z'], cwd=source).split(b'\0') if p]
    # The new source files may be under review before a normal commit. They
    # are named actual inputs, and are captured like every tracked input.
    extra = (history.SELF, history.FIXTURE, 'tools/qualify_hia_current_source_generation.py',
             'tests/test_hia_current_source_generation.py')
    paths = sorted(set(paths) | set(extra))
    modules = sorted(set('/'.join(name.split('.')[:2]) + '.py' for name in selectors))
    raw_modules = {n: (source / n).read_bytes() for n in modules}
    physical_modules = dict(raw_modules)
    from tests import hia_caller_original_preparation as entry
    entry.verify_executed_source(source)
    for name, raw in raw_modules.items():
        if name in entry.ENTRIES:
            raw_modules[name] = entry.original_control_source(name, raw)
    if args.domain == 'original393':
        raw_modules[history.NATIVE_COLD_CI_SOURCE] = history.original_native_cold_ci_source(
            history.NATIVE_COLD_CI_SOURCE, raw_modules[history.NATIVE_COLD_CI_SOURCE])
    if args.domain == 'caller-qualifier' and history.pin(raw_modules[QUALIFIER_SOURCE]) != QUALIFIER_PIN:
        raise ValueError('original qualifier source module is not its complete fixed bytes')
    evaluation_worker_relation = None
    if args.domain == 'evaluation-worker':
        _, evaluation_worker_relation = history.evaluation_worker_source_predecessor(
            raw_modules[EVALUATION_WORKER_SOURCE])
    result = {'schema': schema, 'domain': args.domain, 'source_head': head,
              'scope': scope,
              'original_selectors': list(selectors), 'expected_tests': expected_tests,
              'original_timeout_seconds': timeout_seconds,
              'physical_current_source_qualified': False,
              'current_product_execution_qualified': False,
              'whole_native_stack_qualified': False, 'passed': False}
    def save():
        (output / 'result.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
    save()
    try:
        with history.original_source_view(
                source, output / 'source-view', paths,
                project_registration=True, project_store_sources=True,
                project_qualifier_caller=args.domain == 'caller-qualifier',
                project_caller_entries=True,
                project_native_cold_ci=args.domain == 'original393') as (view, review, custody):
            result['source_preparation'] = review
            for name, raw in raw_modules.items():
                if (view / name).read_bytes() != raw:
                    raise ValueError('original source test module changed during preparation: ' + name)
            result['original_test_modules'] = {n: history.pin(raw) for n, raw in raw_modules.items()}
            result['physical_test_modules'] = {n: history.pin(raw) for n, raw in physical_modules.items()}
            result['physical_modules_projected'] = physical_modules != raw_modules
            result['all_original_test_modules_byte_identical'] = evaluation_worker_relation is None
            if evaluation_worker_relation is not None:
                result['original_test_modules'][EVALUATION_WORKER_SOURCE] = evaluation_worker_relation['original_module']
                result['executed_test_modules'] = {n: history.pin(raw) for n, raw in raw_modules.items()}
                result['evaluation_worker_reader_import_relation'] = evaluation_worker_relation
                result['all_original_test_methods_byte_identical'] = True
            # Invoke the requested venv entrypoint. Resolving its symlink first
            # selects the base interpreter and loses the original Z3 environment.
            python_entry = args.python.absolute()
            resolved_entry = python_entry.resolve(strict=True)
            if not resolved_entry.is_file() or not os.access(python_entry, os.X_OK):
                raise ValueError('original source gate interpreter is not executable')
            result['python_entrypoint'] = {'invoked': str(python_entry),
                                          'resolved_binary': str(resolved_entry)}
            argv = ([str(python_entry), '-B', 'tools/run_hia_unittest_gate.py', *selectors]
                    if args.domain != 'caller-qualifier' else
                    [str(python_entry), '-I', '-B', str(view / 'tools/qualify_hia_current_source_generation.py'),
                     '--child-qualifier', str(output / 'consumption.json')])
            result['argv'] = argv
            save()
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
            if args.domain == 'caller-qualifier':
                env.setdefault('HEPTA_HIA_CALLER_QUALIFIER_SOURCE_EVIDENCE', str(output / 'observations'))
            started = time.monotonic()
            with (output / 'tests.stdout').open('xb') as stdout, (output / 'tests.stderr').open('xb') as stderr:
                child = subprocess.Popen(argv, cwd=view, env=env, stdout=stdout,
                                         stderr=stderr, start_new_session=True)
                result['pid'] = child.pid
                save()
                timeout = False
                try:
                    code = child.wait(timeout=timeout_seconds)
                except subprocess.TimeoutExpired:
                    timeout = True
                    os.killpg(child.pid, signal.SIGKILL)
                    code = child.wait(timeout=3)
                result.update(returncode=code, timed_out=timeout,
                              elapsed_seconds=time.monotonic()-started)
            data = (output / 'tests.stderr').read_bytes()
            match = re.search(rb'^Ran ([0-9]+) tests? in ([0-9.]+)s$', data, re.M)
            result['reported_tests'] = int(match.group(1)) if match else None
            result['reported_unittest_seconds'] = float(match.group(2)) if match else None
            result['stderr'] = history.pin(data)
            result['stdout'] = history.pin((output / 'tests.stdout').read_bytes())
            result['passed'] = (code == 0 and not timeout
                                and result['reported_tests'] == expected_tests
                                and re.search(rb'^OK$', data, re.M) is not None)
            if args.domain == 'caller-qualifier':
                receipt = output / 'consumption.json'
                consumption = json.loads(receipt.read_bytes()) if receipt.is_file() else None
                result['consumption'] = consumption
                result['passed'] = result['passed'] and consumption is not None and _qualifier_complete(consumption)
                if receipt.is_file():
                    result['consumption_pin'] = history.pin(receipt.read_bytes())
            history.verify_unchanged(custody)
        result['source_preparation'] = review
        save()
    except BaseException as error:
        result['error'] = repr(error)
        result['passed'] = False
        save()
        raise
    print(json.dumps({k: v for k, v in result.items()
                      if k not in ('source_preparation', 'original_test_modules', 'original_selectors')},
                     sort_keys=True), flush=True)
    raise SystemExit(0 if result['passed'] else 1)


if __name__ == '__main__':
    main()
