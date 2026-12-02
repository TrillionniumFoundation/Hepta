"""Read the v3 FileCapture contract from complete, retained v2 evidence.

Only the process-wide collector return value is telemetry.  Every other value
in every original observation remains part of the canonical public record.
This reader never executes a candidate and never regenerates an observation.
"""
from __future__ import annotations

import ast
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = 'hepta.hia.store-file-capture-public-observation-contract.v3'
LANE_SCHEMA = 'hepta.hia.store-file-capture-observations.v3'
AUTHORITY_SCHEMA = 'hepta.hia.store-file-capture-original-authority.v3'
COMPARISON_SCHEMA = 'hepta.hia.store-file-capture-comparison.v3'
WITNESS_SCHEMA = 'hepta.hia.store-file-capture-actual-collector-witness.v3'
TELEMETRY_FIELD = 'explicit_gc_collected'
V2_FILES = ('observations.jsonl', 'raw-tracebacks.jsonl', 'differences.jsonl')
PUBLIC_FILES = ('observations.jsonl', 'raw-tracebacks.jsonl', 'differences.jsonl',
                'collector-witness.json')
LEGACY_PINS = {
    'tests/hia_store_file_capture_owned_fd_v2_oracle.py':
        '7681c6389ecb83528ed68a48605a0af45b3ac84f22ff753c253929082014497d',
    'tests/hia_store_file_capture_owned_fd_v2_observer.py':
        'bfe5ea83be2d534ef66e2bcdbe3b525a9798d51590df473b3a13d664a23d1f40',
    'tools/qualify_hia_store_file_capture_owned_fd_v2.py':
        '97fa769608a334eec845afb9b503193e7732aad55147b30589a00526e4c7d1f6',
    'tests/fixtures/hia_store_file_capture_inputs_v1.json':
        '51bc7b0729ec52c1d128e0ed89b232dc16d02d771eee288fa59ac7cf74e6f178',
    'tests/fixtures/hia_store_file_capture_owned_fd_v2/legacy-complete-inputs.json':
        '51c47249ce3c66e434533086c63f67c200e8357956bfff98e7ad31e8d17b06b2',
    'tests/fixtures/hia_store_file_capture_owned_fd_v2/AgentRejected.py.txt':
        '30dc9ad1340152ba28445b2138a354eeaf1f0f6edafb94573c45914665acf21b',
    'tests/fixtures/hia_store_file_capture_owned_fd_v2/reject.py.txt':
        '5bc1a0a02aa8057d238a45db3b612d8efd573ecb02be4a017927a19bacca02a6',
    'tests/fixtures/hia_store_file_capture_owned_fd_v2/stable_read.py.txt':
        'fb558447b44566c42011d0560d687043f45d8fee05099c4b20c1df5709eab181',
    'tests/fixtures/hia_store_file_capture_owned_fd_v2/capture_path.py.txt':
        '67f6ce67d4ba5cb8619be15a5aeeb6dbbf4214c2c04a5300411b8e6ad0a1cdea',
}
V3_SOURCES = (
    'tools/read_hia_store_file_capture_observations_v3.py',
    'tools/qualify_hia_store_file_capture_observations_v3.py',
    'tests/hia_store_file_capture_observer_v3.py',
    'tests/test_hia_store_file_capture_observations_v3.py',
    'tests/test_hia_store_file_capture_native.py',
    'tools/build_hia_store_file_capture.py',
    'docs/HIA_FILE_CAPTURE_OBSERVATIONS_V3.md',
)


def reject(condition, message):
    if not condition:
        raise ValueError('FileCapture v3 evidence: ' + message)


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True,
                      separators=(',', ':')).encode()


def _pairs(values):
    result = {}
    for key, value in values:
        reject(key not in result, 'duplicate JSON member')
        result[key] = value
    return result


def _constant(value):
    raise ValueError('FileCapture v3 evidence: non-finite JSON constant')


def decode(raw):
    return json.loads(raw, object_pairs_hook=_pairs, parse_constant=_constant)


def pin_bytes(raw):
    return {'sha256': sha256(raw).hexdigest(), 'bytes': len(raw)}


def validate_pin(pin):
    reject(type(pin) is dict and set(pin) == {'sha256', 'bytes'},
           'invalid exact-byte binding')
    reject(type(pin['bytes']) is int and pin['bytes'] >= 0, 'invalid byte count')
    digest = pin['sha256']
    reject(type(digest) is str and len(digest) == 64
           and all(x in '0123456789abcdef' for x in digest), 'invalid SHA-256')


def read_bound(path, pin=None):
    raw = Path(path).read_bytes()
    if pin is not None:
        validate_pin(pin)
        reject(pin_bytes(raw) == pin, 'bound file changed: ' + str(path))
    return raw


def stream_pin(path):
    digest, size = sha256(), 0
    with Path(path).open('rb') as stream:
        while True:
            raw = stream.read(1 << 20)
            if not raw:
                break
            digest.update(raw)
            size += len(raw)
    return {'sha256': digest.hexdigest(), 'bytes': size}


def verify_stream(path, pin):
    validate_pin(pin)
    reject(stream_pin(path) == pin, 'stream bytes differ: ' + str(path))


