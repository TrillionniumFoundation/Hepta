"""Qualify current package sources and the complete retained 620 source gates.

The current response successor is checked against actual physical files. Its
complete inverse supplies separately labelled historical data. Every file in
the 5,489-file retained package domain must match its fixed whole-byte endpoint
and mode before the original, unchanged qualifier runs its 11 + 27 methods.
The original two 120-second child bounds remain in that retained qualifier.
Current source-only controls run separately; no native image is executed here.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import time
import traceback

ROOT = Path(__file__).absolute().parents[1]
SELF = 'tools/qualify_hia_current_release_package_support.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
RETAINED_COMMIT = '620d2eb097ac9fcdccb8c0251258d3b5c8cc6eb9'
RETAINED_DOMAIN_COUNT = 5489
RETAINED_DOMAIN_BYTES = 443214054
RETAINED_DOMAIN_SHA256 = 'c0b7e2de782ea4f654f4210bcb5ede021533f2fb2ddcad73de9ae1132d17adb7'
OLD_SUPPORT = 'tools/hia_release_package_support.py'
OLD_PROFILE = 'docs/HIA_RELEASE_PACKAGE_SUPPORT_V1.json'
OLD_QUALIFIER = 'tools/qualify_hia_release_package_support.py'
OWNER_SOURCES = ('tools/hia_reference_fixture_process_owner.py',
                 'tools/hia_selfhost_process_owner.py')
OLD_PINS = {
    OLD_SUPPORT: {'bytes': 17347, 'sha256': '89a4d971954ed11df378bead1d1edf60a7923414df63e10785ad1fbb3cc05211'},
    OLD_PROFILE: {'bytes': 1877312, 'sha256': '21f69bc6d353a427c7cc30c2705a9cd3066c7e8ccc6ddb71fb4d1e184f220b45'},
    OLD_QUALIFIER: {'bytes': 10063, 'sha256': 'bc0830c5f5b3f8a88bd874cf6f066ed4a75cc3d500f0db7ed707b36e12bc0262'},
}
CURRENT_MODULES = ('tests.test_hia_ndu_response_binding_identity',
                   'tests.test_hia_retained_installed_proof_source')
CURRENT_COUNTS = (8, 5)
OLD_MODULES = ('tests.test_hia_release_package_support',
               'tests.test_hia_borrowed_u64_ndu',
               'tests.test_hia_current_caller_input_profile')
OLD_COUNTS = (11, 12, 15)
WRAPPER_SECONDS = 600
CURRENT_CONTROL_SECONDS = 120


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable source bytes required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode()


def check_deadline(deadline):
    if time.monotonic() > deadline:
        raise TimeoutError('original current-source 600-second wrapper limit exceeded')


def retained_domain(profile_raw, support_raw):
    """Derive the complete 620 endpoint from the unchanged fixed V1 authority."""
    require(pin(profile_raw) == OLD_PINS[OLD_PROFILE]
            and pin(support_raw) == OLD_PINS[OLD_SUPPORT],
            'complete retained package authority or reader differs')
    selected = json.loads(profile_raw)
    rows = {name: {'bytes': row['bytes'], 'sha256': row['sha256'], 'mode': int(row['mode'], 8)}
            for name, row in selected['historical_inputs'].items()}
    require(len(rows) == 5477, 'complete preceding package input domain differs')
    for group in ('source_relations', 'current_trace_sources'):
        for name, row in selected[group].items():
            require(name in rows, 'retained current endpoint has no preceding input')
            expected = row['after'] if group == 'source_relations' else row
            rows[name].update(expected)
    for name, expected in selected['fixed_added_inputs'].items():
        require(name not in rows, 'retained added support overlaps its preceding domain')
        rows[name] = {**expected, 'mode': 0o644}
    for name in (OLD_SUPPORT, OLD_PROFILE):
        require(name not in rows, 'retained authority is duplicated in its domain')
        rows[name] = {**OLD_PINS[name], 'mode': 0o644}
    require(len(rows) == RETAINED_DOMAIN_COUNT
            and sum(row['bytes'] for row in rows.values()) == RETAINED_DOMAIN_BYTES
            and sha256(wire(rows)).hexdigest() == RETAINED_DOMAIN_SHA256,
            'complete 620 package endpoint inventory differs')
    return rows


def selected_historical_file(capture, name, expected, previous):
    """The real current read always happens before any comparison is selected."""
    actual = capture.read(name)
    current_mode = stat.S_IMODE(capture.rows[name][1][2])
    require(current_mode == expected['mode'], 'current package source mode differs: ' + name)
    restored = previous.get(name, actual)
    require(pin(restored) == {key: expected[key] for key in ('bytes', 'sha256')},
            'complete retained package endpoint differs: ' + name)
    return restored, expected['mode']


def declared_ids(name, raw, expected):
    ids = sorted(name + '.' + group.name + '.' + node.name
                 for group in ast.parse(raw).body if isinstance(group, ast.ClassDef)
                 for node in group.body
                 if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith('test_'))
    require(len(ids) == len(set(ids)) == expected,
            'complete declared source control domain differs: ' + name)
    return ids


def complete_result(value, ids):
    require(type(value.get('tests')) is int and value['tests'] == len(ids)
            and value.get('passed') is True and sorted(value.get('ids', [])) == sorted(ids)
            and all(type(value.get(key)) is int and value[key] == 0 for key in
                    ('failures', 'errors', 'skips', 'expected_failures', 'unexpected_successes'))
            and value.get('bytecode_writes_disabled') is True
            and value.get('pycache_prefix_still_empty') is True,
            'strict complete source control result differs')


def complete_legacy_report(value, eleven, twenty_seven):
    require(value.get('schema') == 'hepta.hia.release-package-support-qualification.v1'
            and value.get('passed') is True
            and value.get('qualifier_import_cache_still_empty') is True
            and all(value.get(key) is False for key in
                    ('current_native_execution_claimed', 'whole_cold_qualified', 'whole_installation_qualified')),
            'original retained qualifier result or scope differs')
    calls = value.get('calls')
    require(type(calls) is list and len(calls) == 2
            and [row.get('label') for row in calls] == ['current-package-controls', 'original-package27'],
            'both complete original source gates are required')
    for row, ids in zip(calls, (eleven, twenty_seven), strict=True):
        require(row.get('timeout_seconds') == 120 and type(row['timeout_seconds']) is int
                and row.get('status') == 'completed' and type(row.get('returncode')) is int
                and row['returncode'] == 0 and row.get('expected_count') == len(ids),
                'original 120-second control call differs')
        complete_result(row['result'], ids)
    historical = value['historical_fixture']
    require(historical['original_tests_passed'] is True
            and historical['terminal_fixture_verified'] is True
            and historical['actual_current_capture_rewritten'] is False
            and historical['current_product_execution_qualified'] is False
            and sorted(historical['complete_original_test_ids']) == sorted(twenty_seven),
            'original physical 27-method fixture was not completely verified')


def verify_legacy_outputs(output, report):
    """Read the complete original child files, not just their parent summary."""
    for row in report['calls']:
        label = row['label']
        for suffix in ('stdout', 'stderr'):
            require(pin((output / (label + '.' + suffix)).read_bytes()) == row[suffix],
                    'original complete child output differs: ' + label + '.' + suffix)
        raw = (output / (label + '.json')).read_bytes()
        require(json.loads(raw) == row['result'],
                'original complete child result differs: ' + label)


def publish_report(output, report, started, deadline):
    """A final synchronous write cannot grant success past the same deadline."""
    report['elapsed_seconds'] = time.monotonic() - started
    path = output / 'report.json'
    if time.monotonic() > deadline:
        report['passed'] = False
        report['wrapper_deadline_exceeded'] = True
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    if time.monotonic() > deadline:
        report['passed'] = False
        report['wrapper_deadline_exceeded'] = True
        report['elapsed_seconds'] = time.monotonic() - started
        path.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')


def run_child(command, *, cwd, env, output, label, deadline, limit, row):
    from tools import hia_reference_fixture_process_owner as owner
    check_deadline(deadline)
    remaining = deadline - time.monotonic()
    timeout = remaining if limit is None else min(limit, remaining)
    row.update(command=list(command), timeout_seconds=timeout, status='started')
    started = time.monotonic()
    stdout, stderr = output / (label + '.stdout'), output / (label + '.stderr')
    receipt = output / (label + '.owner.json')
    try:
        owned = owner.run_owned(list(command), cwd=cwd, env=env,
                                stdout_path=stdout, stderr_path=stderr, receipt_path=receipt,
                                qualification_seconds=timeout)
        row.update(owner=owned, returncode=owned.get('returncode'),
                   status='timeout' if owned.get('timed_out') is True else 'completed')
        cleanup = owned.get('cleanup', {})
        require(cleanup.get('complete') is True and cleanup.get('observed_echild') is True
                and cleanup.get('leader_reaped') is True
                and cleanup.get('deadline_exceeded') is False
                and cleanup.get('errors') == [] and cleanup.get('remaining_direct_children') == [],
                'complete source control ownership or cleanup is unconfirmed: ' + label)
        check_deadline(deadline)
        require(owned.get('status') == 'OWNED_PROCESS_COMPLETED'
                and owned.get('returncode') == 0 and owned.get('timed_out') is False
                and owned.get('exit_observed_before_deadline') is True
                and not any(event.get('kind') == 'owned_child_sigkill' for event in owned.get('events', [])),
                'complete source control failed or left a live descendant: ' + label)
    except BaseException as error:
        row['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        row['elapsed_seconds'] = time.monotonic() - started
        for name, path in (('stdout', stdout), ('stderr', stderr)):
            if path.exists():
                row[name] = pin(path.read_bytes())
        if receipt.exists():
            row['owner_receipt'] = pin(receipt.read_bytes())


def qualify(root, output):
    started = time.monotonic()
    deadline = started + WRAPPER_SECONDS
    root, output = Path(root).absolute(), Path(output).absolute()
    require(root == ROOT and not output.is_relative_to(root),
            'current package qualifier must execute its selected source and separate evidence')
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    cache = output / 'current-qualifier-import-cache'
    cache.mkdir(mode=0o700)
    sys.pycache_prefix, sys.dont_write_bytecode = str(cache), True
    if __package__ in (None, ''):
        sys.path.insert(0, str(root))
    from tools import hia_release_package_support as support
    from tools import hia_ndu_response_binding_successor as response
    from tools import hia_reference_fixture_process_owner as owner
    require(Path(support.__file__).absolute() == root / OLD_SUPPORT
            and Path(response.__file__).absolute() == root / response.SELF,
            'current package qualifier imported a different physical source')
    report = {'schema': 'hepta.hia.current-release-package-source-qualification.v1',
              'passed': False, 'scope': 'ACTUAL_CURRENT_SOURCE13_AND_EXPLICIT_620_ORIGINAL11_PLUS27',
              'wrapper_budget_seconds': WRAPPER_SECONDS, 'original_nested_control_seconds': [120, 120],
              'current_source_control_seconds': CURRENT_CONTROL_SECONDS,
              'historical_source_commit': RETAINED_COMMIT,
              'historical_domain_count': RETAINED_DOMAIN_COUNT,
              'historical_domain_sha256': RETAINED_DOMAIN_SHA256,
              'native_execution_claimed': False, 'whole_cold_qualified': False,
              'whole_installation_qualified': False, 'historical_test_bodies_changed': False,
              'current_tests': {}, 'historical_tests': {}, 'calls': []}
    capture = None

    def save():
        publish_report(output, report, started, deadline)

    try:
        actual_umask = os.umask(0)
        os.umask(actual_umask)
        require(actual_umask == 0o022, 'recorded source-mode controls require original umask 022')
        report['umask'] = oct(actual_umask)
        capture = support.Inputs(root)
        require(capture.read(SELF) == EXECUTED_SOURCE, 'executing current source qualifier changed')
        require(Path(owner.__file__).absolute() == root / OWNER_SOURCES[0],
                'current package qualifier imported a different physical process owner')
        report['process_owner_sources'] = {name: pin(capture.read(name)) for name in OWNER_SOURCES}
        report['process_owner_source_relation'] = owner.source_relation()
        selected = response.profile(capture.read)
        previous = response.package_predecessors(capture.read, selected)
        expected = retained_domain(capture.read(OLD_PROFILE), capture.read(OLD_SUPPORT))
        original_qualifier = capture.read(OLD_QUALIFIER)
        require(pin(original_qualifier) == OLD_PINS[OLD_QUALIFIER], 'complete original qualifier changed')
        constants = {node.targets[0].id: ast.literal_eval(node.value)
                     for node in ast.parse(original_qualifier).body
                     if isinstance(node, ast.Assign) and len(node.targets) == 1
                     and isinstance(node.targets[0], ast.Name) and node.targets[0].id == 'CHILD'}
        child_source = constants['CHILD']
        require(type(child_source) is str, 'original strict child runner is not literal source')
        current_ids = []
        for module, count in zip(CURRENT_MODULES, CURRENT_COUNTS, strict=True):
            raw = capture.read(module.replace('.', '/') + '.py')
            current_ids.extend(declared_ids(module, raw, count))
        current_cache = output / 'current-source13-import-cache'
        current_cache.mkdir(mode=0o700)
        current_report = output / 'current-source13.json'
        row = {'label': 'actual-current-source13', 'scope': 'ACTUAL_CURRENT_PHYSICAL_SOURCE', 'expected_count': 13}
        report['calls'].append(row)
        save()
        run_child([sys.executable, '-I', '-B', '-X', 'pycache_prefix=' + str(current_cache), '-c', child_source,
                   str(root), str(current_report), '13', str(current_cache), *CURRENT_MODULES],
                  cwd=root, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'), output=output,
                  label='current-source13', deadline=deadline, limit=CURRENT_CONTROL_SECONDS, row=row)
        current = json.loads(current_report.read_bytes())
        complete_result(current, current_ids)
        report['current_tests'] = {'passed': True, 'tests': 13, 'ids': current_ids,
                                   'report': pin(current_report.read_bytes()), 'native_execution_claimed': False}
        capture.verify()
        with tempfile.TemporaryDirectory(prefix='hia-retained-620-', dir=output) as temporary:
            fixture_root = Path(temporary)
            files, original_ids = {}, {}
            for name, endpoint in sorted(expected.items()):
                check_deadline(deadline)
                raw, mode = selected_historical_file(capture, name, endpoint, previous)
                destination = fixture_root / name
                destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                with destination.open('xb') as stream:
                    stream.write(raw)
                destination.chmod(mode)
                files[name] = {**pin(raw), 'mode': mode}
            require(files == expected, 'complete materialized 620 package differs')
            fixture = support.Inputs(fixture_root)
            for name, endpoint in expected.items():
                check_deadline(deadline)
                raw = fixture.read(name)
                require(pin(raw) == {key: endpoint[key] for key in ('bytes', 'sha256')}
                        and stat.S_IMODE(fixture.rows[name][1][2]) == endpoint['mode'],
                        'physical retained package readback differs')
            for module, count in zip(OLD_MODULES, OLD_COUNTS, strict=True):
                original_ids[module] = declared_ids(module, fixture.read(module.replace('.', '/') + '.py'), count)
            inventory = output / 'retained-620-source-inventory.json'
            inventory.write_bytes(wire(files))
            report['retained_fixture'] = {'scope': 'PHYSICAL_620_DATA_ONLY', 'source_commit': RETAINED_COMMIT,
                'files': len(files), 'bytes': RETAINED_DOMAIN_BYTES, 'inventory': pin(inventory.read_bytes()),
                'all_complete_endpoints_and_modes_verified': True, 'terminal_fixture_verified': False,
                'actual_current_capture_rewritten': False, 'current_native_execution_qualified': False}
            capture.verify()
            legacy_output = output / 'original-620-qualifier'
            row = {'label': 'retained-620-original11-plus27', 'scope': 'EXPLICIT_PHYSICAL_HISTORICAL_620',
                   'original_qualifier': dict(OLD_PINS[OLD_QUALIFIER]), 'expected_count': 38}
            report['calls'].append(row)
            save()
            run_child([sys.executable, '-I', '-B', str(fixture_root / OLD_QUALIFIER),
                       '--source', str(fixture_root), '--output', str(legacy_output)],
                      cwd=fixture_root, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'), output=output,
                      label='original-620-qualifier', deadline=deadline, limit=None, row=row)
            old_report_raw = (legacy_output / 'report.json').read_bytes()
            old_report = json.loads(old_report_raw)
            eleven = original_ids[OLD_MODULES[0]]
            twenty_seven = original_ids[OLD_MODULES[1]] + original_ids[OLD_MODULES[2]]
            complete_legacy_report(old_report, eleven, twenty_seven)
            verify_legacy_outputs(legacy_output, old_report)
            fixture.verify()
            report['retained_fixture']['terminal_fixture_verified'] = True
            report['historical_tests'] = {'passed': True, 'source_commit': RETAINED_COMMIT,
                'original_qualifier_report': pin(old_report_raw), 'original_qualifier_source': dict(OLD_PINS[OLD_QUALIFIER]),
                'original_counts': [11, 27], 'original_test_ids': eleven + twenty_seven,
                'nested_scopes_are_historical_relative_to_current_source': True,
                'current_native_execution_qualified': False}
        require(response.package_predecessors(capture.read, response.profile(capture.read)) == previous,
                'complete current-to-620 relation changed after original tests')
        capture.verify()
        require(sys.pycache_prefix == str(cache) and sys.dont_write_bytecode and not any(cache.iterdir()),
                'current qualifier import policy or cache changed')
        report['current_physical_sources'] = {name: {**pin(raw), 'mode': stat.S_IMODE(identity[2])}
                                              for name, (raw, identity) in capture.rows.items()}
        report['current_capture_verified_after_all_tests'] = True
        report['retained_fixture_removed_after_terminal_capture'] = True
        check_deadline(deadline)
        report['passed'] = True
    except BaseException:
        report['passed'] = False
        report['error'] = traceback.format_exc()
        raise
    finally:
        if capture is not None:
            try:
                capture.verify()
            except BaseException:
                report['passed'] = False
                report['terminal_capture_error'] = traceback.format_exc()
        if time.monotonic() > deadline:
            report['passed'] = False
            report['wrapper_deadline_exceeded'] = True
        save()
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    result = qualify(args.source, args.output)
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
