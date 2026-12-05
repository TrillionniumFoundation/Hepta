"""One bounded diagnostic of eight unchanged, previously completed Slot cases.

This is not the original Source49 gate and cannot produce a full-gate PASS.
The original complete-admission main retains its HOLD for an eight-case result.
"""
from __future__ import annotations

import base64
import cProfile
import gzip
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import pstats
import sys
import time

BASE = Path('/home/alex/HeptaRuntimeTasks/hia-source49-reference-v4-profile-a0c846c577cc-v1')
SOURCE = Path('/home/alex/HeptaRuntimeTasks/hia-source49-reference-v4-controls-a0c846c577cc-v1/source')
INPUT_SHA = 'a66dcf537af6fc3c485de927d2698ae3c5b54c6f1a435adbcff61cfc1acf365d'
OUTPUT = BASE / 'evidence' / 'observation'
EVIDENCE = BASE / 'evidence'


def need(value, message):
    if not value:
        raise ValueError(message)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def save(name, value):
    raw = (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True, allow_nan=False) + '\n').encode()
    with (OUTPUT / name).open('xb') as stream:
        need(stream.write(raw) == len(raw), 'short diagnostic output')
    need((OUTPUT / name).read_bytes() == raw, 'diagnostic output differs')
    return pin(raw)