def merge_bindings(*groups):
    """Fold already confirmed files without replacing an earlier byte binding."""
    result = {}
    for group in groups:
        for path, pin in group.items():
            path = Path(path).absolute()
            validate_pin(pin)
            reject(path not in result or result[path] == pin,
                   'one evidence path has conflicting bindings')
            result[path] = pin
    return result


def bound_sha(path, digest):
    pin = stream_pin(path)
    reject(pin['sha256'] == digest, 'previously captured bytes changed: ' + str(path))
    return pin


def verify_bindings(bindings):
    # Individual iterators can finish at different times. Re-read the complete
    # consumed closure after the last iterator/child has completed, including
    # files that a later read could have changed after their first check.
    for path, pin in bindings.items():
        verify_stream(path, pin)


def report_file_pin(report, name):
    reject(type(report.get('files')) is dict and type(report.get('file_sizes')) is dict,
           'missing stream inventory')
    pin = {'sha256': report['files'].get(name), 'bytes': report['file_sizes'].get(name)}
    validate_pin(pin)
    return pin


def source_snapshot():
    result = {}
    for name in (*LEGACY_PINS, *V3_SOURCES):
        raw = (ROOT / name).read_bytes()
        result[name] = sha256(raw).hexdigest()
        if name in LEGACY_PINS:
            reject(result[name] == LEGACY_PINS[name], 'frozen v2 source changed: ' + name)
    return result


def collector_source_line():
    name = 'tests/hia_store_file_capture_owned_fd_v2_oracle.py'
    raw = read_bound(ROOT / name)
    reject(sha256(raw).hexdigest() == LEGACY_PINS[name], 'original oracle changed')
    tree = ast.parse(raw)
    observe = [node for node in tree.body if isinstance(node, ast.FunctionDef)
               and node.name == 'observe']
    reject(len(observe) == 1, 'original observe definition differs')
    calls = [node for node in ast.walk(observe[0])
             if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
             and isinstance(node.func.value, ast.Name)
             and node.func.value.id == 'gc' and node.func.attr == 'collect']
    reject(len(calls) == 1 and not calls[0].args and not calls[0].keywords,
           'original collector call differs')
    return calls[0].lineno


def input_cases(raw):
    value = decode(raw)
    cases = value.get('cases') if type(value) is dict else None
    reject(type(cases) is list and bool(cases), 'missing complete input list')
    reject(all(type(case) is dict and type(case.get('id')) is str for case in cases),
           'invalid input row')
    ids = [case['id'] for case in cases]
    reject(len(set(ids)) == len(ids), 'duplicate input IDs')
    reject(all(type(case.get('explicit_gc', False)) is bool for case in cases),
           'invalid explicit-collection declaration')
    return value, cases


def iter_rows(path, pin, ids):
    """Consume every exact byte, then physically re-read the pinned stream."""
    validate_pin(pin)
    digest, size = sha256(), 0
    with Path(path).open('rb') as stream:
        for identity in ids:
            raw = stream.readline()
            reject(bool(raw), 'observation stream ended early')
            digest.update(raw)
            size += len(raw)
            row = decode(raw)
            reject(type(row) is dict and row.get('id') == identity,
                   'observation ID/order differs')
            reject(canonical(row) + b'\n' == raw, 'observation is not exact canonical JSONL')
            yield row, raw
        reject(stream.read(1) == b'', 'observation stream has extra records')
    reject({'sha256': digest.hexdigest(), 'bytes': size} == pin,
           'actually consumed observation bytes differ')
    verify_stream(path, pin)


def public_record(row, case):
    reject(type(row) is dict and row.get('id') == case['id'], 'wrong public input')
    reject(TELEMETRY_FIELD in row, 'raw collector return value is missing')
    collected = row[TELEMETRY_FIELD]
    if case.get('explicit_gc', False):
        reject(type(collected) is int and collected >= 0,
               'explicit collector return value must be a nonnegative integer')
    else:
        reject(collected is None, 'undeclared collector return value')
    # This one fixed top-level member is the entire projection. No allowlist
    # drops unknown public keys; all other fields and their types survive.
    return {name: value for name, value in row.items() if name != TELEMETRY_FIELD}


def typed_differences(left, right, path=''):
    if type(left) is not type(right):
        return [{'path': path, 'expected': left, 'actual': right}]
    if type(left) is dict:
        result = []
        for key in sorted(set(left) | set(right)):
            child = path + '/' + key
            if key not in left or key not in right:
                result.append({'path': child, 'expected_present': key in left,
                               'actual_present': key in right})
            else:
                result.extend(typed_differences(left[key], right[key], child))
        return result
    if type(left) is list:
        if len(left) != len(right):
            return [{'path': path, 'expected': left, 'actual': right}]
        return [change for index, (a, b) in enumerate(zip(left, right))
                for change in typed_differences(a, b, path + '/' + str(index))]
    return [] if left == right else [{'path': path, 'expected': left, 'actual': right}]


def difference_row(identity, left, right):
    changes = typed_differences(left, right)
    equal = canonical(left) == canonical(right)
    reject(bool(changes) != equal, 'typed comparison and canonical bytes disagree')
    return {'id': identity, 'equal_bytes': equal, 'differences': changes}


