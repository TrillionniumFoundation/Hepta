"""Run the three complete original journal/budget/slot-ledger modules (61).

The transaction is explicitly selected in the test process. Original tests,
administrator bundles, fixture setup and inner deadlines are unchanged. The
112 ordinary and 130 artifact-provider gates remain separate commands.
"""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import struct
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
FIXTURE = 'tests/fixtures/hia_store_transaction_separate_5bf.json'
FIXTURE_SHA256 = '7c6ebe725943cb69f20e8c2fc2c9aa9d59059bceeb47be7e9d21e6f32c285db8'
DEADLINE_SECONDS = 1800
SOURCE_MODES = ('original61', 'current62')
CURRENT_MODULE_SOURCES = {
    'tests/test_hia_agent_journal_native.py': {'bytes': 49278, 'sha256': 'ddbde0d7acad16eb5b5229078dafe53e93cc527377de95951f047f27a9c32d64'},
    'tests/test_hia_execution_budget_native.py': {'bytes': 59209, 'sha256': '0643d25bd07bcf3a48b9b40e20c9c11f373e5e9c46f090eb812aa1fa80daff78'},
    'tests/test_hia_slot_ledger_native.py': {'bytes': 32270, 'sha256': '1bdfc91035d8a31c72da7c4fb068a204602f06bb058d0e9b5c557b79cdd7319c'},
}
CURRENT_ADDITIONAL_IDS = (
    'tests.test_hia_execution_budget_native.ExecutionBudgetSourceTests.'
    'test_fixture_cold_refusals_keep_cause_and_precede_all_effects',
)


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      separators=(',', ':'), allow_nan=False).encode()


_JOURNAL_CALLER = 'tests/test_hia_agent_journal_native.py'
_JOURNAL_HELPER = 'tests/hia_journal_installed_preparation.py'
_JOURNAL_HELPER_PIN = {'bytes': 15935, 'sha256': '8938ae45ca0342ab5b67dd2eabb615d4b39d7e55b554513b5aa39a7463e59797'}


def _source_pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _bind_source_admission(proof, digests):
    for name, expected in proof['captured_files'].items():
        if digests.get(name) != expected['sha256']:
            raise ValueError('transaction Journal admission differs from source capture: ' + name)


