"""Independent Slot v4 public readback; retain every complete v3 raw stream.

The already defined snapshot-v3 boundary makes measurement atomic with respect
to cyclic collection.  This version additionally treats only the actual
process-wide collector return at a declared original callsite as telemetry.
No product lifetime, event, exception, order or other observation is omitted.
"""
from __future__ import annotations
import argparse
import ast
import hashlib
from itertools import zip_longest
import json
from pathlib import Path
import sys

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tests.hia_slot_operations_qualification_support import (
    ORIGINAL_SECONDS, CANDIDATE_SECONDS, TOTAL_SECONDS, CLEANUP_SECONDS,
    ORACLE_SHA256, admit_originals, admit_cases, admit_product, canonical,
    checked_int, pin, read_json, regular_bytes, sha, successful_exit,
    unique_pairs, write_json,
)
from tools.read_hia_slot_operations_observations import (
    RAW_FILES as ORIGINAL_RAW_FILES, require, typed_equal, read_lines, leaves,
    compare as compare_raw,
)
from tools.read_hia_slot_mechanical_observations import admit_capture_revision

CONTRACT = 'hepta.slot-operations.public-observations.v4'
CAPTURE_VERSION = 'deferred-json-snapshots-v3'
WITNESS_SCHEMA = 'hepta.slot-operations.actual-collector-witness.v4'
WRAPPER = 'tests/hia_slot_public_observer_v4.py'
V4_SOURCES = (
    WRAPPER, 'tools/read_hia_slot_public_observations_v4.py',
    'tools/qualify_hia_slot_public_observations_v4.py',
    'tests/test_hia_slot_public_observations_v4.py',
    'docs/HIA_SLOT_PUBLIC_OBSERVATIONS_V4.md',
)
RAW_FILES = (*ORIGINAL_RAW_FILES, 'collector-witness.json',
             'public-observations.jsonl', 'contract.json')
VM_DISPATCH_PROFILE = 'hepta.hia.independent-vm.prepared-dispatch.v1'
VM_DISPATCH_SOURCES = (
    "hepta/hia_program_runtime.py",
    "hepta/hia_program_runtime_prepared.py",
    "hepta/hia_program_runtime_dispatch.py",
    "tests/hia_independent_vm.py",
    "tests/hia_slot_operations_observer.py",
    "tools/build_hia_slot_operations.py",
    "tools/read_hia_slot_public_observations_v4.py",
    "tests/test_hia_program_runtime_dispatch.py",
    "tests/test_hia_independent_vm_dispatch.py",
    "docs/HIA_INDEPENDENT_VM_DISPATCH_V1.md",
    "MANIFEST.in",
    "tests/hia_runtime_dispatch_source_history.py",
    "tests/hia_bootstrap_observer_recovery_history.py",
    "tests/fixtures/hia_runtime_dispatch_observer_successor_v1.json",
    "tests/fixtures/hia_bootstrap_observer_metadata_successor_v1.json",
    "tests/hia_service_bootstrap_observer.py",
)