def compare_public_records(case, expected, actual, *, require_equal=False):
    compared = difference_row(case['id'], public_record(expected, case),
                              public_record(actual, case))
    if require_equal:
        reject(compared['equal_bytes'], 'public observation differs: ' + case['id'])
    return compared


def witness_counts(witness, cases, inputs_pin):
    reject(type(witness) is dict and witness.get('schema') == WITNESS_SCHEMA,
           'collector witness schema differs')
    expected = [case['id'] for case in cases if case.get('explicit_gc', False)]
    reject(witness.get('inputs') == inputs_pin
           and witness.get('ordered_explicit_ids') == expected,
           'collector witness input/order differs')
    reject(witness.get('oracle_source_sha256') ==
           LEGACY_PINS['tests/hia_store_file_capture_owned_fd_v2_oracle.py']
           and witness.get('collector_source_line') == collector_source_line(),
           'collector witness does not identify the exact original callsite')
    reject(witness.get('errors') == []
           and witness.get('collector_builtin_unchanged') is True
           and witness.get('other_callbacks_unchanged') is True
           and witness.get('own_callback_removed') is True
           and witness.get('gc_configuration_before') == witness.get('gc_configuration_after'),
           'collector execution/configuration changed')
    configuration = witness.get('gc_configuration_before')
    reject(type(configuration) is dict
           and set(configuration) == {'threshold', 'debug', 'enabled'}
           and type(configuration['threshold']) is list
           and all(type(x) is int for x in configuration['threshold'])
           and type(configuration['debug']) is int
           and type(configuration['enabled']) is bool,
           'collector configuration witness is malformed')
    events = witness.get('events')
    reject(type(events) is list and len(events) == len(expected) * 2,
           'actual collector start/stop inventory differs')
    result = {}
    for index, identity in enumerate(expected):
        start, stop = events[2 * index:2 * index + 2]
        for event, phase in ((start, 'start'), (stop, 'stop')):
            reject(type(event) is dict and set(event) ==
                   {'id', 'phase', 'generation', 'collected', 'uncollectable'},
                   'collector event shape differs')
            reject(event['id'] == identity and event['phase'] == phase
                   and type(event['generation']) is int and event['generation'] == 2,
                   'collector event order or generation differs')
            reject(type(event['collected']) is int and event['collected'] >= 0
                   and type(event['uncollectable']) is int and event['uncollectable'] >= 0,
                   'collector event counters differ')
        reject(start['collected'] == 0 and start['uncollectable'] == 0,
               'collector start counters are not zero')
        result[identity] = stop['collected'] + stop['uncollectable']
    return result


def _runtime(report):
    reject(report.get('runtime') == sys.version
           and report.get('runtime_version') == list(sys.version_info[:3])
           and report.get('implementation') == platform.python_implementation()
           and report.get('executable') == sys.executable,
           'observation runtime differs')