def main():
    started = time.monotonic_ns()
    packed = (BASE / 'inputs.json.gz').read_bytes()
    need(hashlib.sha256(packed).hexdigest() == INPUT_SHA, 'diagnostic input identity differs')
    inputs = json.loads(gzip.decompress(packed))
    selected_ids = [row['case']['id'] for row in inputs['case_selection']]
    need(len(selected_ids) == len(set(selected_ids)) == 8, 'fixed eight-case selection differs')
    need(not any(name.startswith(('HEPTA_HIA', 'PYTHON')) for name in os.environ),
         'implicit native or Python selection environment is present')
    sys.path.insert(0, str(SOURCE))
    from tests import hia_slot_operations_observer as original
    from tests.hia_slot_public_observer_v4 import CollectorWitness
    from tests.hia_slot_operations_qualification_support import (
        admit_cases, canonical, ORACLE_PREFIX, DERIVED_FILE, pin as source_pin,
        regular_bytes, write_json,
    )

    # The actual independent backend remains the original implementation.
    # A selected package-native backend or a subprocess is not a diagnostic fallback.
    forbidden = []
    def reject_execution(event, arguments):
        if (event in {'subprocess.Popen', 'os.system', 'os.fork', 'os.forkpty', 'os.posix_spawn'}
                or event.startswith('os.exec') or event == 'ctypes.dlopen'):
            forbidden.append(event)
            raise RuntimeError('source-only diagnostic refused execution: ' + event)
    sys.addaudithook(reject_execution)

    oracle = SOURCE / ORACLE_PREFIX
    derived = SOURCE / DERIVED_FILE
    complete, input_pin = admit_cases(oracle, derived, 'derived7574')
    need(len(complete) == 7574, 'original complete finite domain differs')
    chosen = []
    for row in inputs['case_selection']:
        actual = complete[row['ordinal']]
        need(canonical(actual) == canonical(row['case']), 'selected complete case changed')
        need(hashlib.sha256(canonical(actual)).hexdigest() == row['canonical_sha256'],
             'selected complete case hash differs')
        chosen.append(actual)
    need(pin(regular_bytes(derived)) == {k: inputs['complete_case_file'][k]
                                      for k in ('bytes', 'sha256', 'git_blob')},
         'complete original 7574 source bytes differ')

    actual_observe_all = original.observe_all
    original_code = actual_observe_all.__code__
    calls = []
    profiler = cProfile.Profile()

    def diagnostic_observe_all(namespace, actual_cases, output):
        need(canonical(actual_cases) == canonical(complete), 'full original admission differs')
        need(actual_observe_all.__code__ is original_code, 'original observer code changed')
        backend = original._BACKEND
        need(backend['admission']['kind'] == 'INDEPENDENT_VM_COMPONENT_INJECTION'
             and backend['admission']['native_mapping'] is False,
             'actual backend is not the original independent VM')
        entry = backend['entry']
        from tests import hia_independent_vm as independent
        need(type(entry) is original._VMEntry
             and type(entry.machine) is independent._IndependentBlocks,
             'independent VM preparation did not retain its original ordinary path')
        need(entry.machine.dispatch._runtime.selected_scalar_reference() is None,
             'a native scalar reference is selected')
        need(entry.machine.operations is not None and entry.machine.operations.reference is True
             and all(row['reference']['scalar_specializations'] is False
                     for row in entry.machine.operations.relations),
             'the actual independent entry is not the reviewed unfolded reference dispatch')
        need(entry.machine.operations.reference_blocks
             and len(entry.machine.operations.block_relations) == sum(
                 len(blocks) for blocks in entry.machine.operations.reference_blocks.values())
             and all(row['mode'] == 'original-operation-block-reference.v1'
                     and row['scalar_specializations'] is False
                     for row in entry.machine.operations.block_relations)
             and all(record[0].__code__ is record[1]
                     and record[0].__defaults__ is record[2]
                     and record[0].__kwdefaults__ is record[3]
                     for blocks in entry.machine.operations.reference_blocks.values()
                     for record in blocks.values()),
             'the actual immutable block references differ from their checked code/defaults')
        save('admitted-selection.json', {
            'complete_case_count': len(actual_cases), 'profiled_case_count': len(chosen),
            'selected_cases': chosen, 'input': input_pin, 'admission': backend['admission'],
            'program_sha256': entry.program.sha256,
            'original_observe_code_filename': original_code.co_filename,
            'original_observe_code_firstlineno': original_code.co_firstlineno,
            'independent_vm_path': str(Path(independent.__file__).resolve()),
            'independent_vm_source': source_pin(independent.__file__),
        })
        witness = CollectorWitness(namespace, chosen, input_pin, oracle)
        before = time.monotonic_ns()
        try:
            with witness:
                profiler.enable()
                try:
                    result = actual_observe_all(namespace, chosen, output)
                finally:
                    profiler.disable()
        finally:
            elapsed = time.monotonic_ns() - before
            write_json(Path(output) / 'collector-witness.json', witness.document())
            profiler.dump_stats(str(OUTPUT / 'complete-profile.pstats'))
        calls.append({'elapsed_ns': str(elapsed), 'started': result[0], 'stopped': result[1],
                      'failures': result[2], 'raw_observation_sha256': result[3]})
        return result

    arguments = [str(SOURCE / 'tests/hia_slot_operations_observer.py'),
                 '--root', str(SOURCE), '--oracle-root', str(oracle),
                 '--derived-inputs', str(derived), '--group', 'derived7574', '--backend', 'vm',
                 '--capture-version', 'deferred-json-snapshots-v3',
                 '--product-freeze', str(EVIDENCE / 'qualification-source-freeze.json'),
                 '--product-freeze-sha256', inputs['qualification_freeze_pin']['sha256'],
                 '--output', str(OUTPUT)]
    previous_argv = sys.argv
    original.observe_all = diagnostic_observe_all
    sys.argv = arguments
    original_returncode = None
    try:
        original_returncode = original.main()
    finally:
        intact = original.observe_all is diagnostic_observe_all
        original.observe_all = actual_observe_all
        sys.argv = previous_argv
        need(intact and actual_observe_all.__code__ is original_code,
             'original observer binding changed during diagnostic')

    stats = pstats.Stats(str(OUTPUT / 'complete-profile.pstats'))
    rows = []
    for key, (primitive, total, own, cumulative, callers) in stats.stats.items():
        rows.append({'function': list(key), 'primitive_calls': primitive, 'total_calls': total,
                     'own_seconds': own, 'cumulative_seconds': cumulative,
                     'callers': [{'function': list(caller), 'raw_stats': list(values)
                                 if isinstance(values, tuple) else values}
                                for caller, values in sorted(callers.items())]})
    rows.sort(key=lambda row: (-row['cumulative_seconds'], row['function']))
    stats_pin = save('complete-profile.json', {'all_functions': rows,
                    'total_calls': stats.total_calls, 'primitive_calls': stats.prim_calls,
                    'total_own_seconds': stats.total_tt,
                    'raw_pstats': pin((OUTPUT / 'complete-profile.pstats').read_bytes())})
    report = json.loads((OUTPUT / 'report.json').read_bytes())
    controller = json.loads((OUTPUT / 'controller.json').read_bytes())
    need(original_returncode == 1 and report['status'] == 'HOLD'
         and report['planned'] == 7574, 'bounded diagnostic relabelled the complete original gate')
    need(len(calls) == 1 and calls[0]['started'] == calls[0]['stopped'] == selected_ids
         and not calls[0]['failures'] and not forbidden,
         'not all eight unchanged diagnostic cases completed')
    need(report['source_stable'] is True and report['product_stable'] is True
         and controller['counts']['returned_entries'] > 0
         and controller['counts']['retained_calls'] == [], 'original source/controller terminal differs')
    save('diagnostic-result.json', {
        'schema': 'hepta.reference-dispatch.slot-vm-profile.diagnostic.v4', 'status': 'DIAGNOSTIC_COMPLETED',
        'scope': 'eight unchanged original cases; cProfile overhead; no original-gate PASS',
        'original_full_gate_returncode': original_returncode, 'original_full_gate_status': report['status'],
        'original_full_gate_planned': report['planned'], 'original49_qualified': False,
        'candidate_native_executed': False, 'whole_language_soundness_proved': False,
        'selected_case_results': calls, 'profile': stats_pin,
        'original_raw_report': pin((OUTPUT / 'report.json').read_bytes()),
        'original_controller': controller, 'forbidden_execution_attempts': forbidden,
        'python': {'executable': sys.executable, 'version': sys.version},
        'different_from_original_GitHub_CPython_3_14_10': True,
        'package_versions': {name: importlib.metadata.version(name)
                             for name in ('jsonschema', 'setuptools', 'z3-solver')},
        'elapsed_ns': str(time.monotonic_ns() - started),
    })
    print(json.dumps({'status': 'DIAGNOSTIC_COMPLETED', 'cases': len(chosen),
                      'original_gate_status': 'HOLD', 'original49_qualified': False}), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