def admit_vm_dispatch(admission, counts, product_pins):
    """Pure-data admission of the explicitly bound independent VM successor."""
    require(type(admission) is dict
            and admission.get('kind') == 'INDEPENDENT_VM_COMPONENT_INJECTION'
            and admission.get('native_mapping') is False
            and admission.get('native_cold_qualification') is False,
            'VM was misrepresented as native admission')
    for key, expected in (('step_limit', 4_000_000), ('scratch_bytes', 16 << 20),
                          ('call_depth', 128)):
        checked_int(admission.get(key), expected)
    require(typed_equal(admission.get('source'),
                        product_pins['examples/hia_bootstrap/slot_operations.hepta']),
            'VM controller source binding differs')
    value = admission.get('dispatch')
    require(type(value) is dict and set(value) == {
        'profile', 'sources', 'canonical_program_sha256', 'structured_program_sha256',
        'instructions', 'relations_sha256', 'preparation_scope',
        'preparation_wall_ns', 'preparation_process_cpu_ns',
        'fresh_machine_per_entry', 'native_fallback', 'package_fallback'},
        'VM dispatch declaration is missing or has undeclared fields')
    require(value['profile'] == VM_DISPATCH_PROFILE
            and value['fresh_machine_per_entry'] is True
            and value['native_fallback'] is False and value['package_fallback'] is False
            and value['preparation_scope'] == 'assembly-verification-metadata-dispatch',
            'VM dispatch profile, freshness or independence differs')
    require(set(VM_DISPATCH_SOURCES) <= product_pins.keys()
            and typed_equal(value['sources'],
                            {name: product_pins[name] for name in VM_DISPATCH_SOURCES}),
            'VM dispatch complete source closure differs')
    require(typed_equal(value['sources']['tests/hia_independent_vm.py'],
                        {'bytes': 331, 'sha256':
                         'f51700bc8bb36f3eaacc1fdb092c19d9db2d498342e8fbd4f73f6b5b416cb3cb'}),
            'the independent no-package interpreter was replaced')
    for key in ('canonical_program_sha256', 'structured_program_sha256', 'relations_sha256'):
        digest = value[key]
        if key == 'structured_program_sha256' and digest is None:
            continue
        require(type(digest) is str and len(digest) == 64
                and all(c in '0123456789abcdef' for c in digest),
                'VM prepared bytes or relation digest differs')
    for key in ('instructions', 'preparation_wall_ns', 'preparation_process_cpu_ns'):
        checked_int(value[key])
        require(value[key] > 0, 'VM preparation cost or instruction count is absent')
    checked_int(counts.get('returned_entries'))
    require(counts['returned_entries'] > 0, 'VM executed no complete entries')
    checked_int(counts.get('dispatch_entries'), counts['returned_entries'])
    checked_int(counts.get('fallback_entries'), 0)
    checked_int(counts.get('steps_total'))
    require(counts['returned_entries'] <= counts['steps_total']
            <= counts['returned_entries'] * admission['step_limit'],
            'VM actual tick accounting differs')
    return value


class Captures:
    """One exact binding for every consumed input, re-read as one final set."""
    def __init__(self):
        self.files = {}

    def capture(self, path, expected=None):
        # Preserve the consumed directory entry: resolving the leaf first
        # would turn a forbidden symlink into an apparently regular input.
        path = Path(path).absolute()
        actual = pin(path)
        if expected is not None:
            require(typed_equal(actual, expected), 'bound evidence changed: ' + str(path))
        if str(path) in self.files:
            require(typed_equal(actual, self.files[str(path)]),
                    'previously consumed input changed: ' + str(path))
        self.files[str(path)] = actual
        return actual

    def json(self, path):
        before = self.capture(path)
        raw = regular_bytes(path)
        require(typed_equal({'bytes': len(raw), 'sha256': sha(raw)}, before),
                'consumed JSON bytes differ from their prior binding: ' + str(path))
        value = json.loads(raw, object_pairs_hook=unique_pairs,
            parse_constant=lambda item: (_ for _ in ()).throw(ValueError(item)))
        self.capture(path, before)
        return value

    def rows(self, path):
        before = self.capture(path)
        digest, size = hashlib.sha256(), 0
        for value in read_lines(path):
            # read_lines already requires each consumed line to equal these
            # canonical bytes. Bind those same bytes, not a later path reread.
            raw = canonical(value) + b'\n'
            digest.update(raw)
            size += len(raw)
            yield value
        require(typed_equal({'bytes': size, 'sha256': digest.hexdigest()}, before),
                'consumed JSONL bytes differ from their prior binding: ' + str(path))
        self.capture(path, before)

    def stable(self):
        for path, expected in self.files.items():
            require(typed_equal(pin(path), expected),
                    'terminal evidence set changed: ' + path)


def declared_collections(cases):
    ids = []
    for case in cases:
        require(type(case) is dict and type(case.get('id')) is str
                and type(case.get('settings')) is dict, 'invalid frozen case')
        declared = case['settings'].get('collect', False)
        require(type(declared) is bool, 'collector declaration is not an exact bool')
        if declared:
            ids.append(case['id'])
    require(len(ids) == len(set(ids)), 'duplicate explicit collector case')
    return ids