def read_v2_report(directory, report_pin, inputs_raw, lane, returncode, *, manifest=None):
    directory = Path(directory)
    report_raw = read_bound(directory / 'report.json', report_pin)
    report = decode(report_raw)
    _, cases = input_cases(inputs_raw)
    ids = [case['id'] for case in cases]
    reject(report.get('schema') == 'hepta.hia.store-file-capture-observations.v2'
           and report.get('lane') == lane, 'raw v2 lane/schema differs')
    _runtime(report)
    reject(report.get('inputs_sha256') == sha256(inputs_raw).hexdigest()
           and type(report.get('count')) is int and report['count'] == len(cases)
           and report.get('ordered_ids') == ids, 'raw v2 complete scope differs')
    reject(type(report.get('differences')) is int and report['differences'] >= 0,
           'raw v2 difference count is malformed')
    reject(type(returncode) is int and returncode ==
           (0 if report['differences'] == 0 else 1), 'raw v2 actual return code differs')
    expected_source_names = {
        'tests/hia_store_file_capture_owned_fd_v2_oracle.py',
        'tests/hia_store_file_capture_owned_fd_v2_observer.py',
        'tests/fixtures/hia_store_file_capture_inputs_v1.json',
        'tests/fixtures/hia_store_file_capture_owned_fd_v2/legacy-complete-inputs.json',
        *(name for name in LEGACY_PINS if name.endswith('.py.txt')),
    }
    source = report.get('source_before')
    reject(type(source) is dict and set(source) == expected_source_names
           and source == report.get('source_after')
           and all(source[name] == LEGACY_PINS[name] for name in source),
           'raw v2 exact original source custody differs')
    reject(set(report.get('files', {})) == set(V2_FILES)
           and set(report.get('file_sizes', {})) == set(V2_FILES),
           'raw v2 stream inventory differs')
    entries = report.get('native_or_VM_entries')
    reject(type(entries) is int and (entries == 0 if lane == 'original' else entries > 0),
           'raw v2 actual entry inventory differs')
    reject(report.get('whole_stack_qualified') is False
           and report.get('raw_descriptor_primitive_used') is False,
           'raw v2 scope was expanded')
    candidates = report.get('candidate_source_manifest_image_pins')
    reject(type(candidates) is dict, 'raw candidate source/image bindings are missing')
    if lane == 'original':
        reject(manifest is None and candidates == {} and report.get('actual_image_sha256') is None,
               'original lane contains a candidate')
    else:
        names = ['hepta/hia_store_file_capture_native.py',
                 'hepta/hia_store_file_capture_protocol.py',
                 'examples/hia_bootstrap/store_file_capture.hepta',
                 'hepta/hia_native_delivery.py', 'hepta/hia_json_preflight_native.py']
        if lane == 'vm':
            reject(manifest is None and report.get('actual_image_sha256') ==
                   'independent-VM-not-executable', 'independent VM image identity differs')
            names += ['hepta/hia_agent_assembly.py', 'hepta/hia_program.py',
                      'hepta/hia_program_runtime.py', 'hepta/hia_program_runtime_prepared.py',
                      'tests/hia_independent_vm.py']
        fixed = {str(ROOT / name) for name in names}
        if lane == 'native':
            reject(manifest is not None, 'native reader requires the supervised manifest')
            manifest_path = Path(manifest).resolve(strict=True)
            manifest_raw = manifest_path.read_bytes()
            manifest_value = decode(manifest_raw)
            image_name = manifest_value.get('image_path')
            reject(type(image_name) is str and Path(image_name).name == image_name
                   and image_name not in ('', '.', '..'), 'native image is not a sibling basename')
            image_path = manifest_path.parent / image_name
            image_pin = stream_pin(image_path)
            reject(manifest_value.get('schema') == 'hepta.hia.store-file-capture.v2'
                   and manifest_value.get('image_sha256') == image_pin['sha256']
                   and report.get('actual_image_sha256') == image_pin['sha256']
                   and manifest_value.get('source_sha256') ==
                   sha256((ROOT / 'examples/hia_bootstrap/store_file_capture.hepta').read_bytes()).hexdigest(),
                   'actual native image/source differs from the supervised manifest')
            fixed.update((str(manifest_path), str(image_path)))
            reject(candidates.get(str(manifest_path)) == sha256(manifest_raw).hexdigest()
                   and candidates.get(str(image_path)) == image_pin['sha256'],
                   'supervised native manifest/image were not the captured inputs')
        reject(fixed == set(candidates),
               'raw candidate source/image inventory differs')
        for name, digest in candidates.items():
            reject(type(name) is str and type(digest) is str
                   and sha256(Path(name).read_bytes()).hexdigest() == digest,
                   'actually executed candidate source/image changed')
    for name in V2_FILES:
        verify_stream(directory / name, report_file_pin(report, name))
    reject(read_bound(directory / 'report.json', report_pin) == report_raw,
           'raw v2 report changed during reading')
    return report, report_raw


def _same_stream(left, left_pin, right, right_pin):
    reject(left_pin == right_pin, 'two original stream bindings differ')
    with Path(left).open('rb') as a, Path(right).open('rb') as b:
        while True:
            x, y = a.read(1 << 20), b.read(1 << 20)
            reject(x == y, 'two complete original streams differ')
            if not x:
                break
    verify_stream(left, left_pin)
    verify_stream(right, right_pin)