def admit_separate_inventory(*, with_source_admission=False, root=None):
    root = Path(ROOT if root is None else root).resolve(strict=True)
    captured = {}

    def take(path):
        path = Path(path)
        name = path.relative_to(root).as_posix()
        raw = path.read_bytes()
        if name in captured and captured[name] != raw:
            raise ValueError('transaction physical source changed between captures: ' + name)
        captured[name] = raw
        return raw

    raw = take(root / FIXTURE)
    if sha256(raw).hexdigest() != FIXTURE_SHA256:
        raise ValueError('independent complete 61-method inventory changed')
    value = json.loads(raw)
    adjustments = {}
    names = ['tests.test_hia_agent_journal_native', 'tests.test_hia_execution_budget_native',
             'tests.test_hia_slot_ledger_native']
    if (value['base_commit'] != '5bf69586b890706290c5fbfe93065ec0d3af40b1'
            or value['modules_in_requested_order'] != names or value['test_count'] != 61
            or len(value['ordered_ids']) != 61 or len(set(value['ordered_ids'])) != 61
            or [row['module'] for row in value['modules']] != names
            or [row['test_count'] for row in value['modules']] != [21, 25, 15]):
        raise ValueError('complete separate original module identity differs')
    from tools import hia_native_cold_caller_history as cold
    from tools import hia_caller_view_source_history as callers
    installed_predecessors, cold_sources = {}, {}
    physical_sources = {record['path']: take(root / record['path']) for record in value['modules']}
    history = outer_history = None
    slot_proofs = {}
    component_histories = []
    cold_views = physical_sources
    view = take
    if any(callers.JOURNAL_CURRENT.get(name) == _source_pin(data)
           for name, data in physical_sources.items()):
        # The two-file Journal domain already admits the separate three-file
        # caller-view domain. Do not mix their independently fixed inputs.
        for name, expected in callers.CURRENT.items():
            if _source_pin(take(root / name)) != expected:
                raise ValueError('transaction complete caller-view dependency group differs: ' + name)
        selected = {name: data for name, data in physical_sources.items()
                    if name in callers.JOURNAL_CURRENT}
        _, outer_history = callers.prepare(root, selected, take=take)
    elif any(callers.CURRENT.get(name) == _source_pin(data)
             for name, data in physical_sources.items()):
        _, outer_history = callers.prepare(root, physical_sources, take=take)
    if outer_history is not None:
        view = outer_history['prior_take']
        cold_views = {name: view(root / name) for name in physical_sources}
    if any(cold.KNOWN_CURRENT.get(name) == _source_pin(raw)
           for name, raw in cold_views.items()):
        cold_views, history = cold.prepare(root, cold_views, take=view)
        view = history['prior_take']
        cold_sources = history['review']['native_cold_caller_sources']

    def installed_source(name, prior, expected):
        if _source_pin(prior) == expected:
            return prior
        from tests import hia_installed_distribution_history as installed
        from tests import hia_component_authoring_history as component
        for helper_name, module, fixed in (
                ('tests/hia_installed_distribution_history.py', installed,
                 {'bytes': 5991, 'sha256': '383bb1438318495782d0112349fe1be7284b7034093949f394cf658aba787fdb'}),
                ('tests/hia_component_authoring_history.py', component,
                 {'bytes': 8216, 'sha256': '123e60ae86247238f758979f0022aefbbe584835afad19a43e9410f9c7b371f3'})):
            source = take(root / helper_name)
            if Path(module.__file__).read_bytes() != source:
                raise ValueError('transaction installed history reader differs from captured root')
            compared = source
            if _source_pin(source) != fixed and helper_name == 'tests/hia_component_authoring_history.py':
                from tools import hia_component_reader_source as component_source
                compared, review = component_source.prepare(root, source, take=take)
                component_histories.append(review)
            if _source_pin(compared) != fixed:
                raise ValueError('transaction installed history reader differs from captured root')
        try:
            return installed.predecessor(name, prior, root=root, take=view)
        except FileNotFoundError as error:
            raise ValueError('transaction source-history authority is missing: ' + name) from error

    for record in value['modules']:
        name = record['path']
        expected = {key: record[key] for key in ('bytes', 'sha256')}
        physical = physical_sources[name]
        prior = cold_views[name]
        if name == 'tests/test_hia_slot_ledger_native.py' and _source_pin(physical) != expected:
            from tests import hia_slot_cold_selection_history as slot
            if _source_pin(physical) == slot.EXPECTED[name]['new']:
                helper_name = 'tests/hia_slot_cold_selection_history.py'
                helper = take(root / helper_name)
                if (_source_pin(helper) != {'bytes': 7337,
                        'sha256': '23983044eb3dfd16e3ac92eeb9685fb292c99c74bf18f2fb537826360a28d031'}
                        or Path(slot.__file__).read_bytes() != helper):
                    raise ValueError('transaction Slot history reader differs from captured root')
                raw, slot_proofs[name] = slot.reviewed(name, physical, root=root, take=take)
            else:
                raw = installed_source(name, prior, expected)
        elif name == _JOURNAL_CALLER and _source_pin(prior) == {
                'bytes': 48798, 'sha256': '7d5cebde72523ade809346a30916a48611e18a157230b4f2f6129c0d16b8715c'}:
            # This exact earlier preparation predates installed migration.
            raw = prior
        else:
            raw = installed_source(name, prior, expected)
        if raw != prior:
            installed_predecessors[name] = _source_pin(raw)
        if _source_pin(raw) != expected:
            if name != _JOURNAL_CALLER:
                raise ValueError('complete original caller source differs: ' + name)
            helper = take(root / _JOURNAL_HELPER)
            if _source_pin(helper) != _JOURNAL_HELPER_PIN:
                raise ValueError('transaction Journal preparation helper changed')
            from tests import hia_journal_installed_preparation as journal
            if Path(journal.__file__).read_bytes() != helper:
                raise ValueError('transaction imported a different Journal admission')
            if _source_pin(raw) != journal.CURRENT:
                raise ValueError('complete original Journal preparation source differs')
            # Run the unchanged four-input Journal admission over its exact
            # separately restored data view; never execute the restored test.
            from tempfile import TemporaryDirectory
            inputs = {item: (raw if item == name else view(root / item))
                      for item in journal.SOURCE_PATHS}
            with TemporaryDirectory(prefix='hia-transaction-journal-history-') as temporary:
                stage = Path(temporary)
                for item, data in inputs.items():
                    destination = stage / item
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(data)
                proof = journal.admit_source(stage, name, raw, expected)
            for consumed_name, pin in proof['captured_files'].items():
                take(root / consumed_name)
                checked = inputs[consumed_name]
                if _source_pin(checked) != pin:
                    raise ValueError('transaction Journal source changed after admission: ' + consumed_name)
            if captured[_JOURNAL_HELPER] != helper:
                raise ValueError('transaction Journal helper changed after import')
            adjustments[name] = proof
        identities = [name for name in value['ordered_ids'] if name.startswith(record['module'] + '.')]
        if len(identities) != record['test_count']:
            raise ValueError('complete original method list differs: ' + record['module'])
    if component_histories:
        from tools import hia_component_reader_source as component_source
        for review in component_histories:
            component_source.verify_unchanged(review)
    cold.verify_unchanged(history)
    callers.verify_unchanged(outer_history)
    for name, source in captured.items():
        if (root / name).read_bytes() != source:
            raise ValueError('transaction caller captured source changed: ' + name)
    proof = {
        'schema': 'hepta.hia.transaction-journal-preparation-source-admission.v1',
        'authority': {'path': FIXTURE, **_source_pin(captured[FIXTURE])},
        'original_ordered_ids': list(value['ordered_ids']), 'original_count': 61,
        'original_module_counts': [21, 25, 15], 'original_outer_seconds': DEADLINE_SECONDS,
        'reviewed_journal_installed_preparation_source_adjustments': adjustments,
        'installed_distribution_predecessors': installed_predecessors,
        'reviewed_native_cold_caller_sources': cold_sources,
        'reviewed_caller_view_source_history': (None if outer_history is None
                                                else outer_history['review']),
        'reviewed_slot_cold_selection_sources': slot_proofs,
        'reviewed_component_reader_sources': [history.review for history in component_histories],
        'captured_files': {name: _source_pin(source) for name, source in captured.items()},
        'terminal_reread_identical': True, 'original_inventory_bytes_unchanged': True,
        'production_source_exceptions': [], 'whole_native': False,
    }
    return (value, proof) if with_source_admission else value