def collector_line(oracle_root):
    raw = regular_bytes(Path(oracle_root) / 'observe_originals.py')
    require(sha(raw) == ORACLE_SHA256, 'original observer source changed')
    tree = ast.parse(raw)
    worlds = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'World']
    require(len(worlds) == 1, 'original World differs')
    methods = [n for n in worlds[0].body if isinstance(n, ast.FunctionDef) and n.name == 'observe']
    require(len(methods) == 1, 'original observe method differs')
    calls = [n for n in ast.walk(methods[0]) if isinstance(n, ast.Call)
             and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
             and n.func.value.id == 'gc' and n.func.attr == 'collect']
    require(len(calls) == 1 and not calls[0].args and not calls[0].keywords,
            'original explicit collector call differs')
    return calls[0].lineno


def witness_counts(value, cases, input_pin, oracle_root):
    ids = declared_collections(cases)
    require(type(value) is dict and value.get('schema') == WITNESS_SCHEMA
            and value.get('contract') == CONTRACT
            and typed_equal(value.get('input'), input_pin)
            and value.get('ordered_explicit_ids') == ids
            and value.get('oracle_sha256') == ORACLE_SHA256
            and value.get('function') == 'World.observe'
            and value.get('collector_line') == collector_line(oracle_root),
            'actual collector witness source or input differs')
    require(value.get('errors') == [] and value.get('builtin_unchanged') is True
            and value.get('other_callbacks_unchanged') is True
            and value.get('own_callback_removed') is True
            and value.get('original_method_code_verified') is True,
            'actual builtin collector or callback ownership differs')
    config = value.get('gc_before')
    require(type(config) is dict and set(config) == {'enabled', 'threshold', 'debug'}
            and type(config['enabled']) is bool and type(config['debug']) is int
            and type(config['threshold']) is list and len(config['threshold']) == 3
            and all(type(x) is int for x in config['threshold'])
            and typed_equal(config, value.get('gc_after')),
            'collector configuration was not preserved')
    events = value.get('events')
    require(type(events) is list and len(events) == 2 * len(ids),
            'actual explicit collector calls are incomplete')
    counts = {}
    for index, identity in enumerate(ids):
        start, stop = events[2 * index:2 * index + 2]
        for event, phase in ((start, 'start'), (stop, 'stop')):
            require(type(event) is dict and set(event) == {
                'id', 'phase', 'generation', 'collected', 'uncollectable'},
                'actual collector event shape differs')
            require(event['id'] == identity and event['phase'] == phase
                    and type(event['generation']) is int and event['generation'] == 2
                    and type(event['collected']) is int and event['collected'] >= 0
                    and type(event['uncollectable']) is int and event['uncollectable'] >= 0,
                    'actual collector order, generation or counters differ')
        require(start['collected'] == start['uncollectable'] == 0,
                'collector start counters are not zero')
        counts[identity] = stop['collected'] + stop['uncollectable']
    return counts


def public_record(row, case, counts, selector=None):
    """Remove precisely one declared literal observer counter, never a field family."""
    require(type(row) is dict and row.get('id') == case['id'], 'wrong observation identity')
    events = row.get('events')
    require(type(events) is list and all(type(event) is dict for event in events),
            'original event sequence differs')
    begins = [i for i, event in enumerate(events) if event.get('event') == 'observer.gc.begin']
    ends = [i for i, event in enumerate(events) if event.get('event') == 'observer.gc.end']
    declared = case['settings'].get('collect', False)
    require(type(declared) is bool, 'invalid collector declaration')
    if not declared:
        require(not begins and not ends and case['id'] not in counts and selector is None,
                'undeclared explicit collector event')
        return row, None
    require(len(begins) == len(ends) == 1 and begins[0] < ends[0],
            'declared original collector event pair differs')
    actual_selector = {'begin': begins[0], 'end': ends[0]}
    if selector is not None:
        require(typed_equal(actual_selector, selector),
                'collector event position differs from the independent original')
    begin, end = events[begins[0]], events[ends[0]]
    require(begin.get('phase') == end.get('phase') == 'explicit-gc'
            and type(end.get('values')) is dict and set(end['values']) == {'collected'},
            'literal explicit collector event changed')
    number = end['values']['collected']
    require(type(number) is int and number >= 0 and case['id'] in counts
            and number == counts[case['id']],
            'raw collector return does not equal the actual builtin stop')
    projected_events = list(events)
    projected_events[ends[0]] = {**end, 'values': {}}
    return {**row, 'events': projected_events}, actual_selector


