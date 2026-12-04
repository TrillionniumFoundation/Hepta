"""Bounded source-only diagnosis; never a whole Source72 qualification result.

The physical F23 source tree is read-only. The original observer methods,
independent VM, World ownership, one terminal collection, and original exact
expected values execute unchanged. Plain and cProfile are distinct fresh
children inside the original 180-second owned-tree supervisor (cleanup 3).
"""
from __future__ import annotations

import argparse
import cProfile
import gc
import hashlib
import json
import os
from pathlib import Path
import pstats
import subprocess
import sys
import time

SOURCE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f23-core-package-a0c846c577cc-v2/frozen-source')
BASE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f23-source72-timing-a0c846c577cc-v1')
DATA = BASE / 'input'
HEAD = '9bc700ad066756e89f02071f6796804fd7fb21d9'
TREE = '3bec677c931562458f2351f4bb98c9ef02bd0c32'
ORDINALS = tuple(range(232)) + tuple(range(11938, 11946))
SOURCE_PIN = {'bytes': 76847, 'sha256': 'c81d3690488aaadd98d48a8479e2d527fd731732b1433a1a8eb20c88256dc09f'}

def pin(path):
    digest, size = hashlib.sha256(), 0
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            digest.update(block)
            size += len(block)
    return {'bytes': size, 'sha256': digest.hexdigest()}

def write(path, value):
    with Path(path).open('x') as f:
        json.dump(value, f, sort_keys=True, indent=2)
        f.write('\n')

def identity():
    return {'pid': os.getpid(), 'pgid': os.getpgrp(), 'argv': sys.argv,
            'runtime': sys.version, 'executable': sys.executable, 'cwd': str(Path.cwd())}

def git_state():
    def git(*args):
        result = subprocess.run(['git', '--no-optional-locks', '-C', str(SOURCE), *args],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                check=True, timeout=10)
        assert result.stderr == b''
        return result.stdout.decode()
    result = {'head': git('rev-parse', 'HEAD').strip(),
              'tree': git('rev-parse', 'HEAD^{tree}').strip(),
              'status': git('status', '--porcelain=v1', '--untracked-files=all')}
    assert result == {'head': HEAD, 'tree': TREE, 'status': ''}, result
    return result

def source_and_inputs(output):
    assert sys.dont_write_bytecode and sys.flags.isolated
    assert SOURCE.is_dir() and BASE.is_dir()
    sys.path.insert(0, str(SOURCE))
    from tests import hia_service_bootstrap_support as support
    manifest = json.loads((DATA / 'input-manifest.json').read_bytes())
    assert manifest['source_commit'] == HEAD and manifest['source_tree'] == TREE
    assert manifest['ordinals'] == list(ORDINALS) and manifest['selected_count'] == 240
    assert manifest['full_domain_count'] == 15830 and manifest['source_pin_count'] == 586
    for name, expected in manifest['files'].items():
        assert Path(name).name == name and pin(DATA / name) == expected, name
    assert pin(DATA / 'source-before.json') == SOURCE_PIN
    expected_source = support.parse((DATA / 'source-before.json').read_bytes())
    before = support.source_snapshot()
    assert len(before) == 586 and before == expected_source
    write(output / 'source-before.json', before)
    return support, manifest, before

def gc_sample():
    # Observe after the original terminal collection. No extra collection,
    # freeze, threshold change, disabling, or retained object list is used.
    objects = gc.get_objects()
    count = len(objects)
    del objects
    return {'tracked_objects': count, 'counts': list(gc.get_count()),
            'stats': gc.get_stats(), 'enabled': gc.isenabled(),
            'thresholds': list(gc.get_threshold())}

def save_profile(profile, output, label):
    profile.dump_stats(str(output / (label + '.pstats')))
    stats = pstats.Stats(profile)
    records = [{'file': key[0], 'line': key[1], 'function': key[2],
                'primitive_calls': value[0], 'calls': value[1],
                'internal_seconds': value[2], 'cumulative_seconds': value[3]}
               for key, value in stats.stats.items()]
    records.sort(key=lambda value: value['cumulative_seconds'], reverse=True)
    write(output / (label + '.json'), {
        'total_calls': stats.total_calls, 'primitive_calls': stats.prim_calls,
        'total_internal_seconds': stats.total_tt, 'functions': records})

