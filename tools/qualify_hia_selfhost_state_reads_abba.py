"""Sixteen full-RX controls around 64 fixed ordinary compiler ABBA calls.

Use the original observer's native clock as the primary component measurement;
also retain every complete fork/exec observation wall interval. All prechecks,
independent raw differential reading, mapped calls and ordinary calls share the
fixed owner's 180+3 component budget. The whole-cold budget remains 180+3. Neither
component timing nor native semantics alone grants release/cold adoption.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import platform
import statistics
import struct
import subprocess
import sys
import time
import zlib

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from tools import profile_hia_selfhost_flat as mapping
from tools.qualify_hia_selfhost_line_scan import observe

WORK = 180
CLEANUP = 3
LIMIT = 1 << 20
MAPPING_SHA256 = 'b46111257e398b9869c51181af35f6033dcfdaef04d96c8e74448aeb6a5f2210'
SUPPORT_SHA256 = '3561c083c4376fb39c329514a9fc540ed1ff86b8c64b229dcd95afdd77307917'
OBSERVER_SHA256 = '830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30'
IMAGES = {
    'original-wrapper-original': ('original-original.image.bin', 641344, 'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'),
    'original-wrapper-candidate': ('original-candidate.image.bin', 642046, 'd8280daf9a85d5e714e4eb733d72d8589cf8edce4e352db0f71df06dc929569a'),
    'modified-wrapper-original': ('original-M3.image.bin', 641344, '4d83281194cd33ccfe047576e2475576dc277d7f1b6280f0aca285bfa2368228'),
    'modified-wrapper-candidate': ('candidate-M3.image.bin', 642046, 'e6b4c88fc7ed51f88c5dbd314a7f6f6fe70b50bf5d3f2d2161d1cab90ba46f46'),
}
CASES = [(family, source) for family in ('original-wrapper', 'modified-wrapper')
         for source in ('original-selfhost', 'original-full-renamed-selfhost')]


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def save(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def checked(path, expected):
    raw = path.read_bytes()
    if pin(raw) != expected:
        raise ValueError('complete input pin differs: ' + path.name)
    return raw


def decode(directory, record):
    name = record['file']
    if Path(name).name != name or record['encoding'] != 'zlib':
        raise ValueError('native retained stream path or encoding differs')
    compressed = checked(directory / name, record['stored'])
    decoder = zlib.decompressobj()
    raw = decoder.decompress(compressed, 24 + 3 * LIMIT + 1)
    if (not decoder.eof or decoder.unused_data or decoder.unconsumed_tail
            or pin(raw) != {key: record[key] for key in ('bytes', 'sha256')}):
        raise ValueError('complete bounded native stream differs')
    return raw


def source_identity(expected_head):
    def git(*args):
        p = subprocess.run(['git', '--no-replace-objects', '-C', str(ROOT), *args],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
        return p.stdout.decode().strip()
    head, tree = git('rev-parse', 'HEAD'), git('rev-parse', 'HEAD^{tree}')
    if head != expected_head or git('status', '--porcelain=v1', '--untracked-files=all'):
        raise ValueError('exact clean executing source differs')
    return {'head': head, 'tree': tree, 'clean': True}


def retained_inputs(directory):
    """Independently read all 964 raw observations, not just producer booleans."""
    registration_raw = (directory / 'REGISTRATION.json').read_bytes()
    result_raw = (directory / 'RESULT.json').read_bytes()
    rows_raw = (directory / 'OBSERVATIONS.jsonl').read_bytes()
    owner_raw = (directory.parent / 'owner.json').read_bytes()
    registration, result, owner = map(json.loads, (registration_raw, result_raw, owner_raw))
    if (registration['schema'] != 'hepta.hia.selfhost-state-read-native.v1'
            or registration['case_count'] != 241 or registration['native_differential_calls'] != 964
            or result['passed'] is not True or result['case_count'] != 241
            or result['native_differential_calls'] != 964
            or owner['status'] != 'OWNED_PROCESS_COMPLETED' or owner['returncode'] != 0
            or owner['qualification_seconds'] != 120 or owner['cleanup_seconds'] != 3
            or owner['timed_out'] is not False or owner['cleanup']['observed_echild'] is not True
            or owner['cleanup']['remaining_direct_children']):
        raise ValueError('original native component inventory or bounded owner differs')
    for name, expected in registration['source_pins'].items():
        checked(ROOT / name, expected)
    sources = {}
    for index, case in enumerate(registration['cases']):
        sources[index] = checked(directory / ('case-' + str(index) + '.source'), case['source'])
    observations = [json.loads(line) for line in rows_raw.splitlines()]
    if len(observations) != 482:
        raise ValueError('complete original raw native pair inventory differs')
    seen, selected, errors = set(), {}, set()
    for row in observations:
        index, family = row['case'], row['family']
        key = (index, family)
        if key in seen or family not in ('original-wrapper', 'modified-wrapper') or index not in sources:
            raise ValueError('duplicate or unknown native pair')
        seen.add(key)
        source = sources[index]
        pairs = []
        for arm in ('original', 'candidate'):
            item = row[arm]
            stdout, stderr, shared = (decode(directory, item[name])
                                      for name in ('stdout', 'stderr', 'shared_output'))
            if stderr or len(shared) != LIMIT:
                raise ValueError('native stream or shared-output extent differs')
            if item['returncode'] == -4:
                if stdout:
                    raise ValueError('native trap unexpectedly has a completed response')
                value = (-4, shared)
            elif item['returncode'] == 0:
                if (len(stdout) != 24 + len(source) + 2 * LIMIT or stdout[:8] != b'HIAOBR02'
                        or stdout[24:24 + len(source)] != source
                        or stdout[24 + len(source):24 + len(source) + LIMIT] != shared):
                    raise ValueError('complete source, output or workspace framing differs')
                workspace = stdout[24 + len(source) + LIMIT:]
                errors.add(struct.unpack_from('<Q', workspace, 40)[0])
                value = (0, stdout[:16], stdout[24:], shared)
            else:
                raise ValueError('unexpected native process outcome')
            pairs.append(value)
            for label in registration['cases'][index]['labels']:
                if (family, label) in CASES and arm == 'original':
                    if item['returncode'] != 0:
                        raise ValueError('registered measurement source does not return')
                    selected[(family, label)] = (source, stdout)
        if pairs[0] != pairs[1]:
            raise ValueError('complete independent native differential differs')
    if (len(seen) != 482 or set(selected) != set(CASES)
            or sorted(errors) != [0, 9, 11, 12, 18, 19, 23, 37, 38, 40, 45, 46, 62, 67]):
        raise ValueError('complete independent case/error/measurement inventory differs')
    return selected, {'raw_pairs_compared': len(seen), 'native_calls': 964,
        'all_fourteen_error_codes': sorted(errors),
        'registration': pin(registration_raw), 'result': pin(result_raw),
        'all_observations': pin(rows_raw), 'owner': pin(owner_raw)}


def qualify(native, observer_path, output, expected_head):
    started = time.monotonic()
    deadline = started + WORK
    native, observer_path, output = (Path(p).resolve() for p in (native, observer_path, output))
    output.mkdir(mode=0o700, exist_ok=False)
    source = source_identity(expected_head)
    if (sha256(Path(mapping.__file__).read_bytes()).hexdigest() != MAPPING_SHA256
            or sha256(Path(mapping.support.__file__).read_bytes()).hexdigest() != SUPPORT_SHA256):
        raise ValueError('complete retained dynamic-RX observer source differs')
    executable = checked(observer_path, {'bytes': 1107, 'sha256': OBSERVER_SHA256})
    selected, independent = retained_inputs(native)
    images = {key: checked(native / name, {'bytes': size, 'sha256': digest})
              for key, (name, size, digest) in IMAGES.items()}
    physical_observer = output / 'native-observer.elf'
    physical_observer.write_bytes(executable)
    physical_observer.chmod(0o500)
    affinity = sorted(os.sched_getaffinity(0))
    if not affinity or platform.machine() != 'x86_64':
        raise ValueError('native x86_64 measurement CPU is unavailable')
    selected_cpu = affinity[0]
    blocks = [{'round': r, 'case': list(CASES[(j + r) % 4]),
               'order': ['original', 'candidate', 'candidate', 'original']}
              for r in range(4) for j in range(4)]
    plan = {'schema': 'hepta.hia.selfhost-state-read-abba-plan.v1', 'source': source,
        'mapped_controls': 16, 'ordinary_calls': 64, 'blocks': blocks,
        'work_seconds': WORK, 'cleanup_seconds': CLEANUP, 'cold_seconds_unchanged': [180, 3],
        'per_call_seconds': 20, 'cpu_seconds': 10, 'address_bytes': 256 << 20,
        'stack_bytes': 8 << 20, 'mapping_capture_per_stream': 8 << 20,
        'primary_metric': 'original-observer native elapsed ns inside each actual compiler call',
        'secondary_metric': 'complete ordinary observer execute wall interval',
        'all_values_retained': True, 'mapped_times_excluded_from_ratios': True,
        'mapping_times_and_readbacks_in_total_budget': True,
        'private_affinity': [selected_cpu], 'original_affinity': affinity,
        'images': {key: pin(raw) for key, raw in images.items()}, 'observer': pin(executable),
        'inputs': {family + ':' + label: {'source': pin(data), 'expected': pin(wanted)}
                   for (family, label), (data, wanted) in selected.items()},
        'independent_full_native_readback': independent,
        'adoption_granted': False, 'whole_cold_qualified': False}
    save(output / 'FROZEN-PLAN.json', plan)
    report = {'schema': 'hepta.hia.selfhost-state-read-abba.v1', 'passed': False,
              'source': source, 'mapped': [], 'calls': [], 'blocks': [],
              'adoption_granted': False, 'whole_cold_qualified': False}

    def record():
        report['total_work_seconds'] = time.monotonic() - started
        save(output / 'REPORT.json', report)

    def mapped(position):
        for ci, case in enumerate(CASES):
            family, label = case
            data, wanted = selected[case]
            for arm in ('original', 'candidate'):
                if time.monotonic() >= deadline:
                    raise TimeoutError('registered whole component work deadline')
                key = family + '-' + arm
                directory = output / ('mapped-' + position + '-' + str(ci) + '-' + arm)
                # No IP sampling is requested. The original function directly
                # verifies the full dynamic image length and every RX byte.
                value = mapping.one(directory, physical_observer, executable,
                    images[key], data, wanted, None, None, deadline)
                if not value['passed'] or not value['child_reaped'] or value['samples']:
                    raise ValueError('complete mapped control did not terminate cleanly')
                report['mapped'].append({'position': position, 'case': list(case), 'arm': arm,
                    'report': pin((directory / 'REPORT.json').read_bytes()),
                    'full_RX_before_after': True, 'complete_original_response_equal': True})
                record()

    os.sched_setaffinity(0, {selected_cpu})
    try:
        record()
        mapped('pre')
        for bi, block in enumerate(blocks):
            case = tuple(block['case'])
            family, label = case
            data, wanted = selected[case]
            native_values, wall_values = [], []
            for within, arm in enumerate(block['order']):
                if time.monotonic() >= deadline:
                    raise TimeoutError('registered whole component work deadline')
                item, value = observe(output, 'ordinary-%02d-%d' % (bi, within), executable,
                                      images[family + '-' + arm], data)
                expected = (0, struct.unpack_from('<Q', wanted, 8)[0], data,
                            wanted[24 + len(data):24 + len(data) + LIMIT],
                            wanted[24 + len(data) + LIMIT:])
                if value != expected or item['native_elapsed_ns'] <= 0:
                    raise ValueError('complete ordinary native semantics differ')
                native_values.append(item['native_elapsed_ns'])
                wall_values.append(item['wall_elapsed_ns'])
                report['calls'].append({'block': bi, 'within': within, 'case': list(case),
                                        'arm': arm, 'observation': item})
                record()
            report['blocks'].append({**block, 'native_ns': native_values, 'wall_ns': wall_values,
                'native_speedup': (native_values[0] + native_values[3]) / (native_values[1] + native_values[2]),
                'wall_speedup': (wall_values[0] + wall_values[3]) / (wall_values[1] + wall_values[2])})
            record()
        mapped('post')
        if len(report['mapped']) != 16 or len(report['calls']) != 64 or len(report['blocks']) != 16:
            raise ValueError('original registered 80-call inventory differs')
        if source_identity(expected_head) != source or observer_path.read_bytes() != executable:
            raise ValueError('executing source or original observer changed')
        for key, (name, _, _) in IMAGES.items():
            if (native / name).read_bytes() != images[key]:
                raise ValueError('complete immutable compiler image changed')
        try:
            os.waitpid(-1, os.WNOHANG)
        except ChildProcessError:
            report['echild'] = True
        else:
            raise ValueError('unexpected live or unreaped child after registered comparison')
        report['per_case'] = {}
        for case in CASES:
            rows = [row for row in report['blocks'] if tuple(row['case']) == case]
            result = {}
            for metric in ('native', 'wall'):
                values = [row[metric + '_speedup'] for row in rows]
                result[metric] = {'all_four_ratios': values, 'median': statistics.median(values),
                                 'geometric_mean': math.exp(sum(math.log(v) for v in values) / 4)}
            report['per_case'][':'.join(case)] = result
        if time.monotonic() > deadline:
            raise TimeoutError('registered whole component work budget exceeded')
        report['passed'] = True
    finally:
        os.sched_setaffinity(0, set(affinity))
        report['affinity_restored'] = sorted(os.sched_getaffinity(0)) == affinity
        record()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--observer', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--expected-head', required=True)
    parser.add_argument('--worker', action='store_true')
    args = parser.parse_args()
    if args.worker:
        result = qualify(args.native, args.observer, args.output, args.expected_head)
        print(json.dumps({key: result[key] for key in ('passed', 'source', 'per_case',
                         'total_work_seconds', 'whole_cold_qualified')}, sort_keys=True))
        return 0
    from tools.hia_selfhost_process_owner import run_owned
    out = args.output.resolve()
    out.mkdir(mode=0o700, exist_ok=False)
    result = run_owned([sys.executable, str(Path(__file__).resolve()), '--worker',
        '--native', str(args.native.resolve()), '--observer', str(args.observer.resolve()),
        '--expected-head', args.expected_head, '--output', str(out / 'comparison')], cwd=ROOT,
        env={'PATH': '/usr/local/bin:/usr/bin:/bin', 'PYTHONPATH': str(ROOT),
             'PYTHONDONTWRITEBYTECODE': '1', 'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8', 'TMPDIR': str(out)},
        stdout_path=out / 'stdout.log', stderr_path=out / 'stderr.log', receipt_path=out / 'owner.json',
        qualification_seconds=WORK, cleanup_seconds=CLEANUP)
    print(json.dumps(result, sort_keys=True))
    return 0 if result.get('status') == 'OWNED_PROCESS_COMPLETED' and result.get('returncode') == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main())