def read_lane(directory, inputs_raw, *, report_pin, lane, original=None, manifest=None,
              require_public_pass=True):
    """Independently rederive the public comparison from confirmed raw bytes.

    original is an already read original lane returned by this function. Its
    underlying stream is nevertheless re-read for this candidate comparison.
    """
    directory = Path(directory)
    report_raw = read_bound(directory / 'report.json', report_pin)
    report = decode(report_raw)
    value, cases = input_cases(inputs_raw)
    ids = [case['id'] for case in cases]
    reject(report.get('schema') == LANE_SCHEMA and report.get('contract') == CONTRACT
           and report.get('lane') == lane, 'v3 lane/schema/contract differs')
    reject(report.get('manifest') == (str(Path(manifest).resolve(strict=True))
                                     if manifest is not None else None),
           'v3 supervised manifest location differs')
    _runtime(report)
    reject(report.get('inputs') == pin_bytes(inputs_raw)
           and type(report.get('count')) is int and report['count'] == len(cases)
           and report.get('ordered_ids') == ids, 'v3 complete scope differs')
    reject(report.get('telemetry_field') == '/' + TELEMETRY_FIELD
           and report.get('semantic_reference') == 'owned-fd-v2'
           and report.get('v2_observations_relabelled_as_pass') is False
           and report.get('whole_stack_qualified') is False,
           'v3 claim or projection differs')
    source = report.get('source_before')
    reject(type(source) is dict and source == report.get('source_after')
           and source == source_snapshot(), 'v3 executing source changed')
    raw_binding = report.get('raw_v2')
    reject(type(raw_binding) is dict and set(raw_binding) ==
           {'returncode', 'report', 'files', 'differences'}, 'raw v2 binding is missing')
    raw_report, raw_report_bytes = read_v2_report(
        directory / 'raw-v2', raw_binding['report'], inputs_raw, lane,
        raw_binding['returncode'], manifest=manifest)
    reject(raw_binding['files'] == {name: report_file_pin(raw_report, name) for name in V2_FILES}
           and raw_binding['differences'] == raw_report['differences'],
           'raw v2 report and retained bindings differ')
    reject(set(report.get('files', {})) == set(PUBLIC_FILES)
           and set(report.get('file_sizes', {})) == set(PUBLIC_FILES),
           'v3 stream inventory differs')
    for name in PUBLIC_FILES:
        verify_stream(directory / name, report_file_pin(report, name))
    _same_stream(directory / 'raw-tracebacks.jsonl',
                 report_file_pin(report, 'raw-tracebacks.jsonl'),
                 directory / 'raw-v2/raw-tracebacks.jsonl',
                 raw_binding['files']['raw-tracebacks.jsonl'])
    witness = decode(read_bound(directory / 'collector-witness.json',
                                report_file_pin(report, 'collector-witness.json')))
    counts = witness_counts(witness, cases, pin_bytes(inputs_raw))
    raw_rows = iter_rows(directory / 'raw-v2/observations.jsonl',
                        raw_binding['files']['observations.jsonl'], ids)
    public_rows = iter_rows(directory / 'observations.jsonl',
                           report_file_pin(report, 'observations.jsonl'), ids)
    tracebacks = iter_rows(directory / 'raw-v2/raw-tracebacks.jsonl',
                          raw_binding['files']['raw-tracebacks.jsonl'], ids)
    if lane == 'original':
        reject(original is None, 'original lane was given a candidate authority')
        reject(report.get('original_authority') is None, 'original lane claims an authority')
        reject(raw_report['differences'] == 0, 'raw original lane has differences')
        reject(raw_binding['files']['differences.jsonl']['bytes'] == 0
               and report_file_pin(report, 'differences.jsonl')['bytes'] == 0,
               'original lane unexpectedly contains comparisons')
        expected_rows = raw_diffs = public_diffs = None
    else:
        reject(type(original) is dict and original['lane'] == 'original'
               and original['inputs'] == pin_bytes(inputs_raw),
               'candidate lacks a read original of the same domain')
        reject(report.get('original_authority') == original.get('authority_binding')
               and type(original.get('authority_binding')) is dict,
               'candidate public authority binding differs')
        raw_authority_link = {'path': str(original['raw_authority_path']),
                              'sha256': original['raw_authority_pin']['sha256'],
                              'inputs_sha256': sha256(inputs_raw).hexdigest()}
        reject(read_bound(directory / 'raw-v2/original-authority.json') ==
               canonical(raw_authority_link) + b'\n',
               'actually consumed raw original authority link differs')
        expected_rows = iter_rows(original['directory'] / 'raw-v2/observations.jsonl',
                                  original['raw_files']['observations.jsonl'], ids)
        raw_diffs = iter_rows(directory / 'raw-v2/differences.jsonl',
                              raw_binding['files']['differences.jsonl'], ids)
        public_diffs = iter_rows(directory / 'differences.jsonl',
                                 report_file_pin(report, 'differences.jsonl'), ids)
    actual_raw_differences = actual_public_differences = 0
    for case in cases:
        raw_row, _ = next(raw_rows)
        public_row, public_bytes = next(public_rows)
        public = public_record(raw_row, case)
        reject(canonical(public) + b'\n' == public_bytes and public_row == public,
               'public stream is not the complete fixed raw projection')
        if case.get('explicit_gc', False):
            reject(raw_row[TELEMETRY_FIELD] == counts[case['id']],
                   'raw collector integer differs from its actual collector stop')
        trace_row, _ = next(tracebacks)
        reject(set(trace_row) == {'id', 'tracebacks'} and type(trace_row['tracebacks']) is list,
               'raw traceback stream differs')
        if expected_rows is not None:
            expected, _ = next(expected_rows)
            raw_diff = difference_row(case['id'], expected, raw_row)
            public_diff = compare_public_records(case, expected, raw_row)
            _, declared_raw = next(raw_diffs)
            _, declared_public = next(public_diffs)
            reject(canonical(raw_diff) + b'\n' == declared_raw,
                   'retained raw v2 differences do not match its actual observations')
            reject(canonical(public_diff) + b'\n' == declared_public,
                   'public differences do not match complete raw observations')
            actual_raw_differences += int(bool(raw_diff['differences']))
            actual_public_differences += int(bool(public_diff['differences']))
    for iterator in (raw_rows, public_rows, tracebacks, expected_rows, raw_diffs, public_diffs):
        if iterator is not None:
            reject(next(iterator, None) is None, 'unconsumed observation rows')
    reject(actual_raw_differences == raw_report['differences'],
           'raw v2 difference total differs from the full records')
    reject(type(report.get('differences')) is int
           and report['differences'] == actual_public_differences,
           'public difference total differs from the full records')
    reject(report.get('native_or_VM_entries') == raw_report['native_or_VM_entries']
           and report.get('actual_image_sha256') == raw_report['actual_image_sha256']
           and report.get('candidate_source_manifest_image_pins') ==
           raw_report['candidate_source_manifest_image_pins'],
           'candidate source/image/entry binding changed')
    if require_public_pass:
        reject(actual_public_differences == 0, 'public observation differences remain')
    bindings = merge_bindings(
        {directory / 'report.json': report_pin,
         directory / 'raw-v2/report.json': raw_binding['report']},
        {directory / 'raw-v2' / name: raw_binding['files'][name] for name in V2_FILES},
        {directory / name: report_file_pin(report, name) for name in PUBLIC_FILES},
        {} if original is None else original.get('authority_bindings', original['bindings']))
    if original is not None:
        bindings = merge_bindings(bindings, {
            directory / 'raw-v2/original-authority.json':
                pin_bytes(canonical(raw_authority_link) + b'\n')})
    verify_bindings(bindings)
    reject(read_bound(directory / 'report.json', report_pin) == report_raw,
           'v3 report changed during complete readback')
    reject(read_bound(directory / 'raw-v2/report.json', raw_binding['report']) == raw_report_bytes,
           'raw v2 report changed during complete readback')
    reject(source_snapshot() == source, 'executing source changed during terminal readback')
    for name, digest in raw_report['candidate_source_manifest_image_pins'].items():
        reject(sha256(Path(name).read_bytes()).hexdigest() == digest,
               'actual candidate source/image changed during terminal readback')
    bindings = merge_bindings(bindings,
        {ROOT / name: bound_sha(ROOT / name, digest) for name, digest in source.items()},
        {Path(name): bound_sha(name, digest) for name, digest in
         raw_report['candidate_source_manifest_image_pins'].items()})
    return {'directory': directory, 'lane': lane, 'report': report,
            'report_raw': report_raw, 'report_pin': report_pin,
            'inputs': pin_bytes(inputs_raw), 'raw_report': raw_report,
            'raw_files': raw_binding['files'], 'differences': actual_public_differences,
            'bindings': bindings}


