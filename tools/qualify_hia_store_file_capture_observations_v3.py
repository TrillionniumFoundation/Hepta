"""Original-first v3 public observations with all original v2 evidence retained.

The original 600/1800 second child and 3 second cleanup budgets cover one
actual observer process, including its unchanged v2 run and v3 readback.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
import platform
from pathlib import Path
import signal
import subprocess
import sys
import time
ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tests.hia_store_file_capture_owned_fd_v2_oracle import canonical
from tools import read_hia_store_file_capture_observations_v3 as reader
INPUTS = ROOT / 'tests/fixtures/hia_store_file_capture_inputs_v1.json'
OBSERVER = ROOT / 'tests/hia_store_file_capture_observer_v3.py'
LEGACY_COMPLETE = ROOT / 'tests/fixtures/hia_store_file_capture_owned_fd_v2/legacy-complete-inputs.json'
LEGACY_COMPLETE_SHA256 = '51c47249ce3c66e434533086c63f67c200e8357956bfff98e7ad31e8d17b06b2'

def write(path, value):
    raw = canonical(value) + b'\n'
    with Path(path).open('xb') as stream:
        stream.write(raw)
    return sha256(raw).hexdigest()

def captured_json(path):
    raw = Path(path).read_bytes()
    return raw, json.loads(raw), sha256(raw).hexdigest()

def group_members(group):
    rows = []
    for path in Path('/proc').iterdir():
        if not path.name.isdigit():
            continue
        try:
            value = (path / 'stat').read_text()
            fields = value[value.rindex(')') + 2:].split()
            if int(fields[2]) == group:
                rows.append({'pid': int(path.name), 'state': fields[0]})
        except (OSError, ValueError, IndexError):
            continue
    return sorted(rows, key=lambda x: x['pid'])

def stop_owned(process):
    deadline = time.monotonic() + 3
    before = group_members(process.pid)
    if before:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    process.wait(timeout=max(0.001, deadline - time.monotonic()))
    while time.monotonic() < deadline:
        after = group_members(process.pid)
        if not after:
            return {'before': before, 'after': after, 'reaped': True}
        time.sleep(0.01)
    raise RuntimeError('owned process group did not leave within cleanup budget')

def child(parent, label, lane, inputs, *, authority=None, manifest=None):
    directory = parent / label
    command = [sys.executable, '-I', '-B', str(OBSERVER), '--lane', lane,
               '--inputs', str(inputs), '--output', str(directory)]
    if authority is not None:
        command += ['--expected', str(authority)]
    if manifest is not None:
        command += ['--manifest', str(manifest)]
    timeout = 600 if lane == 'original' else 1800
    started, start_ns = time.monotonic(), time.time_ns()
    process = None
    timed_out, cleanup_error, cleanup = False, None, None
    with (parent / (label + '.stdout.log')).open('xb') as out, \
         (parent / (label + '.stderr.log')).open('xb') as err:
        try:
            process = subprocess.Popen(command, cwd=ROOT, env=os.environ.copy(),
                                       stdout=out, stderr=err, start_new_session=True)
            write(parent / (label + '.start.json'), {'schema': 'hepta.hia.file-capture-child-start.v1',
                  'command': command, 'cwd': str(ROOT), 'pid': process.pid, 'pgid': process.pid,
                  'started_time_ns': start_ns, 'timeout_seconds': timeout, 'cleanup_seconds': 3})
            try:
                process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
        finally:
            if process is not None:
                try:
                    cleanup = stop_owned(process)
                except BaseException as error:
                    cleanup_error = {'type': type(error).__name__, 'text': str(error)}
    raw = report = report_pin = None
    if (directory / 'report.json').exists():
        raw, report, report_pin = captured_json(directory / 'report.json')
    value = {'schema': 'hepta.hia.file-capture-child-result.v1', 'command': command,
             'cwd': str(ROOT), 'pid': None if process is None else process.pid,
             'pgid': None if process is None else process.pid,
             'returncode': None if process is None else process.returncode,
             'timeout': timed_out, 'cleanup_error': cleanup_error, 'cleanup': cleanup,
             'reaped': process is not None and process.poll() is not None,
             'elapsed_seconds': time.monotonic() - started, 'started_time_ns': start_ns,
             'ended_time_ns': time.time_ns(), 'timeout_seconds': timeout, 'cleanup_seconds': 3,
             'report_sha256': report_pin,
             'stdout_sha256': sha256((parent / (label + '.stdout.log')).read_bytes()).hexdigest(),
             'stderr_sha256': sha256((parent / (label + '.stderr.log')).read_bytes()).hexdigest()}
    write(parent / (label + '.result.json'), value)
    if timed_out or cleanup_error or process is None or process.returncode != 0 or report is None:
        raise RuntimeError('complete child did not pass: ' + label)
    original = None
    if lane != 'original':
        original = reader.read_original_authority(authority)['lanes']['complete-first']
    captured = reader.read_lane(directory, Path(inputs).read_bytes(),
                                report_pin=reader.pin_bytes(raw), lane=lane, original=original,
                                manifest=manifest)
    if captured['report_raw'] != raw:
        raise ValueError('actually supervised report changed during complete independent readback')
    return value, report, raw


def captured_original_observations(directory, receipt, report, report_raw):
    """Consume the raw v2 bytes confirmed by the actual v3 supervised child."""
    if (sha256(report_raw).hexdigest() != receipt['report_sha256']
            or (directory / 'report.json').read_bytes() != report_raw):
        raise ValueError('original child report changed before observation consumption')
    raw_report = reader.decode(reader.read_bound(
        directory / 'raw-v2/report.json', report['raw_v2']['report']))
    raw_pin = reader.report_file_pin(raw_report, 'observations.jsonl')
    if raw_pin != report['raw_v2']['files']['observations.jsonl']:
        raise ValueError('raw original binding differs from its actual v2 report')
    return reader.read_bound(directory / 'raw-v2/observations.jsonl', raw_pin)


def originals(output):
    output = Path(output).absolute()
    output.mkdir(mode=0o700)
    input_raw, inputs, input_pin = captured_json(INPUTS)
    legacy_raw, legacy, legacy_pin = captured_json(LEGACY_COMPLETE)
    if (legacy_pin != LEGACY_COMPLETE_SHA256 or len(legacy['cases']) != 4885
            or legacy['cases'][:len(inputs['cases'])] != inputs['cases']
            or legacy['basis_inputs_sha256'] != input_pin):
        raise ValueError('immutable v1 4,885-case prefix differs')
    write(output / 'base-inputs.json', inputs)
    commands, confirmed = [], {}
    for label in ('basis-first', 'basis-second'):
        receipt, report, raw = child(output, label, 'original', output / 'base-inputs.json')
        commands.append(receipt)
        observed_raw = captured_original_observations(output / label, receipt, report, raw)
        confirmed[label] = {'report': report, 'report_raw': raw, 'observations_raw': observed_raw}
    base_first = confirmed['basis-first']['observations_raw']
    base_second = confirmed['basis-second']['observations_raw']
    if base_first != base_second:
        raise ValueError('two complete base originals differ')
    by_id = {x['id']: x for x in inputs['cases']}
    basis = {}
    for line in base_first.splitlines():
        row = json.loads(line)
        if row['id'] in inputs['basis_ids']:
            basis[row['id']] = row
    if set(basis) != set(inputs['basis_ids']):
        raise ValueError('original basis is incomplete')
    cases = list(inputs['cases'])
    for case_id in inputs['basis_ids']:
        base_fault = by_id[case_id].get('base_fault')
        prerequisites = [hit for hit in basis[case_id]['hits']
                         if hit['label'] == base_fault] if base_fault is not None else []
        if base_fault is not None and (len(prerequisites) != 1
                or basis[case_id]['injected_fault_fired'] is not True):
            raise ValueError('original basis prerequisite is not unique and observed')
        for hit in basis[case_id]['hits']:
            for family in inputs['fault_families']:
                case = dict(by_id[case_id])
                case['id'] = case_id + '.fault.' + str(hit['index']) + '.' + family
                case['fault'] = {'index': hit['index'], 'label': hit['label'], 'family': family}
                # Targets before or at the basis error replace it. Later targets
                # require that exact error to enter the recorded cleanup path.
                if not prerequisites or hit['index'] <= prerequisites[0]['index']:
                    case.pop('base_fault', None)
                cases.append(case)
    if canonical(cases) != canonical(legacy['cases']):
        raise ValueError('v2 legacy hit projection changed an original target or ordered input')
    prefix_count = len(cases)
    for case_id in inputs['basis_ids']:
        for hit in basis[case_id]['owned_fd_hits']:
            for family in inputs['fault_families']:
                case = dict(by_id[case_id])
                case['id'] = case_id + '.owned-fd-fault.' + str(hit['index']) + '.' + family
                case['owned_fd_fault'] = {'index': hit['index'], 'label': hit['label'], 'family': family}
                # This target is in the new finally. Preserve the already
                # declared basis fault needed to enter its error/suppressed path.
                cases.append(case)
    if (prefix_count != 4885 or canonical(cases[:4885]) != canonical(legacy['cases'])
            or len({case['id'] for case in cases}) != len(cases)):
        raise ValueError('owned-fd domain omitted or replaced an immutable original case')
    complete = {'schema': 'hepta.hia.store-file-capture-complete-inputs.v2',
                'legacy_inputs_sha256': legacy_pin, 'legacy_prefix_count': prefix_count,
                'additional_owned_fd_fault_count': len(cases) - prefix_count,
                'basis_inputs_sha256': input_pin, 'cases': cases,
                'derived_only_from_original': True}
    complete_pin = write(output / 'complete-inputs.json', complete)
    # Freeze the complete derived domain before any complete lane/candidate.
    write(output / 'derived-input-freeze.json', {'inputs_sha256': complete_pin, 'count': len(cases),
          'ordered_ids': [x['id'] for x in cases], 'basis_observations_sha256': sha256(base_first).hexdigest()})
    for label in ('complete-first', 'complete-second'):
        receipt, report, raw = child(output, label, 'original', output / 'complete-inputs.json')
        commands.append(receipt)
        if report['count'] != len(cases):
            raise ValueError('original complete input count differs')
        observed_raw = captured_original_observations(output / label, receipt, report, raw)
        confirmed[label] = {'report': report, 'report_raw': raw, 'observations_raw': observed_raw}
    left = output / 'complete-first/raw-v2/observations.jsonl'
    right = output / 'complete-second/raw-v2/observations.jsonl'
    left_raw = confirmed['complete-first']['observations_raw']
    right_raw = confirmed['complete-second']['observations_raw']
    if left_raw != right_raw:
        raise ValueError('complete original lanes are not byte equal')
    if INPUTS.read_bytes() != input_raw or LEGACY_COMPLETE.read_bytes() != legacy_raw:
        raise ValueError('frozen baseline input changed')
    write(output / 'commands.json', commands)
    authority = {'schema': 'hepta.hia.store-file-capture-original-authority.v2',
         'status': 'ORIGINAL_ONLY', 'inputs_sha256': complete_pin, 'count': len(cases),
         'semantic_reference': 'owned-fd-v2', 'legacy_inputs_sha256': legacy_pin,
         'legacy_prefix_count': prefix_count,
         'additional_owned_fd_fault_count': len(cases) - prefix_count,
         'v1_observations_reused_as_v2_expected': False,
         'ordered_ids': [x['id'] for x in cases],
         'first': {'path': str(left.absolute()),
                   'sha256': confirmed['complete-first']['report']['raw_v2']['files']['observations.jsonl']['sha256'],
                   'bytes': confirmed['complete-first']['report']['raw_v2']['files']['observations.jsonl']['bytes']},
         'second': {'path': str(right.absolute()),
                    'sha256': confirmed['complete-second']['report']['raw_v2']['files']['observations.jsonl']['sha256'],
                    'bytes': confirmed['complete-second']['report']['raw_v2']['files']['observations.jsonl']['bytes']},
         'runtime': sys.version, 'runtime_version': list(sys.version_info[:3]),
         'implementation': platform.python_implementation(), 'commands_sha256': sha256((output / 'commands.json').read_bytes()).hexdigest(),
         'candidate_executed': False}
    for label, bound in confirmed.items():
        if ((output / label / 'report.json').read_bytes() != bound['report_raw']
                or (output / label / 'raw-v2/observations.jsonl').read_bytes() != bound['observations_raw']):
            raise ValueError('confirmed original report or consumed bytes changed before freeze')
    # Keep a separately named, exact v2 compatibility authority for the
    # unchanged v2 observer. It binds raw observations, never public projections.
    raw_authority_path = output / 'original-authority-v2.json'
    write(raw_authority_path, authority)
    public_authority = {
        **authority, 'schema': reader.AUTHORITY_SCHEMA, 'contract': reader.CONTRACT,
        'executable': sys.executable,
        'inputs': reader.pin_bytes((output / 'complete-inputs.json').read_bytes()),
        'raw_authority': {'path': str(raw_authority_path),
                          'pin': reader.pin_bytes(raw_authority_path.read_bytes())},
        'commands': reader.pin_bytes((output / 'commands.json').read_bytes()),
        'derived_input_freeze': reader.pin_bytes((output / 'derived-input-freeze.json').read_bytes()),
        'children': {label: reader.pin_bytes((output / (label + '.result.json')).read_bytes())
                     for label in confirmed},
    }
    for name, label in (('first', 'complete-first'), ('second', 'complete-second')):
        public_authority[name] = {
            'path': str(output / label / 'observations.jsonl'),
            **reader.report_file_pin(confirmed[label]['report'], 'observations.jsonl')}
    write(output / 'original-authority.json', public_authority)
    reader.read_original_authority(output / 'original-authority.json')
    return output / 'original-authority.json'

def compare(output, original, lane, manifest=None):
    output, original = Path(output).absolute(), Path(original).absolute()
    output.mkdir(mode=0o700)
    authority_path = original / 'original-authority.json'
    authority = reader.read_original_authority(authority_path)
    if manifest is not None:
        manifest = Path(manifest).absolute()
    receipt, report, report_raw = child(
        output, 'candidate', lane, original / 'complete-inputs.json',
        authority=authority_path, manifest=manifest)
    if authority_path.read_bytes() != authority['authority_raw']:
        raise ValueError('original authority changed during candidate qualification')
    comparison = {
        'schema': reader.COMPARISON_SCHEMA, 'contract': reader.CONTRACT,
        'lane': lane, 'count': report['count'], 'differences': report['differences'],
        'original_authority': {'path': str(authority_path), 'pin': authority['authority_pin']},
        'candidate_receipt': reader.pin_bytes((output / 'candidate.result.json').read_bytes()),
        'inner_report': reader.pin_bytes(report_raw),
        'manifest': None if manifest is None else str(manifest),
        'command': receipt,
        'raw_v2_returncode': report['raw_v2']['returncode'],
        'raw_v2_differences': report['raw_v2']['differences'],
        'whole_stack_qualified': False,
    }
    write(output / 'comparison.json', comparison)
    reader.read_comparison(output / 'comparison.json')
    return output / 'comparison.json'

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--originals', type=Path)
    parser.add_argument('--lane', choices=('vm', 'native'))
    parser.add_argument('--manifest', type=Path)
    args = parser.parse_args()
    if args.originals is None:
        if args.lane or args.manifest:
            parser.error('original-only mode has no candidate arguments')
        originals(args.output)
    else:
        if args.lane is None:
            parser.error('candidate comparison requires a lane')
        compare(args.output, args.originals, args.lane, args.manifest)
if __name__ == '__main__':
    main()
