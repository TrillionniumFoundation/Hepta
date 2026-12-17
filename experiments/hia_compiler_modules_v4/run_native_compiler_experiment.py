"""Explicit scratch experiment through the unchanged ordinary compile_stage.

Retain the complete cold status; the original experiment did not qualify as a
whole. This does not create a release/install manifest or execute emitted objects.
The existing isolated runner, time/memory limits and ABI checks are unchanged.
"""
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys
import time

from generate_compiler_module_v4 import HERE, REPO
from tools.qualify_hia_selfhost import compile_stage, CHILD, CAPACITY, NATIVE_OBSERVER

def digest(raw):
    return sha256(raw).hexdigest()


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generations', type=Path, required=True,
                        help='Existing B1/B2/B3 images, receipts and retained B3.input.bin')
    parser.add_argument('--cold-report', type=Path, required=True)
    parser.add_argument('--compiler-sha256', required=True)
    parser.add_argument('--compiler-source-sha256', required=True)
    args = parser.parse_args()
    generations = args.generations.resolve()
    cold_path = args.cold_report.resolve()
    compiler_sha, compiler_source_sha = args.compiler_sha256, args.compiler_source_sha256
    for value in (compiler_sha, compiler_source_sha):
        if len(value) != 64 or any(char not in '0123456789abcdef' for char in value):
            raise ValueError('Exact lowercase compiler/source SHA256 identities required')
    before = {name: (HERE / name).read_bytes() for name in (
        'compiler_module_v4.hepta', 'compiler_module_v4_frontend.hepta', 'compiler_module_v4_linker.hepta',
        'closure_fixture.json', 'closure_workspace.json',
        *(module + suffix for module in ('compiler_state', 'compiler_types', 'compiler_names', 'compiler_exports')
          for suffix in ('.packet', '.reference.o')))}
    compiler = generations / 'B3.image.bin'
    cold_raw = cold_path.read_bytes()
    cold = json.loads(cold_raw)
    if (type(cold) is not dict or cold.get('schema') != 'hepta.hia.selfhost-cold-replay.v1'
            or type(cold.get('source_manifest')) is not dict
            or cold['source_manifest'].get('examples/hia_bootstrap/selfhost.hepta') != compiler_source_sha):
        raise ValueError('The cold source manifest does not bind the retained compiler input')
    receipts = {}
    for generation in ('B1', 'B2', 'B3'):
        raw = (generations / (generation + '.image.bin')).read_bytes()
        receipt_raw = (generations / (generation + '.receipt.json')).read_bytes()
        receipt = json.loads(receipt_raw)
        if (digest(raw) != compiler_sha or receipt.get('status') != 'returned'
                or receipt.get('abi_status') != 0 or receipt.get('produced_sha256') != compiler_sha
                or receipt.get('source_unchanged') is not True
                or receipt.get('forbidden_compiler_modules_loaded') != []
                or receipt.get('input_sha256') != compiler_source_sha):
            raise ValueError('retained complete generation evidence differs')
        receipts[generation] = {'image_sha256': digest(raw), 'receipt_sha256': digest(receipt_raw)}
    if digest((generations / 'B3.input.bin').read_bytes()) != compiler_source_sha:
        raise ValueError('retained threaded authoring source differs')
    if CAPACITY != 1 << 20 or NATIVE_OBSERVER is not None:
        raise ValueError('ordinary runner profile changed')
    child_sha = digest(CHILD.read_bytes())
    if child_sha != json.loads((generations / 'B3.receipt.json').read_bytes())['runner_sha256']:
        raise ValueError('existing isolated child changed after retained generation')
    output = HERE / 'native-compiler-experiment'
    output.mkdir()
    report = {'schema': 'hepta.audit.compiler-module-v4-native-experiment.v1',
              'status': 'RUNNING', 'compiler': receipts, 'compiler_source_sha256': compiler_source_sha,
              'compiler_path': str(compiler), 'cold_report_path': str(cold_path),
              'cold_report_sha256': digest(cold_raw), 'cold_overall_status': cold.get('status'),
              'cold_checks': cold.get('checks'),
              'upstream_cold_report_claims_pass': cold.get('status') == 'COLD_SELFHOST_REPLAY_PASS',
              'full_cold_qualification_passed': False,
              'experiment_source_admitted_by_cold_contract': False,
              'ordinary_compile_stage_source_sha256': digest((REPO / 'tools/qualify_hia_selfhost.py').read_bytes()),
              'runner_sha256': child_sha, 'source_inputs': {name: digest(raw) for name, raw in before.items()},
              'host': {'system': platform.system(), 'machine': platform.machine(), 'python': sys.version},
              'compiler_capacity': 1 << 20, 'compiler_workspace': 1 << 20,
              'existing_call_wall_timeout_seconds': 20, 'new_native_loader_or_ffi': False,
              'output_objects_executed': False, 'production_activated': False,
              'whole_compiler_selfhosting_proved': False, 'stages': []}
    report_path = output / 'experiment.json'

    def save():
        report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')

    save()
    started = time.monotonic()
    try:
        image, receipt = compile_stage(output, 'compiler-module-v4', compiler, before['compiler_module_v4.hepta'])
        report['stages'].append(receipt)
        save()
        for module in ('compiler_state', 'compiler_types', 'compiler_names', 'compiler_exports'):
            path, receipt = compile_stage(output, module, image, before[module + '.packet'], output_extension='.o')
            actual = path.read_bytes()
            expected = before[module + '.reference.o']
            receipt['matches_complete_Core_interpreter_object'] = actual == expected
            receipt['reference_sha256'] = digest(expected)
            report['stages'].append(receipt)
            save()
            if actual != expected:
                raise AssertionError('native and complete interpreter object differ: ' + module)
        if (any((HERE / name).read_bytes() != raw for name, raw in before.items())
                or digest(compiler.read_bytes()) != compiler_sha or cold_path.read_bytes() != cold_raw
                or digest(CHILD.read_bytes()) != child_sha):
            raise AssertionError('immutable experiment input changed')
        report['status'] = 'SCRATCH_NATIVE_OBJECT_BYTE_AGREEMENT_PASS'
    except Exception as exc:
        report['status'] = 'SCRATCH_NATIVE_OBJECT_EXPERIMENT_FAILED'
        report['error'] = type(exc).__name__ + ': ' + str(exc)
        raise
    finally:
        report['seconds'] = time.monotonic() - started
        save()
    print(json.dumps({'status': report['status'], 'seconds': report['seconds'],
                      'stages': [{'case': row['case'], 'produced_bytes': row['produced_bytes'],
                                  'produced_sha256': row['produced_sha256'],
                                  'reference_equal': row.get('matches_complete_Core_interpreter_object')}
                                 for row in report['stages']]}, indent=2))


if __name__ == '__main__':
    main()