def _receipt(directory, label, binding, lane, inputs, authority=None, manifest=None):
    path = Path(directory) / (label + '.result.json')
    raw = read_bound(path, binding)
    receipt = decode(raw)
    expected = [sys.executable, '-I', '-B',
                str(ROOT / 'tests/hia_store_file_capture_observer_v3.py'),
                '--lane', lane, '--inputs', str(inputs),
                '--output', str(Path(directory) / label)]
    if authority is not None:
        expected += ['--expected', str(authority)]
    if manifest is not None:
        expected += ['--manifest', str(manifest)]
    reject(receipt.get('schema') == 'hepta.hia.file-capture-child-result.v1'
           and receipt.get('command') == expected and receipt.get('cwd') == str(ROOT),
           'actual supervised command differs')
    reject(receipt.get('returncode') == 0 and type(receipt.get('returncode')) is int
           and receipt.get('timeout') is False and receipt.get('cleanup_error') is None
           and receipt.get('reaped') is True
           and type(receipt.get('timeout_seconds')) is int
           and receipt['timeout_seconds'] == (600 if lane == 'original' else 1800)
           and type(receipt.get('cleanup_seconds')) is int
           and receipt['cleanup_seconds'] == 3, 'original supervised budget/terminal differs')
    cleanup = receipt.get('cleanup')
    reject(type(cleanup) is dict and cleanup.get('reaped') is True
           and cleanup.get('after') == [], 'owned child cleanup is not complete')
    for stream in ('stdout', 'stderr'):
        reject(stream_pin(Path(directory) / (label + '.' + stream + '.log'))['sha256']
               == receipt.get(stream + '_sha256'), 'supervised log changed')
    report_raw = read_bound(Path(directory) / label / 'report.json')
    reject(sha256(report_raw).hexdigest() == receipt.get('report_sha256'),
           'actually supervised child report changed')
    reject(read_bound(path, binding) == raw, 'child receipt changed during readback')
    return receipt, pin_bytes(report_raw)


def validate_complete_domain(complete_raw, basis_rows):
    complete, cases = input_cases(complete_raw)
    basis_raw = read_bound(ROOT / 'tests/fixtures/hia_store_file_capture_inputs_v1.json')
    basis = decode(basis_raw)
    legacy_path = ROOT / 'tests/fixtures/hia_store_file_capture_owned_fd_v2/legacy-complete-inputs.json'
    legacy_raw = read_bound(legacy_path)
    reject(sha256(legacy_raw).hexdigest() ==
           LEGACY_PINS[str(legacy_path.relative_to(ROOT))], 'legacy complete prefix changed')
    legacy = decode(legacy_raw)
    reject(complete.get('schema') == 'hepta.hia.store-file-capture-complete-inputs.v2'
           and complete.get('derived_only_from_original') is True
           and complete.get('legacy_inputs_sha256') == sha256(legacy_raw).hexdigest()
           and complete.get('basis_inputs_sha256') == sha256(basis_raw).hexdigest()
           and type(complete.get('legacy_prefix_count')) is int
           and complete['legacy_prefix_count'] == 4885
           and type(complete.get('additional_owned_fd_fault_count')) is int
           and complete['additional_owned_fd_fault_count'] == 216
           and len(cases) == 5101
           and canonical(cases[:4885]) == canonical(legacy['cases']),
           'immutable 4,885 + 216 complete scope differs')
    by_id = {case['id']: case for case in basis['cases']}
    observed = {row['id']: row for row in basis_rows if row['id'] in basis['basis_ids']}
    reject(set(observed) == set(basis['basis_ids']), 'confirmed original basis is incomplete')
    rebuilt = list(basis['cases'])
    for identity in basis['basis_ids']:
        seed = by_id[identity]
        base_fault = seed.get('base_fault')
        prerequisites = [hit for hit in observed[identity]['hits']
                         if hit['label'] == base_fault] if base_fault is not None else []
        if base_fault is not None:
            reject(len(prerequisites) == 1 and observed[identity]['injected_fault_fired'] is True,
                   'original basis prerequisite changed')
        for hit in observed[identity]['hits']:
            for family in basis['fault_families']:
                case = dict(seed)
                case['id'] = identity + '.fault.' + str(hit['index']) + '.' + family
                case['fault'] = {'index': hit['index'], 'label': hit['label'], 'family': family}
                if not prerequisites or hit['index'] <= prerequisites[0]['index']:
                    case.pop('base_fault', None)
                rebuilt.append(case)
    reject(canonical(rebuilt) == canonical(legacy['cases']), 'original legacy hit projection differs')
    for identity in basis['basis_ids']:
        for hit in observed[identity]['owned_fd_hits']:
            for family in basis['fault_families']:
                case = dict(by_id[identity])
                case['id'] = identity + '.owned-fd-fault.' + str(hit['index']) + '.' + family
                case['owned_fd_fault'] = {'index': hit['index'], 'label': hit['label'], 'family': family}
                rebuilt.append(case)
    reject(canonical(rebuilt) == canonical(cases), 'complete inputs were not derived from the read originals')