def source_pins():
    from tools.hia_selfhost_contract import file_digests
    from tools.build_hia_store_transaction import INPUTS
    inventory, admission = admit_separate_inventory(with_source_admission=True, root=ROOT)
    paths = {*INPUTS, FIXTURE, 'tools/qualify_hia_store_transaction.py',
             *(row['path'] for row in inventory['modules']),
             *admission['captured_files']}
    return {**file_digests(ROOT), **{name: sha256((ROOT / name).read_bytes()).hexdigest()
                                   for name in sorted(paths)}}


def _execution_plan(source_mode, selector, planned, original, source_admission):
    """Check both complete declared domains; this metadata never authorizes code."""
    if source_mode not in SOURCE_MODES or selector not in original['modules_in_requested_order']:
        raise ValueError('unknown transaction caller source domain')
    expected = [name for name in original['ordered_ids'] if name.startswith(selector + '.')]
    additional = []
    if source_mode == 'current62':
        if any(source_admission['captured_files'].get(name) != fixed
               for name, fixed in CURRENT_MODULE_SOURCES.items()):
            raise ValueError('current62 requires the complete fixed current caller group')
        additional = [name for name in CURRENT_ADDITIONAL_IDS if name.startswith(selector + '.')]
        selected = sorted([*expected, *additional])
        if list(planned) != selected:
            raise ValueError('actual complete discovery differs from declared current62 inventory')
    elif list(planned) != expected:
        raise ValueError('actual complete discovery differs from frozen static inventory')
    if len(set(planned)) != len(planned):
        raise ValueError('transaction source domain has duplicate executable IDs')
    return {'source_mode': source_mode, 'original_ordered_ids': expected,
            'additional_current_ids': additional, 'execution_ordered_ids': list(planned),
            'original_id_positions': {name: list(planned).index(name) for name in expected},
            'original_same_domain_61_qualification_transferred': False}