def verify_public_stream(observed, cases, counts, captures):
    raw = captures.rows(Path(observed) / 'observations.jsonl')
    public = captures.rows(Path(observed) / 'public-observations.jsonl')
    selectors = {}
    for case in cases:
        row = next(raw, None)
        projected = next(public, None)
        require(row is not None and projected is not None, 'complete raw/public stream ended early')
        expected, selector = public_record(row, case, counts)
        require(typed_equal(projected, expected), 'public stream is not the exact fixed raw projection')
        selectors[case['id']] = selector
    require(next(raw, None) is None and next(public, None) is None,
            'raw/public stream has unconsumed records')
    return selectors


def compare_public(expected, actual, output, cases, expected_counts, actual_counts, captures):
    left, right = captures.rows(expected), captures.rows(actual)
    count = differing = leaf_count = 0
    with Path(output).open('xb') as stream:
        for case in cases:
            a, b = next(left, None), next(right, None)
            require(a is not None and b is not None, 'complete public comparison ended early')
            reference, selector = public_record(a, case, expected_counts)
            candidate, _ = public_record(b, case, actual_counts, selector)
            count += 1
            if not typed_equal(reference, candidate):
                changes = list(leaves(reference, candidate))
                require(bool(changes), 'typed public comparison is inconsistent')
                stream.write(canonical({'id': case['id'], 'actual_id': b['id'],
                    'differences': changes}) + b'\n')
                differing += 1
                leaf_count += len(changes)
    require(next(left, None) is None and next(right, None) is None,
            'unconsumed complete comparison records')
    return {'records_compared': count, 'different_cases': differing,
            'different_leaves': leaf_count, 'raw_diff': pin(output)}


def compare_complete(expected, actual, output, cases, captures):
    left, right = captures.rows(expected), captures.rows(actual)
    count = differing = leaf_count = 0
    with Path(output).open('xb') as stream:
        for case in cases:
            a, b = next(left, None), next(right, None)
            require(a is not None and b is not None and a.get('id') == b.get('id') == case['id'],
                    'complete raw comparison identity differs')
            count += 1
            if not typed_equal(a, b):
                changes = list(leaves(a, b))
                require(bool(changes), 'typed raw comparison is inconsistent')
                stream.write(canonical({'id': case['id'], 'actual_id': b['id'],
                    'differences': changes}) + b'\n')
                differing += 1
                leaf_count += len(changes)
    require(next(left, None) is None and next(right, None) is None,
            'unconsumed complete raw comparison records')
    return {'records_compared': count, 'different_cases': differing,
            'different_leaves': leaf_count, 'raw_diff': pin(output)}