def read_original_authority(path, *, expected_pin=None):
    path = Path(path)
    authority_raw = read_bound(path, expected_pin)
    authority = decode(authority_raw)
    reject(authority.get('schema') == AUTHORITY_SCHEMA
           and authority.get('contract') == CONTRACT
           and authority.get('status') == 'ORIGINAL_ONLY'
           and authority.get('candidate_executed') is False
           and authority.get('semantic_reference') == 'owned-fd-v2',
           'v3 original authority differs')
    inputs_path = path.parent / 'complete-inputs.json'
    inputs_raw = read_bound(inputs_path, authority.get('inputs'))
    _, cases = input_cases(inputs_raw)
    ids = [case['id'] for case in cases]
    reject(authority.get('count') == 5101 and type(authority.get('count')) is int
           and authority.get('ordered_ids') == ids, 'original full inventory differs')
    _runtime(authority)
    raw_binding = authority.get('raw_authority')
    reject(type(raw_binding) is dict and set(raw_binding) == {'path', 'pin'}
           and raw_binding['path'] == str(path.parent / 'original-authority-v2.json'),
           'raw authority location differs')
    raw_authority_raw = read_bound(raw_binding['path'], raw_binding['pin'])
    raw_authority = decode(raw_authority_raw)
    reject(raw_authority.get('schema') == 'hepta.hia.store-file-capture-original-authority.v2'
           and raw_authority.get('status') == 'ORIGINAL_ONLY'
           and raw_authority.get('candidate_executed') is False
           and raw_authority.get('inputs_sha256') == sha256(inputs_raw).hexdigest()
           and raw_authority.get('count') == 5101
           and raw_authority.get('ordered_ids') == ids
           and raw_authority.get('legacy_prefix_count') == 4885
           and raw_authority.get('additional_owned_fd_fault_count') == 216
           and raw_authority.get('semantic_reference') == 'owned-fd-v2'
           and raw_authority.get('v1_observations_reused_as_v2_expected') is False,
           'retained raw v2 original authority differs')
    for key in ('runtime', 'runtime_version', 'implementation'):
        reject(raw_authority.get(key) == authority.get(key), 'raw/public original runtime differs')
    labels = ('basis-first', 'basis-second', 'complete-first', 'complete-second')
    children = authority.get('children')
    reject(type(children) is dict and set(children) == set(labels), 'original child inventory differs')
    basis_path = path.parent / 'base-inputs.json'
    basis_raw = read_bound(basis_path)
    reject(decode(basis_raw) == decode(read_bound(ROOT / 'tests/fixtures/hia_store_file_capture_inputs_v1.json')),
           'original basis inputs changed')
    lanes, receipts = {}, []
    for label in labels:
        child_inputs = basis_path if label.startswith('basis') else inputs_path
        receipt, report_pin = _receipt(path.parent, label, children[label], 'original', child_inputs)
        receipts.append(receipt)
        lanes[label] = read_lane(path.parent / label, basis_raw if label.startswith('basis') else inputs_raw,
                                 report_pin=report_pin, lane='original')
    for prefix in ('basis', 'complete'):
        left, right = lanes[prefix + '-first'], lanes[prefix + '-second']
        _same_stream(left['directory'] / 'raw-v2/observations.jsonl', left['raw_files']['observations.jsonl'],
                     right['directory'] / 'raw-v2/observations.jsonl', right['raw_files']['observations.jsonl'])
        _same_stream(left['directory'] / 'observations.jsonl', report_file_pin(left['report'], 'observations.jsonl'),
                     right['directory'] / 'observations.jsonl', report_file_pin(right['report'], 'observations.jsonl'))
    _, basis_cases = input_cases(basis_raw)
    basis_rows = [row for row, _ in iter_rows(
        lanes['basis-first']['directory'] / 'raw-v2/observations.jsonl',
        lanes['basis-first']['raw_files']['observations.jsonl'], [case['id'] for case in basis_cases])]
    validate_complete_domain(inputs_raw, basis_rows)
    for name, label in (('first', 'complete-first'), ('second', 'complete-second')):
        lane = lanes[label]
        public = authority.get(name)
        raw = raw_authority.get(name)
        public_pin = report_file_pin(lane['report'], 'observations.jsonl')
        raw_pin = lane['raw_files']['observations.jsonl']
        reject(public == {'path': str(lane['directory'] / 'observations.jsonl'), **public_pin}
               and raw == {'path': str(lane['directory'] / 'raw-v2/observations.jsonl'), **raw_pin},
               'original raw/public stream binding differs')
    commands_raw = read_bound(path.parent / 'commands.json', authority.get('commands'))
    reject(decode(commands_raw) == receipts
           and raw_authority.get('commands_sha256') == sha256(commands_raw).hexdigest(),
           'original actual command receipt sequence differs')
    freeze = decode(read_bound(path.parent / 'derived-input-freeze.json', authority.get('derived_input_freeze')))
    reject(freeze == {'inputs_sha256': sha256(inputs_raw).hexdigest(), 'count': len(cases),
                      'ordered_ids': ids, 'basis_observations_sha256':
                      lanes['basis-first']['raw_files']['observations.jsonl']['sha256']},
           'original-only domain freeze differs')
    bindings = merge_bindings(*(lane['bindings'] for lane in lanes.values()), {
        path: pin_bytes(authority_raw), inputs_path: pin_bytes(inputs_raw),
        basis_path: pin_bytes(basis_raw), Path(raw_binding['path']): raw_binding['pin'],
        path.parent / 'commands.json': authority['commands'],
        path.parent / 'derived-input-freeze.json': authority['derived_input_freeze'],
        **{path.parent / (label + '.result.json'): children[label] for label in labels},
    })
    for label, receipt in zip(labels, receipts):
        bindings = merge_bindings(bindings, {
            path.parent / (label + '.' + stream + '.log'):
                bound_sha(path.parent / (label + '.' + stream + '.log'), receipt[stream + '_sha256'])
            for stream in ('stdout', 'stderr')})
    verify_bindings(bindings)
    reject(read_bound(path, pin_bytes(authority_raw)) == authority_raw
           and read_bound(inputs_path, pin_bytes(inputs_raw)) == inputs_raw
           and read_bound(raw_binding['path'], raw_binding['pin']) == raw_authority_raw,
           'original authority changed during complete readback')
    for label in ('complete-first', 'complete-second'):
        lanes[label]['authority_binding'] = {'path': str(path), 'pin': pin_bytes(authority_raw)}
        lanes[label]['raw_authority_path'] = Path(raw_binding['path'])
        lanes[label]['raw_authority_pin'] = raw_binding['pin']
        lanes[label]['authority_bindings'] = bindings
    return {'authority': authority, 'authority_raw': authority_raw, 'authority_pin': pin_bytes(authority_raw),
            'inputs_raw': inputs_raw, 'raw_authority_path': Path(raw_binding['path']),
            'raw_authority_pin': raw_binding['pin'], 'lanes': lanes, 'bindings': bindings}