def execute_module(selector, manifest, report_path, *, source_mode='original61'):
    from tools.run_hia_unittest_gate import load_declared_suite
    from hepta import hia_agent_store as api
    from hepta import hia_store_transaction_native as native
    original, source_admission = admit_separate_inventory(with_source_admission=True)
    if selector not in original['modules_in_requested_order']:
        raise ValueError('only a complete original module can be selected')
    suite, planned = load_declared_suite([selector])
    planned = list(planned)
    plan = _execution_plan(source_mode, selector, planned, original, source_admission)
    expected = plan['execution_ordered_ids']
    image = native.installed_store_transaction(str(manifest))
    before, started, stopped, outcomes = source_pins(), [], [], []
    _bind_source_admission(source_admission, before)
    frames, events, references = Counter(), Counter(), []
    active = ['outside-test']

    class Result(unittest.TextTestResult):
        def startTest(self, test):
            started.append(test.id());active[0] = test.id();super().startTest(test)
        def stopTest(self, test):
            stopped.append(test.id());super().stopTest(test);active[0] = 'outside-test'
        def addSuccess(self, test):
            outcomes.append([test.id(), 'ok']);super().addSuccess(test)
        def addFailure(self, test, error):
            outcomes.append([test.id(), 'failure']);super().addFailure(test, error)
        def addError(self, test, error):
            outcomes.append([test.id(), 'error']);super().addError(test, error)
        def addSkip(self, test, reason):
            outcomes.append([test.id(), 'skip']);super().addSkip(test, reason)

    initializer, entry = native.StoreTransactionFrame.__init__, image._entry
    def counted_frame(frame, selected, *arguments, **keywords):
        if selected is not image:
            raise AssertionError('original caller selected another transaction image')
        initializer(frame, selected, *arguments, **keywords)
        frames[active[0]] += 1
    def counted_entry(source, size, output, capacity, state, extent):
        magic, event = struct.unpack('<2Q', ctypes.string_at(source, 16))
        code = entry(source, size, output, capacity, state, extent)
        if magic != native.REQUEST_MAGIC or code != native.OUTPUT_BYTES:
            raise AssertionError('actual transaction ABI differs')
        events[str(event)] += 1
        return code
    def forbidden(*arguments, **keywords):
        references.append(active[0])
        raise AssertionError('original caller entered retained transaction')
    forbidden.__wrapped__ = forbidden
    owner_binding = None
    begin = time.monotonic()
    with ExitStack() as scope:
        scope.enter_context(patch.dict(os.environ, {native.SELECTOR: str(manifest)}))
        if selector == 'tests.test_hia_slot_ledger_native':
            owner_binding = scope.enter_context(
                native.transaction_owner_scope(str(manifest), image))
        scope.enter_context(patch.object(api, '_STORE_TRANSACTION_REFERENCE', forbidden))
        scope.enter_context(patch.object(api.AgentStore, '_transaction_reference', forbidden))
        scope.enter_context(patch.object(native.StoreTransactionFrame, '__init__', counted_frame))
        scope.enter_context(patch.object(image, '_entry', counted_entry))
        result = unittest.TextTestRunner(stream=sys.stderr, verbosity=2, resultclass=Result).run(suite)
    after = source_pins()
    _bind_source_admission(source_admission, after)
    anomalies = {name: [row[0].id() for row in getattr(result, name)]
                 for name in ('errors', 'failures', 'skipped', 'expectedFailures')}
    anomalies['unexpectedSuccesses'] = [test.id() for test in result.unexpectedSuccesses]
    passed = (planned == started == stopped and result.testsRun == len(expected)
              and result.wasSuccessful() and not any(anomalies.values())
              and before == after and not references)
    record = {'schema': ('hepta.hia.transaction-current-module.v1' if source_mode == 'current62'
                         else 'hepta.hia.transaction-separate-module.v1'),
        'status': 'PASS' if passed else 'HOLD', 'selector': selector,
        'execution_domain': plan,
        'original_id_coverage': {name: {'planned_index': plan['original_id_positions'][name],
            'started': started.count(name), 'stopped': stopped.count(name),
            'outcomes': [outcome for identity, outcome in outcomes if identity == name]}
            for name in plan['original_ordered_ids']},
        'current_added_id_coverage': {name: {'started': started.count(name),
            'stopped': stopped.count(name),
            'outcomes': [outcome for identity, outcome in outcomes if identity == name]}
            for name in plan['additional_current_ids']},
        'original_same_domain_61_gate_pass': passed and source_mode == 'original61',
        'caller_source_admission': source_admission,
        'planned': planned, 'started': started, 'stopped': stopped, 'outcomes': outcomes,
        'unstarted': [name for name in planned if name not in started],
        'unterminated': [name for name in started if name not in stopped],
        'testsRun': result.testsRun, 'anomalies': anomalies, 'elapsed_seconds': time.monotonic() - begin,
        'actual_transaction_frames': dict(frames), 'actual_native_events': dict(events),
        'reference_calls': references, 'native_image_sha256': image.image_sha256,
        'selection_channel': ('environment-plus-explicit-current-image-owner-scope'
                              if owner_binding is not None else 'original-environment-selection'),
        'owner_scope_manifest_sha256': (None if owner_binding is None
                                       else owner_binding.manifest_sha256),
        'original_environment_selection_retained': True,
        'original_clear_environments_intercepted': False,
        'source_before': before, 'source_after': after, 'source_unchanged': before == after,
        'original_methods_or_fixtures_or_deadlines_changed': False,
        'parent_process_poison_is_not_inherited_by_subprocesses': True,
        'every_original_test_claimed_to_enter_transaction': False}
    Path(report_path).write_bytes(encoded(record) + b'\n')
    return 0 if passed else 1