def case_child(mode):
    output = BASE / 'sequence' / mode
    output.mkdir(mode=0o700, exist_ok=False)
    started, cpu_started = time.perf_counter(), time.process_time()
    support, manifest, before = source_and_inputs(output)
    from tests import hia_service_bootstrap_observer as observer
    oracle = observer.oracle
    input_raw, value, input_pin = support.capture_json(DATA / 'complete-inputs.json')
    frozen_cases, frozen_raw = oracle.cases()
    assert len(value['cases']) == 15830
    assert oracle.canonical(value['cases'][:232]) == oracle.canonical(frozen_cases)
    assert len({row['id'] for row in value['cases']}) == 15830
    cases = observer.CaseBytes(value['cases'])
    del value
    profile = cProfile.Profile() if mode == 'profile' else None
    if profile is not None:
        profile.enable()
    backend_started = time.perf_counter()
    backend = observer.Backend('vm', None, compatibility=True)
    backend_seconds = time.perf_counter() - backend_started
    initial_gc = gc_sample()
    streams = {name: observer.output_stream(output / name) for name in (
        'observations.jsonl', 'raw-tracebacks.jsonl', 'late-events.jsonl',
        'differences.jsonl', 'entry-counts.jsonl', 'progress.jsonl',
        'case-terminals.jsonl', 'timings.jsonl')}
    def late_sink(row):
        streams['late-events.jsonl'].write(oracle.canonical(row) + b'\n')
    unraisables = []
    def unraisable_hook(event):
        row = {'type': type(event.exc_value).__name__, 'message': event.err_msg,
               'object_type': type(event.object).__name__}
        unraisables.append(row)
        sys.__stderr__.write('bootstrap unraisable: ' + json.dumps(row, ensure_ascii=True) + '\n')
        sys.__stderr__.flush()
    sys.unraisablehook = unraisable_hook
    completed, mismatches, total_entries = 0, 0, 0
    stage_sums = {name: 0.0 for name in ('observe', 'seal', 'write_observation',
                 'case_terminal', 'compare', 'write_tail', 'sampling')}
    fatal = None
    expected_digest, actual_digest = hashlib.sha256(), hashlib.sha256()
    expected_bytes = actual_bytes_count = 0
    try:
        with (DATA / 'expected-observations.jsonl').open('rb') as expected_stream, \
             (DATA / 'expected-case-terminals.jsonl').open('rb') as terminal_stream:
            for selected_index, ordinal in enumerate(ORDINALS):
                case = cases[ordinal]
                case_id = case['id']
                assert case_id == manifest['ordered_ids'][selected_index]
                wall0, cpu0 = time.perf_counter(), time.process_time()
                streams['progress.jsonl'].write(oracle.canonical({
                    'event': 'start', 'ordinal': ordinal, 'id': case_id}) + b'\n')
                boundary = observer.CaseTerminal(case)
                before_entries = backend.image._entry.calls
                functions, namespace, captured_builtins = backend.select(case)
                t0 = time.perf_counter()
                actual, trace = oracle.observe(case, functions=functions, namespace=namespace,
                    captured_builtins=captured_builtins, retain_world=boundary.retain)
                t1 = time.perf_counter()
                actual_bytes, frozen_actual = observer.seal_record(actual, late_sink)
                t2 = time.perf_counter()
                raw_actual = actual_bytes + b'\n'
                streams['observations.jsonl'].write(raw_actual)
                streams['raw-tracebacks.jsonl'].write(oracle.canonical(trace) + b'\n')
                t3 = time.perf_counter()
                terminal = boundary.finish()
                raw_terminal = oracle.canonical(terminal) + b'\n'
                streams['case-terminals.jsonl'].write(raw_terminal)
                t4 = time.perf_counter()
                expected_raw = expected_stream.readline()
                expected_terminal = terminal_stream.readline()
                assert expected_raw.endswith(b'\n') and expected_terminal.endswith(b'\n')
                expected_value = support.parse(expected_raw)
                assert expected_value['id'] == case_id
                expected_digest.update(expected_raw)
                expected_bytes += len(expected_raw)
                actual_digest.update(raw_actual)
                actual_bytes_count += len(raw_actual)
                if oracle.canonical(expected_value) != actual_bytes or raw_actual != expected_raw:
                    mismatches += 1
                    streams['differences.jsonl'].write(oracle.canonical({
                        'id': case_id, 'ordinal': ordinal, 'channel': 'observations',
                        'differences': support.differences(expected_value, frozen_actual)}) + b'\n')
                if expected_terminal != raw_terminal:
                    mismatches += 1
                    streams['differences.jsonl'].write(oracle.canonical({
                        'id': case_id, 'ordinal': ordinal, 'channel': 'case-terminal',
                        'differences': support.differences(support.parse(expected_terminal), terminal)}) + b'\n')
                t5 = time.perf_counter()
                entries = backend.image._entry.calls - before_entries
                total_entries += entries
                streams['entry-counts.jsonl'].write(oracle.canonical({
                    'id': case_id, 'entries': entries, 'public_code': backend.public_code,
                    'explicit_unselected': case['method'] == '__init__'
                        and case['scenario'] == 'actual-public-unselected'}) + b'\n')
                streams['progress.jsonl'].write(oracle.canonical({
                    'event': 'stop', 'ordinal': ordinal, 'id': case_id}) + b'\n')
                # Match the original release point. expected_value intentionally
                # remains until the next comparison, as in the original loop.
                del actual, trace, frozen_actual
                t6 = time.perf_counter()
                sample = gc_sample() if (selected_index % 32 == 0 or selected_index >= 231) else None
                t7 = time.perf_counter()
                times = dict(zip(stage_sums, (t1-t0, t2-t1, t3-t2, t4-t3,
                                             t5-t4, t6-t5, t7-t6)))
                for key, seconds in times.items():
                    stage_sums[key] += seconds
                streams['timings.jsonl'].write(oracle.canonical({
                    'selected_index': selected_index, 'ordinal': ordinal, 'id': case_id,
                    'elapsed_seconds': t7-wall0, 'cpu_seconds': time.process_time()-cpu0,
                    'stage_seconds': times, 'entries': entries, 'gc_sample': sample,
                    'frame_argument_records': len(backend.frame_arguments)}) + b'\n')
                completed += 1
                if profile is not None and (completed % 32 == 0 or completed == len(ORDINALS)):
                    profile.disable()
                    save_profile(profile, output, f'profile-after-{completed:03d}')
                    profile.enable()
            assert expected_stream.read(1) == terminal_stream.read(1) == b''
    except BaseException as error:
        fatal = {'type': type(error).__name__, 'message': str(error),
                 'completed': completed, 'ordinal': locals().get('ordinal'),
                 'id': locals().get('case_id')}
        raise
    finally:
        if profile is not None:
            profile.disable()
            save_profile(profile, output, 'profile-final')
        write(output / 'execution-progress.json', {
            'completed': completed, 'expected_count': 240, 'fatal': fatal,
            'original_domain_count': 15830, 'qualification': False})
    assert not backend.poison_calls and not unraisables
    after = support.source_snapshot()
    assert before == after
    from tools.hia_bootstrap_source_history import unchanged
    unchanged(SOURCE, backend.history_captures)
    support.exact_reread(DATA / 'complete-inputs.json', input_raw)
    for name, expected in manifest['files'].items():
        assert pin(DATA / name) == expected, name
    write(output / 'source-after.json', after)
    report = {'schema': 'hepta.source72-bounded-timing-diagnostic.v1', **identity(),
              'mode': mode, 'source_commit': HEAD, 'source_tree': TREE,
              'source_pin_count': 586, 'selected_count': 240, 'completed': completed,
              'original_domain_count': 15830, 'qualification': False,
              'status': 'DIAGNOSTIC_COMPLETE_MATCH' if mismatches == 0 else 'HOLD',
              'mismatches': mismatches, 'unraisables': unraisables,
              'independent_vm_entries': total_entries, 'backend_seconds': backend_seconds,
              'stage_seconds': stage_sums, 'elapsed_seconds': time.perf_counter()-started,
              'cpu_seconds': time.process_time()-cpu_started,
              'initial_gc': initial_gc, 'final_gc': gc_sample(),
              'source_before': pin(output / 'source-before.json'),
              'source_after': pin(output / 'source-after.json'),
              'expected_observations': {'bytes': expected_bytes, 'sha256': expected_digest.hexdigest()},
              'actual_observations': {'bytes': actual_bytes_count, 'sha256': actual_digest.hexdigest()},
              'late_events_require_natural_process_exit': True,
              'frame_argument_records': len(backend.frame_arguments)}
    write(output / 'report.json', report)
    return 0 if completed == 240 and mismatches == 0 else 1