def read_comparison(path):
    path = Path(path)
    raw = read_bound(path)
    report = decode(raw)
    reject(report.get('schema') == COMPARISON_SCHEMA and report.get('contract') == CONTRACT
           and report.get('whole_stack_qualified') is False, 'comparison schema or scope differs')
    authority = read_original_authority(Path(report['original_authority']['path']),
                                         expected_pin=report['original_authority']['pin'])
    lane = report.get('lane')
    reject(lane in ('vm', 'native'), 'comparison lane differs')
    manifest = None if report.get('manifest') is None else Path(report['manifest'])
    receipt, pin = _receipt(path.parent, 'candidate', report['candidate_receipt'], lane,
                            Path(report['original_authority']['path']).parent / 'complete-inputs.json',
                            authority=Path(report['original_authority']['path']), manifest=manifest)
    captured = read_lane(path.parent / 'candidate', authority['inputs_raw'], report_pin=pin, lane=lane,
                         original=authority['lanes']['complete-first'], manifest=manifest)
    reject(type(report.get('count')) is int and report['count'] == 5101
           and type(report.get('differences')) is int and report['differences'] == 0
           and report.get('inner_report') == pin and report.get('command') == receipt
           and report.get('raw_v2_returncode') == captured['report']['raw_v2']['returncode']
           and report.get('raw_v2_differences') == captured['report']['raw_v2']['differences'],
           'comparison does not match the fully read child')
    bindings = merge_bindings(authority['bindings'], captured['bindings'], {
        path: pin_bytes(raw), path.parent / 'candidate.result.json': report['candidate_receipt'],
        **{path.parent / ('candidate.' + stream + '.log'):
           bound_sha(path.parent / ('candidate.' + stream + '.log'), receipt[stream + '_sha256'])
           for stream in ('stdout', 'stderr')},
    })
    verify_bindings(bindings)
    reject(read_bound(path, pin_bytes(raw)) == raw, 'comparison changed during readback')
    return report