def development_journal(directory, compiler):
    from hepta import hia_agent_journal_native as native
    from tools.qualify_hia_selfhost import compile_stage
    from tools.build_hia_source_build import _check_pack_output
    directory.mkdir(mode=0o700)
    source, compiler_raw = native.SOURCE.read_bytes(), compiler.read_bytes()
    image, receipt = compile_stage(directory, 'agent-journal', compiler, source)
    raw = image.read_bytes()
    packed = _check_pack_output(receipt, (directory / 'agent-journal.output.bin').read_bytes(),
                               artifact=compiler_raw, source=source)
    if packed != raw or native.SOURCE.read_bytes() != source or compiler.read_bytes() != compiler_raw:
        raise ValueError('explicit development journal build custody changed')
    value = {'schema': native.SCHEMA, 'source_sha256': sha256(source).hexdigest(),
             'image_path': image.name, 'image_sha256': sha256(raw).hexdigest(),
             'compiler_sha256': sha256(compiler_raw).hexdigest()}
    manifest = directory / 'manifest.json';manifest.write_bytes(encoded(value) + b'\n')
    (directory / 'development-build.json').write_bytes(encoded({
        'scope': 'EXPLICIT_DEVELOPMENT_NOT_COLD_QUALIFIED',
        'manifest': value, 'native_compile_receipt': receipt}) + b'\n')
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument('--cold-report', type=Path)
    choice.add_argument('--development-compiler', type=Path)
    parser.add_argument('--development-manifest', type=Path)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--execute-module', help=argparse.SUPPRESS)
    parser.add_argument('--manifest', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--stage-report', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--source-mode', choices=SOURCE_MODES, default='original61',
                        help='original fixed 61 domain, or explicit complete current 62 domain')
    args = parser.parse_args()
    original, source_admission = admit_separate_inventory(with_source_admission=True)
    if args.execute_module:
        return execute_module(args.execute_module, args.manifest, args.stage_report,
                              source_mode=args.source_mode)
    from tools.run_hia_unittest_gate import load_declared_suite
    declared = {}
    for selector in original['modules_in_requested_order']:
        _, planned = load_declared_suite([selector])
        declared[selector] = _execution_plan(
            args.source_mode, selector, planned, original, source_admission)
    if args.cold_report is not None:
        if args.development_manifest is not None:
            raise ValueError('development image cannot override current cold')
        from tools.build_hia_json_preflight import admit_cold_build
        cold_raw = args.cold_report.read_bytes()
        from tools.hia_cold_compiler import read_cold_build_inputs; _cold_inputs = read_cold_build_inputs(args.cold_report); outer = _cold_inputs.report
        nested = _cold_inputs.location
        compiler = Path(nested['generations'][-1]['produced_image'])
        admit_cold_build(compiler.read_bytes(), cold_raw)
        scope = 'MATCHING_SOURCE_COLD_THREE_COMPLETE_TRANSACTION_CALLER_MODULES'
    else:
        compiler = args.development_compiler.resolve(strict=True)
        cold_raw = None
        scope = 'EXPLICIT_DEVELOPMENT_THREE_COMPLETE_TRANSACTION_CALLER_MODULES'
    if args.source_mode == 'current62':
        scope += '_CURRENT_62_SOURCE_DOMAIN'
    args.evidence.mkdir(mode=0o700, parents=True, exist_ok=False)
    before, compiler_raw, begin = source_pins(), compiler.read_bytes(), time.monotonic()
    _bind_source_admission(source_admission, before)
    from tools.build_hia_store_transaction import build, INPUTS
    if args.development_manifest is None:
        manifest = build(args.evidence / 'transaction', compiler, args.cold_report,
                         development=args.cold_report is None)
    else:
        manifest = args.development_manifest.resolve(strict=True)
        build_record = json.loads((manifest.parent / 'build.json').read_bytes())
        expected = {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in INPUTS}
        if (build_record.get('scope') != 'DEVELOPMENT_COMPONENT'
                or build_record.get('component_inputs') != expected
                or build_record['manifest'] != json.loads(manifest.read_bytes())
                or build_record['manifest']['compiler_sha256'] != sha256(compiler_raw).hexdigest()):
            raise ValueError('supplied transaction development build is not this exact source')
    journal = None if args.cold_report else development_journal(args.evidence / 'agent-journal', compiler)
    pins = {str(path): sha256(path.read_bytes()).hexdigest()
            for parent in (manifest.parent, *(() if journal is None else (journal.parent,)))
            for path in sorted(parent.rglob('*')) if path.is_file()}
    environment = {key: value for key, value in os.environ.items()
                   if key not in ('PYTHONPATH', 'PYTHONHOME') and not key.startswith('HEPTA_HIA_')}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    records = []
    actual_frames, actual_events = 0, Counter()
    for index, selector in enumerate(original['modules_in_requested_order'], 1):
        stem = str(index) + '-' + selector.rsplit('.', 1)[-1]
        report = args.evidence / (stem + '.json')
        selected = dict(environment)
        prefix = {'tests.test_hia_agent_journal_native': 'AGENT_JOURNAL',
                  'tests.test_hia_execution_budget_native': 'EXECUTION_BUDGET',
                  'tests.test_hia_slot_ledger_native': 'SLOT_LEDGER'}[selector]
        if args.cold_report:
            selected['HEPTA_HIA_' + prefix + '_COLD_REPORT'] = str(args.cold_report.resolve())
        elif journal is not None and prefix == 'AGENT_JOURNAL':
            selected['HEPTA_HIA_AGENT_JOURNAL_DEVELOPMENT_MANIFEST'] = str(journal)
        else:
            selected['HEPTA_HIA_' + prefix + '_DEVELOPMENT_COMPILER'] = str(compiler)
        if prefix != 'AGENT_JOURNAL':
            selected['HEPTA_HIA_' + prefix + '_EVIDENCE'] = str(args.evidence / (stem + '-component'))
        choice = ['--cold-report', str(args.cold_report)] if args.cold_report else ['--development-compiler', str(compiler)]
        command = [sys.executable, '-B', str(Path(__file__).resolve()), *choice,
            '--evidence', str(args.evidence), '--execute-module', selector,
            '--source-mode', args.source_mode,
            '--manifest', str(manifest), '--stage-report', str(report)]
        remaining = DEADLINE_SECONDS - (time.monotonic() - begin)
        if remaining <= 0:
            records.append({'selector': selector, 'status': 'NOT_STARTED', 'reason': '1800 seconds exhausted'})
            continue
        process = subprocess.Popen(command, cwd=ROOT, env=selected, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, start_new_session=True)
        timed_out, group_killed, cleanup_unconfirmed = False, False, False
        try:
            stdout, stderr = process.communicate(timeout=remaining)
        except subprocess.TimeoutExpired as timeout:
            timed_out = True
            try:
                os.killpg(process.pid, signal.SIGKILL);group_killed = True
            except ProcessLookupError:
                pass
            try:
                stdout, stderr = process.communicate(timeout=5)
            except subprocess.TimeoutExpired as cleanup:
                stdout, stderr = cleanup.stdout or timeout.stdout or b'', cleanup.stderr or timeout.stderr or b''
                process.stdout.close();process.stderr.close();cleanup_unconfirmed = True
        (args.evidence / (stem + '.stdout')).write_bytes(stdout)
        (args.evidence / (stem + '.stderr')).write_bytes(stderr)
        value = json.loads(report.read_bytes()) if report.is_file() else None
        if value is not None:
            actual_frames += sum(value['actual_transaction_frames'].values())
            actual_events.update(value['actual_native_events'])
        passed = (process.returncode == 0 and not timed_out and value is not None
                  and value['status'] == 'PASS' and value.get('execution_domain') == declared[selector]
                  and value['planned'] == value['started'] == value['stopped']
                  == declared[selector]['execution_ordered_ids'])
        records.append({'selector': selector, 'status': 'PASS' if passed else 'HOLD',
            'command': command, 'returncode': process.returncode, 'timed_out': timed_out,
            'process_group_killed': group_killed, 'cleanup_pipes_unconfirmed': cleanup_unconfirmed,
            'stage_report': str(report) if value is not None else None,
            'stage_report_sha256': sha256(report.read_bytes()).hexdigest() if value is not None else None,
            'original_id_coverage': None if value is None else value.get('original_id_coverage'),
            'current_added_id_coverage': None if value is None else value.get('current_added_id_coverage')})
    after = source_pins()
    _bind_source_admission(source_admission, after)
    stable = (before == after and compiler.read_bytes() == compiler_raw
              and all(sha256(Path(name).read_bytes()).hexdigest() == digest for name, digest in pins.items())
              and (cold_raw is None or args.cold_report.read_bytes() == cold_raw))
    passed = (stable and all(row['status'] == 'PASS' for row in records)
              and actual_frames > 0 and all(actual_events[str(event)] > 0 for event in (0, 1, 2, 4)))
    result = {'schema': ('hepta.hia.transaction-current-complete-callers.v1'
                         if args.source_mode == 'current62'
                         else 'hepta.hia.transaction-three-complete-callers.v1'),
        'status': 'PASS' if passed else 'HOLD', 'scope': scope, 'stages': records,
        'source_mode': args.source_mode, 'declared_execution_domains': declared,
        'executed_scope_count': sum(len(plan['execution_ordered_ids']) for plan in declared.values()),
        'additional_current_ids': list(CURRENT_ADDITIONAL_IDS) if args.source_mode == 'current62' else [],
        'original_same_domain_61_gate_pass': passed and args.source_mode == 'original61',
        'original_same_domain_61_qualification_transferred': False,
        'caller_source_admission': source_admission,
        'original_inventory_sha256': FIXTURE_SHA256, 'original_ordered_ids': original['ordered_ids'],
        'original_count': 61, 'source_before': before, 'source_after': after,
        'source_compiler_and_builds_unchanged': stable, 'build_pins': pins,
        'compiler_sha256': sha256(compiler_raw).hexdigest(), 'deadline_seconds': DEADLINE_SECONDS,
        'actual_transaction_frames': actual_frames, 'actual_native_events': dict(actual_events),
        'positive_transaction_observations_required_for_aggregate_PASS': True,
        'elapsed_seconds': time.monotonic() - begin, 'original_inner_limits_changed': False,
        'original_administrator_bundles_enlarged': False,
        'ordinary_112_and_artifact_130_are_separate_gates': True,
        'whole_project_dynamic_caller_closure_claimed': False}
    (args.evidence / 'report.json').write_bytes(encoded(result) + b'\n')
    print(json.dumps({'status': result['status'], 'scope': scope, 'source_mode': args.source_mode,
                      'original_count': 61, 'executed_scope_count': result['executed_scope_count']}))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