def child(directory, *, expected, input_pin, source_pins, product_pins, backend, group, parent_pid, cases, oracle_root, captures, expected_command, root):
    directory = Path(directory)
    observed = directory / 'observation'
    command, result = captures.json(directory / 'command.json'), captures.json(directory / 'result.json')
    require(command['argv'] == expected_command and command['cwd'] == str(root),
            'supervised public-v4 observer command differs')
    require(typed_equal(result['command'], command), 'parent command/result differs')
    require(successful_exit(result), 'child did not naturally succeed with its owned group gone')
    for name in ('pid', 'pgid', 'parent_pid', 'timeout_seconds', 'cleanup_seconds'):
        checked_int(command[name])
    checked_int(command['parent_pid'], parent_pid)
    checked_int(command['pid'], command['pgid'])
    checked_int(command['timeout_seconds'], ORIGINAL_SECONDS if backend == 'original' else CANDIDATE_SECONDS)
    checked_int(command['cleanup_seconds'], CLEANUP_SECONDS)
    require(command['new_session'] is True, 'child was not created in an owned session')
    effective = command.get('effective_timeout_seconds')
    require(type(effective) in (int, float) and 0 < effective <= command['timeout_seconds'],
            'actual enforced child timeout differs')
    require(result['stdout'] == captures.capture(directory / 'stdout.log')
            and result['stderr'] == captures.capture(directory / 'stderr.log'), 'raw child logs changed')
    raw_pins = {name: captures.capture(observed / name) for name in RAW_FILES}
    report, runtime, plan = (captures.json(observed / name)
                            for name in ('report.json', 'runtime.json', 'planned.json'))
    require(report['schema'] == 'hepta.slot-operations.complete-observations.v1'
            and report['status'] == 'RECORDED', 'child full observations were not recorded')
    require(report['backend'] == backend and report['group'] == group, 'wrong child backend/input group')
    require(typed_equal(report['runtime'], runtime), 'runtime report differs')
    for key in ('pid', 'ppid', 'pgid'):
        checked_int(runtime[key], command['pid'] if key != 'ppid' else parent_pid)
    require(runtime['backend'] == backend and runtime['argv'] == command['argv'][3:],
            'actual child command/runtime binding differs')
    # python -I -B script ... : sys.argv begins with script at argv[3].
    require(typed_equal(plan['input'], input_pin) and typed_equal(report['input'], input_pin),
            'raw independent input identity differs')
    require(plan['ordered_ids'] == expected, 'child plan input order differs')
    checked_int(plan['count'], len(expected))
    checked_int(report['planned'], len(expected))
    require(report['started'] == report['stopped'] == expected and report['failures'] == [],
            'not every complete input reached a terminal observation')
    for before, after, pins in (
            ('source-before.json', 'source-after.json', source_pins),
            ('product-before.json', 'product-after.json', product_pins)):
        require(typed_equal(captures.json(observed / before), pins)
                and typed_equal(captures.json(observed / after), pins), 'source custody differs')
    require(report['source_stable'] is True and report['product_stable'] is True,
            'child did not retain source custody')
    require(report['candidate_read_any_expected_observations'] is False,
            'independent expectation boundary differs')
    admit_capture_revision(report, runtime, product_pins, CAPTURE_VERSION)
    checked_int(report['actual_SQL'], 0)
    require(report['all_SQL_and_decision_providers_explicitly_fake'] is True,
            'finite provider scope differs')
    require(report['native_controller'] is (backend == 'native')
            and report['independent_VM_controller'] is (backend == 'vm'), 'actual backend declaration differs')
    progress = list(captures.rows(observed / 'progress.jsonl'))
    require(progress == [event for name in expected for event in (
        {'event': 'started', 'id': name}, {'event': 'stopped', 'id': name})],
        'started/stopped progress is not complete ordered input pairs')
    rows = 0
    for name, row in zip_longest(expected, captures.rows(observed / 'observations.jsonl')):
        require(name is not None and row is not None and row['id'] == name,
                'raw observation IDs differ')
        checked_int(row['fault_hits'])
        # Actual expected fault cardinality is checked below against the source
        # cases, not inferred from an identifier spelling.
        require(row['unraisable'] == [], 'unraisable callback in original/candidate')
        checked_int(row['sql_prefix_length'])
        rows += 1
    require([row['id'] for row in captures.rows(observed / 'raw-exceptions.jsonl')] == expected,
            'full raw traceback inventory differs')
    require(report['observations_sha256'] == captures.capture(observed / 'observations.jsonl')['sha256'],
            'raw observation hash differs')
    late = captures.json(observed / 'post-seal-gc.json')
    checked_int(late['collected'])
    require(late['not_part_of_handler_result'] is True and late['no_prior_record_rewritten'] is True,
            'post-seal GC diagnostics were not kept separate')
    require([row['id'] for row in late['cases']] == expected
            and all(row['unraisable'] == [] for row in late['cases']), 'post-seal diagnostic inventory differs')
    counts = report['controller']
    if backend == 'original':
        require(counts is None and not (observed / 'controller.json').exists(),
                'original expectation ran a candidate controller')
    else:
        controller = captures.json(observed / 'controller.json')
        require(typed_equal(controller['counts'], counts), 'controller counters disagree')
        checked_int(counts['returned_entries'])
        require(counts['returned_entries'] > 0 and counts['retained_calls'] == [],
                'candidate did not execute the selected controller or used retained bodies')
        for table in ('events', 'modes'):
            require(type(counts[table]) is dict and bool(counts[table]), 'missing actual entry counts')
            for value in counts[table].values():
                checked_int(value)
                require(value > 0, 'nonpositive actual event count')
            require(sum(counts[table].values()) == counts['returned_entries'], 'entry conservation differs')
        require(int(counts['events'].get('0', 0)) > 0 and int(counts['events'].get('4', 0)) > 0,
                'no initialized/finalized controller frames')
        if backend == 'native':
            checked_int(counts['attempted_entries'], counts['returned_entries'])
            admission = controller['admission']
            declared_manifest = expected_command[expected_command.index('--manifest') + 1]
            require(admission['native_mapping'] is True
                    and admission['kind'] == 'ACTUAL_MAPPED_NATIVE_CONTROLLER'
                    and admission['manifest_path'] == declared_manifest,
                    'native child used no actual declared mapped image')
            require(captures.capture(admission['manifest_path']) == admission['manifest']
                    and captures.capture(admission['image_path']) == admission['image'],
                    'actual manifest/image custody differs')
            manifest = captures.json(declared_manifest)
            require(type(manifest) is dict and set(manifest) == {
                'schema', 'source_sha256', 'image_path', 'image_sha256', 'compiler_sha256'}
                and manifest['schema'] == 'hepta.hia.slot-operations.v1',
                'actual native manifest schema differs')
            for key in ('source_sha256', 'image_sha256', 'compiler_sha256'):
                require(type(manifest[key]) is str and len(manifest[key]) == 64
                        and all(c in '0123456789abcdef' for c in manifest[key]),
                        'native manifest digest differs')
            image_name = manifest['image_path']
            require(type(image_name) is str and image_name not in ('', '.', '..')
                    and Path(image_name).name == image_name
                    and not any(ord(c) < 32 for c in image_name),
                    'native image is not the declared sibling basename')
            require(admission['image_path'] == str(Path(declared_manifest).parent / image_name)
                    and manifest['image_sha256'] == admission['image']['sha256']
                    and admission['image_sha256'] == manifest['image_sha256']
                    and admission['compiler_sha256'] == manifest['compiler_sha256']
                    and typed_equal(admission['source'], product_pins['examples/hia_bootstrap/slot_operations.hepta'])
                    and manifest['source_sha256'] == admission['source']['sha256'],
                    'actual declared native image/source/compiler binding differs')
        else:
            admit_vm_dispatch(controller['admission'], counts, product_pins)
    if backend != 'original':
        raw_pins['controller.json'] = captures.capture(observed / 'controller.json')
    contract = captures.json(observed / 'contract.json')
    require(contract.get('schema') == CONTRACT and contract.get('kind') == 'complete-child'
            and contract.get('observer_capture_version') == CAPTURE_VERSION
            and contract.get('original_v1_relabelled_as_pass') is False
            and contract.get('telemetry_path') == '/events/<original-index>/values/collected'
            and contract.get('backend') == backend and contract.get('group') == group
            and typed_equal(contract.get('input'), input_pin)
            and type(contract.get('base_observer_returncode')) is int
            and contract['base_observer_returncode'] == 0,
            'public-v4 child contract differs')
    require(typed_equal(contract.get('files'),
            {name: value for name, value in raw_pins.items() if name != 'contract.json'}),
            'public-v4 raw/public/witness bindings differ')
    collected = witness_counts(captures.json(observed / 'collector-witness.json'),
                               cases, input_pin, oracle_root)
    selectors = verify_public_stream(observed, cases, collected, captures)
    return {'raw': raw_pins, 'records': rows, 'runtime': runtime, 'counts': counts,
            'collector_counts': collected, 'selectors': selectors,
            'command': captures.capture(directory / 'command.json'), 'result': captures.capture(directory / 'result.json')}


