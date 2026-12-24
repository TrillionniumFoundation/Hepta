"""Exercise existing bounded-wire and Agent callers through the selected HIA owner."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

DEFAULT_MODULES = (
    'tests.test_hia_bounded_agent_json',
    'tests.test_hia_inmemory_surrogate_wire',
    'tests.test_hia_inmemory_json_key_collisions',
    'tests.test_hia_inmemory_agent_node_ceiling',
    'tests.test_hia_agent_native_tools',
    'tests.test_hia_agent_native_proof_contract',
    'tests.test_hia_agent_native_lease_snapshot',
    'tests.test_hia_agent_native_machine_choices',
    'tests.test_hia_agent_native_campaign',
)


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


NATIVE_TIMEOUT_TEST = (
    'tests.test_hia_agent_native_tools.NativeLifecycleTests.'
    'test_native_timeout_is_incomplete_terminated_and_not_adoptable'
)


def retain_native_timeout_originals(test, evaluation, failure, folder, receipt):
    """Copy already-produced data after the unchanged timing assertion failed."""
    import stat

    maximum, total_limit, manifest_reserve = 1 << 20, 2 << 20, 65536
    source_fd = parent_fd = output_fd = None
    opened = []
    retained_bytes = 0
    group = folder / 'native-timeout-failure'

    def require(condition, message):
        if not condition:
            raise ValueError(message)

    def stamp(info):
        return [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
                info.st_nlink, info.st_size, str(info.st_mtime_ns), str(info.st_ctime_ns)]

    def original_file(fd, parent, name, initial):
        current = os.fstat(fd)
        require(stat.S_ISREG(current.st_mode) and current.st_uid == os.geteuid()
                and stat.S_IMODE(current.st_mode) == 0o400 and current.st_nlink == 1
                and 0 < current.st_size <= maximum,
                'diagnostic original is not a bounded immutable private regular file')
        require(stamp(current) == initial
                == stamp(os.stat(name, dir_fd=parent, follow_symlinks=False)),
                'diagnostic original descriptor or pathname changed')

    def read_complete(fd, expected_size):
        blocks, length = [], 0
        while True:
            block = os.read(fd, min(65536, expected_size + 1 - length))
            if not block:
                break
            blocks.append(block)
            length += len(block)
            require(length <= expected_size, 'diagnostic original grew during reading')
        require(length == expected_size, 'diagnostic original is incomplete')
        return b''.join(blocks)

    def write_new(name, raw):
        nonlocal retained_bytes
        require(type(raw) is bytes and 0 < len(raw) <= maximum
                and retained_bytes + len(raw) <= total_limit,
                'complete diagnostic exceeds its fixed member or joint byte bound')
        descriptor = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                             | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=output_fd)
        try:
            position = 0
            while position < len(raw):
                count = os.write(descriptor, raw[position:position + 65536])
                require(count > 0, 'diagnostic write did not make progress')
                position += count
            os.fchmod(descriptor, 0o400)
            os.fsync(descriptor)
            identity = stamp(os.fstat(descriptor))
        finally:
            os.close(descriptor)
        descriptor = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC
                             | os.O_NONBLOCK, dir_fd=output_fd)
        try:
            original_file(descriptor, output_fd, name, identity)
            actual = read_complete(descriptor, len(raw))
            original_file(descriptor, output_fd, name, identity)
            require(actual == raw, 'complete diagnostic readback differs')
        finally:
            os.close(descriptor)
        retained_bytes += len(raw)
        return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}

    try:
        require(test.id() == NATIVE_TIMEOUT_TEST and type(evaluation) is dict,
                'diagnostic belongs only to the original native timeout assertion')
        records = test.client.records
        require(type(records) is list and records and type(records[-1]) is dict,
                'completed ToolClient observation is unavailable')
        record = records[-1]
        require(set(record) == {'tool', 'arguments', 'response', 'elapsed_ns'}
                and record['tool'] == 'hia_evaluate'
                and type(record['response']) is dict
                and record['response'].get('status') == 'completed'
                and record['response'].get('result') == evaluation,
                'last ToolClient observation does not bind the completed evaluation')
        # ToolClient has no original wire byte record here. This is its first
        # data encoding, using Python integers; it is never labelled raw wire.
        client_raw = (json.dumps({
            'schema': 'hepta.hia.native-timeout.tool-client-observation.v1',
            'origin': 'ToolClient.records[-1] after the original timing assertion failed',
            'original_wire_bytes_available': False,
            'encoding': 'first-stdlib-json-encoding-of-complete-in-memory-record',
            'record_index': len(records) - 1, 'record': record,
        }, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2) + '\n').encode('utf-8')
        receipt['tool_client_first_encoding_bytes'] = len(client_raw)
        require(len(client_raw) <= maximum, 'complete ToolClient observation exceeds its byte bound')
        sources = (
            ('measurements', 'measurements.original.json'),
            ('full_cost_ledger', 'cost-ledger.original.json'),
        )
        artifacts = Path(test.service.store.artifacts)
        require(artifacts.is_absolute() and artifacts == Path(test.service.store.root) / 'artifacts',
                'original artifact directory is unavailable')
        source_fd = os.open(artifacts, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        source_identity = stamp(os.fstat(source_fd))
        require(stat.S_ISDIR(source_identity[2]) and source_identity[3] == os.geteuid()
                and stat.S_IMODE(source_identity[2]) == 0o700,
                'original artifact directory is not private')
        receipt['artifact_references'] = {}
        receipt['observed_original_sizes'] = {}
        for field, destination in sources:
            reference = evaluation.get(field)
            require(type(reference) is dict and set(reference) == {'id', 'sha256', 'uri'}
                    and all(type(value) is str for value in reference.values())
                    and len(reference['sha256']) == 64
                    and all(value in '0123456789abcdef' for value in reference['sha256']),
                    'issued original artifact reference is unavailable')
            name = reference['sha256']
            receipt['artifact_references'][field] = dict(reference)
            descriptor = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC
                                 | os.O_NONBLOCK, dir_fd=source_fd)
            opened.append((descriptor, name, destination, reference, None))
            identity = stamp(os.fstat(descriptor))
            opened[-1] = (descriptor, name, destination, reference, identity)
            receipt['observed_original_sizes'][destination] = identity[6]
            original_file(descriptor, source_fd, name, identity)
        require(sum(identity[6] for _, _, _, _, identity in opened)
                + len(client_raw) + manifest_reserve <= total_limit,
                'complete original group exceeds its joint bound; no original body was read')
        parent_fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        parent_info = os.fstat(parent_fd)
        require(parent_info.st_uid == os.geteuid() and stat.S_IMODE(parent_info.st_mode) == 0o700,
                'existing evidence directory is not private')
        os.mkdir(group.name, 0o700, dir_fd=parent_fd)
        parent_identity = stamp(os.fstat(parent_fd))
        output_fd = os.open(group.name, os.O_RDONLY | os.O_DIRECTORY
                            | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=parent_fd)
        receipt['directory'] = str(group)
        receipt['members'] = {}
        receipt['original_body_reads_started'] = True
        for descriptor, name, destination, reference, identity in opened:
            original_file(descriptor, source_fd, name, identity)
            raw = read_complete(descriptor, identity[6])
            original_file(descriptor, source_fd, name, identity)
            require(sha256(raw).hexdigest() == reference['sha256'],
                    'complete original bytes differ from the issued artifact digest')
            receipt['members'][destination] = {
                **write_new(destination, raw), 'origin': 'unchanged-original-artifact-bytes',
                'artifact': dict(reference), 'source_identity': identity,
            }
        receipt['members']['tool-client-observation.json'] = {
            **write_new('tool-client-observation.json', client_raw),
            'origin': 'first-stdlib-json-encoding-of-complete-in-memory-record',
            'original_wire_bytes_available': False,
        }
        for descriptor, name, _, _, identity in opened:
            original_file(descriptor, source_fd, name, identity)
        require(stamp(os.fstat(source_fd)) == source_identity
                == stamp(os.stat(artifacts, follow_symlinks=False)),
                'original artifact directory changed during diagnostic retention')
        manifest = {
            'schema': 'hepta.hia.native-timeout.original-diagnostic.v1',
            'test': test.id(), 'diagnostic_only': True, 'qualification_granted': False,
            'original_timing_assertion_failed': True, 'original_assertion': str(failure),
            'capture_is_after_original_timing_sample': True,
            'raw_artifact_json_parsed_or_reserialized': False,
            'new_service_wire_vm_or_native_calls': 0,
            'member_limit_bytes': maximum, 'joint_limit_bytes': total_limit,
            'members': receipt['members'],
            'qualifier_report_completion_required': True,
            'original_qualification_status_changed': False,
        }
        manifest_raw = (json.dumps(manifest, ensure_ascii=False, allow_nan=False,
                                   sort_keys=True, indent=2) + '\n').encode('utf-8')
        require(len(manifest_raw) <= manifest_reserve, 'complete diagnostic manifest exceeds its reserve')
        receipt['manifest'] = {
            'name': 'DIAGNOSTIC.json', **write_new('DIAGNOSTIC.json', manifest_raw)}
        os.fsync(output_fd)
        os.fsync(parent_fd)
        require(stamp(os.fstat(parent_fd)) == parent_identity
                == stamp(os.stat(folder, follow_symlinks=False)),
                'evidence parent changed during diagnostic retention')
        require(stamp(os.fstat(output_fd))
                == stamp(os.stat(group.name, dir_fd=parent_fd, follow_symlinks=False)),
                'diagnostic directory pathname changed')
        for descriptor, name, _, _, identity in opened:
            original_file(descriptor, source_fd, name, identity)
        require(stamp(os.fstat(source_fd)) == source_identity
                == stamp(os.stat(artifacts, follow_symlinks=False)),
                'original artifact directory changed before diagnostic completion')
        receipt['retained_bytes'] = retained_bytes
    finally:
        close_error = None
        for descriptor in [item[0] for item in opened] + [output_fd, parent_fd, source_fd]:
            if descriptor is not None:
                try:
                    os.close(descriptor)
                except BaseException as error:
                    if close_error is None:
                        close_error = error
        if close_error is not None:
            raise close_error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument('--cold-report', type=Path)
    selection.add_argument('--manifest', type=Path)
    parser.add_argument('--development', action='store_true')
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--evidence-dir', '--fixture-evidence', dest='evidence_dir', type=Path)
    parser.add_argument('--module', action='append')
    parser.add_argument('--exclude', action='append', default=[], metavar='TEST_ID=REASON')
    args = parser.parse_args()
    if bool(args.manifest) != args.development:
        parser.error('--manifest requires --development; cold cannot be relabeled development')
    if args.cold_report and args.exclude:
        parser.error('qualified runs cannot exclude existing callers')
    if args.output.exists():
        parser.error('output already exists; preserve prior observations')
    exclusions = {}
    for value in args.exclude:
        name, equal, reason = value.partition('=')
        if not equal or not reason.strip() or name in exclusions:
            parser.error('exclusions require a unique test ID and reason')
        exclusions[name] = reason
    from hepta import hia_program_tools as program_tools
    from hepta.hia_agent_journal_native import TOOLS
    from hepta.hia_agent_service import HIAAgentService
    from hepta.hia_json_wire_native import NativeJsonWire, WireSession, SELECTOR, ORDINARY_PROFILE, installed_json_wire
    from tools.build_hia_json_wire import build, current_sources
    with ExitStack() as stack:
        if args.evidence_dir is None:
            folder = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='hia-wire-callers-')))
        else:
            folder = args.evidence_dir.absolute()
            folder.mkdir(mode=0o700, parents=True)
        if args.cold_report:
            outer = json.loads(args.cold_report.read_bytes())
            nested = json.loads(Path(outer['nested_report']).read_bytes())
            compiler = Path(nested['generations'][-1]['produced_image'])
            manifest = build(folder / 'wire', compiler, args.cold_report)
            scope = 'MATCHING_SOURCE_COLD_SELECTED_CALLERS'
        else:
            manifest = args.manifest.resolve(strict=True)
            scope = 'DEVELOPMENT_SELECTED_CALLERS_NOT_COLD_QUALIFICATION'
        cold_source_snapshot = current_sources() if args.cold_report else None
        image = installed_json_wire(str(manifest))
        manifest_raw = manifest.read_bytes()
        manifest_value = json.loads(manifest_raw)
        executable = (manifest.parent / manifest_value['image_path']).resolve(strict=True)
        executable_sha = sha256(executable.read_bytes()).hexdigest()
        source_names = ('hepta/hia_json_wire_native.py', 'hepta/hia_program_tools.py',
                        'hepta/hia_agent_store.py', 'tools/generate_hia_json_wire.py',
                        'examples/hia_bootstrap/json_wire.hepta', 'tools/qualify_hia_json_wire_native_callers.py')
        sources = {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in source_names}
        loaded = list(flatten(unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(name)
                                                for name in (args.module or DEFAULT_MODULES))))
        loaded_ids = [test.id() for test in loaded]
        if len(set(loaded_ids)) != len(loaded_ids):
            parser.error('loaded caller IDs are not unique')
        if set(exclusions) - set(loaded_ids):
            parser.error('an exclusion does not identify a loaded test')
        chosen = [test for test in loaded if test.id() not in exclusions]
        chosen_ids = [test.id() for test in chosen]
        executed_ids, retained_entries, encoder_entries = [], [], []
        calls, steps, tools_with_wire, tools_without_wire, per_test = Counter(), Counter(), Counter(), Counter(), {}
        current = ['outside-test']
        original_encode, original_step, original_call = NativeJsonWire.encode_ordinary, WireSession.step, HIAAgentService.call

        def forbidden_owner(*args, **kwargs):
            retained_entries.append(current[0])
            raise AssertionError('retained bounded-wire decision owner entered')

        def forbidden_encoder(*args, **kwargs):
            encoder_entries.append(current[0])
            raise AssertionError('host JSON encoder entered selected native wire')

        def encode(owner, *values, **options):
            if owner.image_sha256 != image.image_sha256:
                raise AssertionError('ordinary wire selected a different executable')
            calls['ordinary'] += 1
            per_test.setdefault(current[0], Counter())['ordinary_wire_calls'] += 1
            with patch.object(json.JSONEncoder, 'iterencode', forbidden_encoder):
                return original_encode(owner, *values, **options)

        def step(session, packet=None):
            result = original_step(session, packet)
            steps[str(result)] += 1
            per_test.setdefault(current[0], Counter())['native_step_returns'] += 1
            return result

        def call(service, tool, arguments):
            before = calls['ordinary']
            try:
                return original_call(service, tool, arguments)
            finally:
                name = tool if type(tool) is str else type(tool).__name__
                (tools_with_wire if calls['ordinary'] > before else tools_without_wire)[name] += 1

        timeout_diagnostics = []

        def retain_timeout(test, evaluation, failure):
            receipt = {
                'test': test.id(), 'diagnostic_only': True, 'qualification_granted': False,
                'original_assertion': str(failure), 'status': 'UNAVAILABLE',
                'capture_completed': False, 'evidence_dir_retained': args.evidence_dir is not None,
                'original_body_reads_started': False,
                'member_limit_bytes': 1 << 20, 'joint_limit_bytes': 2 << 20,
                'original_wire_bytes_available': False,
            }
            timeout_diagnostics.append(receipt)
            try:
                if len(timeout_diagnostics) != 1:
                    raise ValueError('native timeout diagnostic was already attempted; no retry')
                retain_native_timeout_originals(test, evaluation, failure, folder, receipt)
            except BaseException as error:
                message = str(error)
                receipt['error'] = {'type': type(error).__name__, 'message': message[:1024],
                                    'message_truncated': len(message) > 1024}
                failure.add_note('Original native timeout diagnostics unavailable: '
                                 + type(error).__name__ + ': ' + message[:1024])
            else:
                receipt['status'] = 'RETAINED' if args.evidence_dir is not None else 'TEMPORARY_ONLY'
                receipt['capture_completed'] = True

        class Result(unittest.TextTestResult):
            def startTest(self, test):
                current[0] = test.id()
                executed_ids.append(test.id())
                if test.id() == NATIVE_TIMEOUT_TEST:
                    test._retain_native_timeout_failure = retain_timeout
                super().startTest(test)
            def stopTest(self, test):
                super().stopTest(test)
                current[0] = 'outside-test'

        started = time.monotonic()
        with (patch.dict(os.environ, {SELECTOR: str(manifest)}),
              patch.object(program_tools, '_reference_bounded_json_wire', forbidden_owner),
              patch.object(NativeJsonWire, 'encode_ordinary', encode),
              patch.object(WireSession, 'step', step),
              patch.object(HIAAgentService, 'call', call)):
            result = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(unittest.TestSuite(chosen))
        stable = (manifest.read_bytes() == manifest_raw
                  and sha256(executable.read_bytes()).hexdigest() == executable_sha
                  and all(sha256((ROOT / name).read_bytes()).hexdigest() == value for name, value in sources.items()))
        cold_stable = current_sources() == cold_source_snapshot if args.cold_report else None
        stable = stable and cold_stable is not False
        # This retained caller gate covers the original public ordinals 1..11.
        all_tools = set(TOOLS[:11]) <= set(tools_with_wire)
        anomalies = (result.failures, result.errors, result.skipped, result.expectedFailures, result.unexpectedSuccesses)
        passed = (bool(chosen_ids) and result.testsRun == len(chosen_ids) and executed_ids == chosen_ids
                  and not any(anomalies) and not retained_entries and not encoder_entries
                  and bool(calls['ordinary']) and bool(steps) and all_tools and stable)
        report = {
            'schema': 'hepta.hia.json-wire-selected-callers.v1', 'status': 'PASS' if passed else 'FAIL_OR_INCOMPLETE',
            'scope': scope, 'python': sys.version, 'executable': sys.executable, 'platform': platform.platform(),
            'loaded_test_ids': loaded_ids, 'chosen_test_ids': chosen_ids, 'executed_test_ids': executed_ids,
            'tests_loaded': len(loaded_ids), 'tests_chosen': len(chosen_ids), 'tests_run': result.testsRun,
            'failures': [{'test': test.id(), 'trace': trace} for test, trace in result.failures],
            'errors': [{'test': test.id(), 'trace': trace} for test, trace in result.errors],
            'skipped': [{'test': test.id(), 'reason': reason} for test, reason in result.skipped],
            'expected_failures': [{'test': test.id(), 'trace': trace} for test, trace in result.expectedFailures],
            'unexpected_successes': [test.id() for test in result.unexpectedSuccesses],
            'explicit_development_exclusions': exclusions, 'retained_owner_forbidden': True,
            'retained_owner_entries': retained_entries, 'host_encoder_forbidden_inside_native_owner': True,
            'host_encoder_entries': encoder_entries, 'ordinary_wire_calls': calls['ordinary'],
            'actual_native_step_returns': dict(steps), 'per_test_entries': {k: dict(v) for k, v in per_test.items()},
            'all_eleven_agent_tools_entered_selected_wire': all_tools,
            'agent_tools_with_native_wire': dict(tools_with_wire), 'agent_tools_without_native_wire': dict(tools_without_wire),
            'source_sha256': sources, 'manifest': manifest_value, 'manifest_path': str(manifest),
            'image_sha256': image.image_sha256, 'source_manifest_image_stable': stable,
            'matching_cold_source_closure_stable': cold_stable,
            'ordinary_entry_profile': ORDINARY_PROFILE, 'wall_seconds': time.monotonic() - started,
            'evidence_dir': str(folder), 'evidence_dir_retained': args.evidence_dir is not None,
            'native_timeout_failure_diagnostics': timeout_diagnostics,
            'subprocesses_inherit_selector': True, 'subprocess_entries_in_parent_counters': False,
            'default_whole_regression_claimed': False, 'sqlite_durability_replaced': False,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
        print(json.dumps({'status': report['status'], 'report': str(args.output),
                          'tests_run': result.testsRun, 'scope': scope, 'all_eleven_tools': all_tools}), flush=True)
        return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