def sequence():
    output = BASE / 'sequence'
    output.mkdir(mode=0o700, exist_ok=False)
    support, manifest, before = source_and_inputs(output)
    results = {}
    for mode in ('plain', 'profile'):
        receipt, report, raw = support.run_child(output, mode,
            [sys.executable, '-I', '-B', str(Path(__file__).resolve()), '--role', mode], seconds=180)
        assert report['status'] == 'DIAGNOSTIC_COMPLETE_MATCH'
        results[mode] = {'receipt': receipt, 'report': report,
                         'files_after_natural_exit': {str(path.relative_to(output / mode)): pin(path)
                             for path in (output / mode).iterdir() if path.is_file()}}
    assert before == support.source_snapshot()
    write(output / 'report.json', {'schema': 'hepta.source72-timing-sequence.v1', **identity(),
        'status': 'DIAGNOSTIC_COMPLETE_MATCH', 'qualification': False,
        'selected_count_per_child': 240, 'original_domain_count': 15830,
        'source_pin_count': 586, 'source_commit': HEAD, 'results': results})
    return 0

def owner():
    before_git = git_state()
    support, manifest, before = source_and_inputs(BASE)
    write(BASE / 'git-before.json', before_git)
    try:
        receipt, report, raw = support.run_owned_tree(BASE, 'sequence',
            [sys.executable, '-I', '-B', str(Path(__file__).resolve()), '--role', 'sequence'], seconds=180)
        print(json.dumps({'diagnostic': True, 'qualification': False,
                          'state': report['status'], 'owner': receipt,
                          'children': {mode: row['report'] for mode, row in report['results'].items()}},
                         sort_keys=True), flush=True)
    finally:
        after_git = git_state()
        assert after_git == before_git and support.source_snapshot() == before
        write(BASE / 'git-after.json', after_git)
    return 0

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--role', choices=('owner', 'sequence', 'plain', 'profile'), required=True)
    role = parser.parse_args().role
    raise SystemExit(owner() if role == 'owner' else sequence() if role == 'sequence' else case_child(role))
