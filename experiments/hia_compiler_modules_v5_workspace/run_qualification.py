#!/usr/bin/env python3
"""Rebuild fixed HIA owners and observe the explicit compile-only workspace path.

CI selects a completed matching-source cold report. An explicitly separate
option reuses only the known development compiler and grants no cold status.
Each owner build or workspace attempt retains wall20/CPU10/cleanup3; the final
targets are stored and checked, never loaded or executed.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]


def qualification_inputs():
    from experiments.hia_compiler_modules_v5.scale_fixture import program, alias_control
    from experiments.hia_compiler_modules_v5_workspace.workspace_protocol import wire

    def partition(count, rounds):
        original = program(count, rounds)
        original['functions'][0]['name'] = 'begin'
        width = count // 4
        parts = []
        for index in range(4):
            functions = original['functions'][index * width:(index + 1) * width]
            next_symbol = 'f' + str((index + 1) * width)
            imports = [] if index == 3 else [{'alias': next_symbol, 'module': 'part_' + str(index + 1), 'symbol': next_symbol}]
            parts.append({'core': {'schema': original['schema'], 'module': 'part_' + str(index), 'functions': functions},
                          'imports': imports, 'exports': [functions[0]['name']]})
        return {'schema': 'hepta.hia.core-workspace.v1', 'entry': 'part_0', 'modules': [parts[i] for i in (0, 2, 3, 1)]}

    small = partition(4, 1)
    missing = deepcopy(small)
    missing['modules'][0]['core']['functions'][0]['blocks'][0]['term']['values'] = ['absent']
    private = deepcopy(small)
    private['modules'][2]['exports'] = []
    alias = alias_control()
    alias_workspace = {'schema': 'hepta.hia.core-workspace.v1', 'entry': alias['module'],
                       'modules': [{'core': alias, 'imports': [], 'exports': ['f0']}]}
    return tuple((name, wire(document), entry, status, calls, phase, code) for name, document, entry, status, calls, phase, code in (
        ('four-modules', small, 'begin', 'COMPILE_ONLY_PASS', 10, None, None),
        ('scale-140-10296', partition(140, 17), 'begin', 'COMPILE_ONLY_PASS', 10, None, None),
        ('missing-ssa', missing, 'begin', 'WORKSPACE_REJECTED', 1, 'whole_core', 'E_HIA_SSA'),
        ('private-import', private, 'begin', 'WORKSPACE_REJECTED', 1, 'native_graph', 4294967285),
        ('alias', alias_workspace, 'f0', 'WORKSPACE_REJECTED', 1, 'whole_core', 'E_HIA_LOAN')))


def run(output, *, cold_report=None, development_compiler=None):
    from experiments.hia_compiler_modules_v5_workspace import compile_workspace as observer, owner_selection, owner_build
    require, save, canonical, digest = observer.require, observer.save, observer.canonical, observer.digest
    require((cold_report is None) != (development_compiler is None), 'one explicit compiler input required')
    output = output.resolve()
    require(output != ROOT and ROOT not in output.parents, 'qualification output must be outside repository')
    if cold_report is not None:
        raw = owner_selection.capture_file(cold_report.resolve(strict=True), 8 << 20).raw
        cold = json.loads(raw)
        require(cold.get('status') == 'COLD_SELFHOST_REPLAY_PASS', 'completed cold report required; no development fallback')
        nested = owner_selection.capture_file(Path(cold['nested_report']), owner_build.COLD_QUALIFICATION_BYTES).raw
        require(digest(nested) == cold['nested_report_sha256'], 'cold nested report digest differs')
        compiler = Path(json.loads(nested)['generations'][-1]['produced_image'])
    else:
        compiler = development_compiler.resolve(strict=True)
    owner_build.compiler_inputs(compiler, None if cold_report is None else cold_report.resolve(strict=True))
    output.mkdir(parents=True, mode=0o700, exist_ok=False)
    report = {'schema': 'hepta.audit.explicit-workspace-source-qualification.v1', 'status': 'HOLD',
              'target_image_loaded': False, 'target_image_executed': False, 'workspace_cold_qualified': False,
              'ordinary_MCP_workspace_entry_changed': False, 'cases': []}
    try:
        built = owner_build.build_owners(compiler, output / 'owners-build', cold_report=cold_report)
        build_raw = owner_selection.capture_file(built, 2 << 20).raw
        build = json.loads(build_raw)
        report.update(owner_build_report_sha256=digest(build_raw), owner_build=build,
                      source_map_sha256=build['source_map_sha256'], compiler_input_scope=build['scope'])
        inputs = output / 'inputs'
        inputs.mkdir(mode=0o700)
        for name, raw, entry, status, calls, phase, code in qualification_inputs():
            input_path = inputs / (name + '.json')
            save(input_path, raw)
            command = [sys.executable, '-I', '-B', str(ROOT / 'experiments/hia_compiler_modules_v5_workspace/compile_workspace.py'),
                       '--workspace', str(input_path), '--entry', entry, '--owners-build', str(built.parent),
                       '--owners-build-sha256', digest(build_raw), '--output', str(output / name)]
            started = time.monotonic_ns()
            process = subprocess.run(command, cwd=ROOT, env={'PATH': os.defpath, 'PYTHONDONTWRITEBYTECODE': '1'}, capture_output=True)
            finished = time.monotonic_ns()
            save(output / (name + '.stdout.raw'), process.stdout)
            save(output / (name + '.stderr.raw'), process.stderr)
            raw_report = owner_selection.capture_file(output / name / 'report.json', 4 << 20).raw
            observed = json.loads(raw_report)
            child = observed.get('child', {})
            error = child.get('error')
            case = {'case': name, 'workspace_sha256': digest(raw), 'report_sha256': digest(raw_report),
                    'returncode': process.returncode, 'status': observed['status'],
                    'completed_native_calls': child.get('completed_native_calls'), 'elapsed_ns': finished - started,
                    'expected_status': status, 'expected_native_calls': calls, 'error': error}
            report['cases'].append(case)
            require(observer.owner_completed(observed['owner']) and observed['status'] == status
                    and observed['source_map_sha256'] == report['source_map_sha256']
                    and child['completed_native_calls'] == calls and process.returncode == (0 if status == 'COMPILE_ONLY_PASS' else 2)
                    and observed['target_image_loaded'] is False and observed['target_image_executed'] is False,
                    'workspace qualification case did not match its original owner observation: ' + name)
            if phase is None:
                require(observed['native_products_bound_to_actual_owner_outputs'] == calls and error is None,
                        'complete workspace products lack their actual native-output bindings')
            else:
                require(error['phase'] == phase and error['code'] == code, 'workspace refusal phase/code differs')
            case['passed'] = True
            print(json.dumps({'case': name, 'status': status, 'completed_native_calls': calls}), flush=True)
        report.update(status='EXPLICIT_WORKSPACE_SOURCE_QUALIFICATION_PASS', completed_owner_build_calls=4,
                      completed_workspace_calls=sum(row['completed_native_calls'] for row in report['cases']))
    except BaseException as error:
        report['error'] = {'type': type(error).__name__, 'message': str(error)}
        raise
    finally:
        save(output / 'qualification.json', canonical(report))
    return report


def main():
    if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
        raise ValueError('isolated Python without bytecode writes required')
    if any(key.startswith('HEPTA_HIA_') for key in os.environ):
        raise ValueError('qualification refuses ambient native selectors')
    sys.path.insert(0, str(ROOT))
    from hepta.hia_module_import_scope import select_repository_namespaces
    select_repository_namespaces()
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument('--cold-report', type=Path)
    choice.add_argument('--development-compiler', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--owner-child', type=Path)
    parser.add_argument('--request-sha256')
    args = parser.parse_args()
    if args.owner_child is not None:
        if args.cold_report is not None or args.development_compiler is not None or args.output is not None:
            parser.error('owner child cannot accept parent selections')
        from experiments.hia_compiler_modules_v5_workspace.owner_build import child
        child(args.owner_child, args.request_sha256)
        return
    if args.output is None or (args.cold_report is None and args.development_compiler is None):
        parser.error('output and one explicit compiler selection are required')
    result = run(args.output, cold_report=args.cold_report, development_compiler=args.development_compiler)
    print(json.dumps({'status': result['status'], 'owner_build_calls': result['completed_owner_build_calls'],
                      'workspace_calls': result['completed_workspace_calls'], 'target_executions': 0}), flush=True)


if __name__ == '__main__':
    main()