def _command(root, oracle_root, derived, freeze, freeze_sha, directory, group, backend, plan):
    args = [plan['same_runtime'], '-I', '-B', str(root / WRAPPER),
            '--root', str(root), '--oracle-root', str(oracle_root),
            '--derived-inputs', str(derived), '--group', group, '--backend', backend,
            '--capture-version', CAPTURE_VERSION,
            '--product-freeze', str(freeze), '--product-freeze-sha256', freeze_sha,
            '--output', str(directory / 'observation')]
    if backend == 'native':
        require(type(plan.get('manifest')) is str, 'native manifest was not declared')
        args += ['--manifest', plan['manifest']]
    return args


def read_evidence(root, oracle_root, derived, product_freeze, freeze_sha, evidence, output):
    root, oracle_root, derived, product_freeze = map(
        lambda p: Path(p).resolve(strict=True), (root, oracle_root, derived, product_freeze))
    evidence, output = Path(evidence), Path(output)
    captures = Captures()
    source = admit_originals(oracle_root)
    product = admit_product(root, product_freeze, freeze_sha)
    require(all(name in product for name in V4_SOURCES),
            'public-v4 implementation is outside the complete component source freeze')
    captures.capture(product_freeze)
    for name, expected in source.items():
        captures.capture(oracle_root / name, expected)
    for name, expected in product.items():
        captures.capture(root / name, expected)
    plan = captures.json(evidence / 'plan.json')
    frozen = captures.json(evidence / 'expectations-frozen.json')
    supervisor = captures.json(evidence / 'supervisor.json')
    require(plan.get('schema') == CONTRACT + '.plan'
            and plan.get('observer_capture_version') == CAPTURE_VERSION
            and plan.get('original_v1_relabelled_as_pass') is False,
            'public-v4 supervision contract differs')
    checked_int(plan['parent_pid'])
    require(plan['parent_pid'] > 0 and plan['backends'] in (['vm'], ['native'], ['vm', 'native'])
            and plan['groups'] == ['original248', 'derived7574'], 'complete child inventory differs')
    require(type(plan.get('same_runtime')) is str and Path(plan['same_runtime']).is_absolute(),
            'actual runtime identity is missing')
    require(('native' in plan['backends']) == (type(plan.get('manifest')) is str),
            'declared native manifest and backend inventory differ')
    for key, value in (('original_repetitions', 2), ('original_seconds', ORIGINAL_SECONDS),
                       ('candidate_seconds', CANDIDATE_SECONDS), ('total_seconds', TOTAL_SECONDS),
                       ('cleanup_seconds', CLEANUP_SECONDS)):
        checked_int(plan[key], value)
    require(typed_equal(plan['source_before'], source) and typed_equal(plan['product_before'], product)
            and typed_equal(plan['source_freeze'], captures.capture(product_freeze)),
            'supervising source custody differs')
    require(frozen.get('schema') == CONTRACT + '.independent-expectations'
            and frozen.get('candidate_started') is False
            and frozen.get('observer_capture_version') == CAPTURE_VERSION,
            'independent expectations were not frozen before candidates')
    require(supervisor.get('schema') == CONTRACT + '.supervisor'
            and supervisor.get('status') == 'RECORDED' and supervisor.get('failure') is None
            and supervisor.get('custody_failure') is None
            and supervisor.get('source_stable') is True
            and supervisor.get('old_deadlines_inputs_cases_tests_modified') is False
            and typed_equal(supervisor.get('product_after'), product)
            and type(supervisor.get('wall_seconds')) in (int, float)
            and 0 < supervisor['wall_seconds'] < TOTAL_SECONDS,
            'complete original supervision did not naturally pass')
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    results, comparisons, raw_comparisons, problems = {}, [], [], []
    wanted_children = []
    for group in plan['groups']:
        cases, case_pin = admit_cases(oracle_root, derived, group)
        captures.capture(case_pin['path'], {key: case_pin[key] for key in ('bytes', 'sha256')})
        expected = [case['id'] for case in cases]
        require(typed_equal(plan['original_cases'][group],
                {'count': len(cases), 'input': case_pin, 'ordered_ids': expected}),
                'supervised complete input list differs')
        original_names = [group + '-original-' + str(n) for n in (1, 2)]
        for name in original_names + [group + '-' + backend for backend in plan['backends']]:
            backend = 'original' if name in original_names else name[len(group) + 1:]
            directory = evidence / name
            wanted_children.append(name)
            expected_command = _command(root, oracle_root, derived, product_freeze,
                                        freeze_sha, directory, group, backend, plan)
            results[name] = child(directory, expected=expected, input_pin=case_pin,
                source_pins=source, product_pins=product, backend=backend, group=group,
                parent_pid=plan['parent_pid'], cases=cases, oracle_root=oracle_root,
                captures=captures, expected_command=expected_command, root=root)
            require(typed_equal(supervisor['children'].get(name), captures.json(directory / 'result.json')),
                    'supervisor did not bind the actual complete child result')
            for row, case in zip(captures.rows(directory / 'observation/observations.jsonl'), cases):
                checked_int(row['fault_hits'], 0 if case['fault'] is None else 1)
            if backend == 'original':
                repetition = name.rsplit('-', 1)[1]
                require(typed_equal(results[name]['raw'], frozen['groups'][group]['originals'][repetition]),
                        'frozen original raw/public/witness files changed')
        first, second = [evidence / name / 'observation' for name in original_names]
        for key in ('version', 'implementation', 'executable'):
            require(results[original_names[0]]['runtime'][key] == results[original_names[1]]['runtime'][key],
                    'independent original runtimes differ')
        for name in ('observations.jsonl', 'raw-exceptions.jsonl', 'public-observations.jsonl'):
            require(regular_bytes(first / name) == regular_bytes(second / name),
                    'fresh same-runtime original complete bytes are unstable: ' + name)
        for backend in plan['backends']:
            name = group + '-' + backend
            actual = evidence / name / 'observation'
            for key in ('version', 'implementation', 'executable'):
                require(results[name]['runtime'][key] == results[original_names[0]]['runtime'][key],
                        'candidate and independent original runtime differ')
            raw = compare_complete(first / 'observations.jsonl', actual / 'observations.jsonl',
                              output / (name + '-complete-capture-v3-raw-diffs.jsonl'), cases, captures)
            raw_comparisons.append({'group': group, 'backend': backend, **raw})
            public = compare_public(first / 'observations.jsonl', actual / 'observations.jsonl',
                output / (name + '-all-diffs.jsonl'), cases,
                results[original_names[0]]['collector_counts'], results[name]['collector_counts'], captures)
            comparisons.append({'group': group, 'backend': backend, **public})
            if public['different_cases']:
                problems.append(name)
    require(set(supervisor['children']) == set(wanted_children),
            'supervisor has missing or extra complete children')
    require(typed_equal(admit_product(root, product_freeze, freeze_sha), product)
            and typed_equal(admit_originals(oracle_root), source), 'readback sources changed')
    captures.stable()
    report = {'schema': CONTRACT + '.independent-readback', 'contract': CONTRACT,
        'status': 'PASS' if not problems else 'HOLD', 'children': results,
        'comparisons': comparisons, 'mismatched_complete_groups': problems,
        'raw_capture_v3_comparisons': raw_comparisons,
        'raw_capture_v3_status': 'PASS' if not any(x['different_cases'] for x in raw_comparisons) else 'HOLD',
        'original_v1_relabelled_as_pass': False, 'original_v1_qualified': False,
        'observer_capture_version': CAPTURE_VERSION,
        'telemetry_path': '/events/<original-index>/values/collected',
        'original_count': 248, 'derived_count': 7574, 'total_cases_per_backend': 7822,
        'all_public_lifetime_exception_event_order_fields_compared': True,
        'actual_builtin_collections_witnessed': True,
        'same_runtime_originals_generated_twice_before_candidates': True,
        'raw_tracebacks_scope': 'complete files/IDs retained; implementation frames may differ',
        'post_seal_gc_scope': 'complete raw diagnostics retained and terminally re-read',
        'product_freeze': captures.capture(product_freeze),
        'expectations_freeze': captures.capture(evidence / 'expectations-frozen.json'),
        'physical_inputs': dict(captures.files), 'whole_stack_qualified': False,
        'no_product_code_imported_or_executed_by_reader': True}
    captures.stable()
    write_json(output / 'report.json', report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'oracle-root', 'derived-inputs', 'product-freeze', 'evidence', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--product-freeze-sha256', required=True)
    args = parser.parse_args()
    try:
        report = read_evidence(args.root, args.oracle_root, args.derived_inputs,
            args.product_freeze, args.product_freeze_sha256, args.evidence, args.output)
    except BaseException as error:
        args.output.mkdir(mode=0o700, parents=True, exist_ok=True)
        write_json(args.output / 'HOLD.json', {'status': 'HOLD',
            'type': type(error).__module__ + '.' + type(error).__qualname__, 'message': str(error)})
        raise
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())

