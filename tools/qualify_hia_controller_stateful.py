"""Build recovered stateful controller components with the original HIA B2 limits.

This component qualification retains the original behavior cases and source
custody. It does not qualify the full cold chain, installation, ordinary
dispatch, or the complete nineteen-role controller.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import struct
import sys
import time
import traceback
import unittest

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

# Original capsule component order and its original emitted-image bound.
ROLES = {
    'worker-prepare': ('worker_prepare', 'native_filter_packer', ('worker_prepare',), 1 << 20),
    'job-receipt': ('job_receipt', 'job_receipt_packer', ('job_receipt',), 1 << 20),
    'job-supervisor': ('job_supervisor', 'job_supervisor_packer', ('job_supervisor', 'sha256_stream'), 1 << 20),
    'job-entry': ('job_entry', 'job_entry_packer', ('job_entry', 'sha256_stream'), 2 << 20),
    'job-observation': ('job_observation', 'job_observation_packer', ('job_observation', 'job_observation_json'), 2 << 20),
    'job-cancel': ('job_cancel', 'job_cancel_packer', ('job_cancel', 'job_observation_json', 'sha256_stream'), 1 << 20),
    'job-launch': ('job_launch', 'job_launch_packer', ('job_launch', 'job_launch_json', 'sha256_stream'), 4 << 20),
    'job-submit': ('job_submit', 'job_submit_packer', ('job_submit', 'job_submit_launch', 'job_submit_json', 'sha256_stream'), 4 << 20),
    'controller-install': ('controller_install', 'controller_install_packer', ('controller_install', 'controller_probe', 'sha256_stream'), 2 << 20),
}
HOLES = {
    'job-supervisor': ('job_supervisor_policy_hole', 'job_supervisor_sha_hole'),
    'job-entry': ('job_entry_policy_hole', 'job_entry_sha_hole'),
    'job-observation': ('job_observation_policy_hole', 'job_observation_json_hole'),
    'job-cancel': ('job_cancel_policy_hole', 'job_cancel_json_hole', 'job_cancel_sha_hole'),
    'job-launch': ('job_launch_policy_hole', 'job_launch_json_hole', 'job_launch_sha_hole'),
    'job-submit': ('job_submit_policy_hole', 'job_submit_launch_hole', 'job_submit_json_hole', 'job_submit_sha_hole'),
    'controller-install': ('policy_hole', 'stage_hole', 'sha_hole'),
}

def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}

def require(value, reason):
    if not value:
        raise ValueError(reason)

def capture(path):
    before = path.lstat()
    require(path.is_file() and not path.is_symlink() and before.st_nlink == 1,
            'source must be one regular file: ' + str(path))
    raw = path.read_bytes()
    after = path.lstat()
    fields = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
    identity = tuple(getattr(before, key) for key in fields)
    require(identity == tuple(getattr(after, key) for key in fields) and len(raw) == before.st_size,
            'source changed while capturing: ' + str(path))
    return raw, identity

def qualify(directory):
    started = time.monotonic()
    captures = {}
    for package in ('hepta', 'tools', 'tests'):
        for path in sorted((ROOT / package).rglob('*')):
            if path.is_file() and path.suffix in ('.py', '.S'):
                captures[path] = capture(path)
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from tools.hia_selfhost_limits import MAX_FUNCTIONS, MAX_BLOCKS, MAX_INSTRUCTIONS
    from tools.qualify_hia_selfhost import build_seed, compile_stage, invoke
    from tools.qualify_hia_selfhost_cli import inspect_executable
    from tools.hia_native_adapter_binding import read_adapter_binding, verify_adapter, elf_header
    from tools.build_hia_agent_batch_commit import adapter_layout

    modules = set()
    for _, packer, components, _ in ROLES.values():
        modules.add(packer)
        modules.update(components)
    require(len(modules) == 24, 'stateful source inventory differs')
    sources, counts = {}, {}
    for name in ('selfhost', *sorted(modules)):
        path = ROOT / 'examples/hia_bootstrap' / (name + '.hepta')
        captures[path] = capture(path)
        sources[name] = captures[path][0]
        document = assemble_program(sources[name]).as_dict()
        counts[name] = {
            'functions': len(document['functions']),
            'blocks': sum(len(fn['blocks']) for fn in document['functions']),
            'max_blocks_per_function': max(len(fn['blocks']) for fn in document['functions']),
            'instructions': sum(len(block['ops']) for fn in document['functions'] for block in fn['blocks'])}
        require(counts[name]['functions'] <= MAX_FUNCTIONS
                and counts[name]['blocks'] <= MAX_BLOCKS
                and counts[name]['max_blocks_per_function'] <= 256
                and counts[name]['instructions'] <= MAX_INSTRUCTIONS,
                'source requires a distinct admitted producer: ' + name)
    for relative in ('docs/HIA_SELFHOST_CORE_SUPPORT.json', 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json'):
        path = ROOT / relative
        captures[path] = capture(path)

    compiled = directory / 'compiled'
    compiled.mkdir()
    seed, seed_receipt = build_seed(compiled)
    first, first_receipt = compile_stage(compiled, 'B1', seed, sources['selfhost'], image_format='seed-shared')
    second, second_receipt = compile_stage(compiled, 'B2', first, sources['selfhost'])
    require(first.read_bytes() == second.read_bytes(), 'functional B1/B2 fixed point differs')
    images, compilation = {}, {}
    for name in sorted(modules):
        image, receipt = compile_stage(compiled, name, second, sources[name])
        images[name], compilation[name] = image, receipt
        print(json.dumps({'compiled': name, 'bytes': image.stat().st_size}), flush=True)

    packed = directory / 'packed'
    packed.mkdir()
    products = {}
    for role, (author_name, packer, components, capacity) in ROLES.items():
        author = importlib.import_module('tools.generate_hia_' + author_name)
        payloads = [images[name].read_bytes() for name in components]
        require(all(pin(raw)['sha256'] == compilation[name]['produced_sha256']
                    for name, raw in zip(components, payloads, strict=True)),
                'compiled component changed: ' + role)
        binding = None
        if role == 'worker-prepare':
            transport = importlib.import_module('tools.generate_hia_native_filter')
            magic = transport.MAGIC
            prefix, hole = transport.template()
            offsets = [hole]
        elif role == 'job-receipt':
            magic = author.PACKER_MAGIC
            adapter_source = captures[ROOT / author.ADAPTER_PATH][0]
            binding = read_adapter_binding(sources[packer], adapter_source, calls=1)
            adapter, holes, _ = adapter_layout(packed, author.ADAPTER_PATH, adapter_source,
                                               {'policy': 'policy_call_hole'})
            prefix = elf_header() + adapter
            offsets = [len(elf_header()) + holes['policy']]
        else:
            magic = int.from_bytes(b'HIACTIK1', 'little') if role == 'controller-install' else author.PACKER_MAGIC
            prefix, holes = author.template()
            require(set(holes) == set(HOLES[role]), 'adapter role inventory differs: ' + role)
            offsets = [holes[key] for key in HOLES[role]]
        wire = struct.pack('<' + 'Q' * (1 + len(payloads)), magic, *map(len, payloads)) + b''.join(payloads)
        # The functional observer retains its original 1 MiB arena. The
        # capsule's wider source-level bound does not enlarge that observer.
        observed_capacity = min(capacity, 1 << 20)
        require(len(wire) <= 1 << 20 and len(prefix) + sum(map(len, payloads)) <= observed_capacity,
                'current capsule requires a separately admitted larger builder: ' + role)
        result, raw = invoke(packed, 'pack-' + role, images[packer], wire,
                             capacity=observed_capacity, workspace_size=0)
        require(result.get('status') == 'returned' and type(result.get('abi_status')) is int
                and result['abi_status'] == 0 and type(result.get('core_u32')) is int
                and result.get('source_unchanged') is True
                and result.get('forbidden_compiler_modules_loaded') == [],
                'native HIA packing failed: ' + role)
        size = result['core_u32']
        require(0 < size <= observed_capacity and size == len(prefix) + sum(map(len, payloads)),
                'packed image extent differs: ' + role)
        # Independent expected bytes; only the actual native HIA output is published.
        expected = bytearray(prefix + b''.join(payloads))
        struct.pack_into('<2Q', expected, 96, size, size)
        position = len(prefix)
        for offset, payload in zip(offsets, payloads, strict=True):
            struct.pack_into('<i', expected, offset, position - offset - 4)
            position += len(payload)
        require(raw[:size] == expected, 'original capsule bytes differ: ' + role)
        if binding is not None:
            verify_adapter(raw[:size], payloads[0], binding, entries=(0,))
        inventory = inspect_executable(raw[:size])
        path = packed / ('hia-' + role)
        with path.open('xb') as stream:
            stream.write(raw[:size])
        path.chmod(0o700)
        products[role] = {'path': str(path), **pin(raw[:size]), 'components': list(components),
                          'packing_receipt': result, 'elf_inventory': inventory}
        print(json.dumps({'packed': role, 'bytes': size}), flush=True)

    # The original decorators must see the actual newly constructed executables.
    os.environ['HIA_TEST_WORKER_PREPARE_EXE'] = products['worker-prepare']['path']
    os.environ['HIA_TEST_JOB_RECEIPT_EXE'] = products['job-receipt']['path']
    os.environ['HIA_TEST_JOB_SUPERVISOR_EXE'] = products['job-supervisor']['path']
    suite = unittest.TestSuite()
    for name in ('tests.test_hia_worker_prepare', 'tests.test_hia_job_receipt', 'tests.test_hia_job_supervisor'):
        suite.addTests(unittest.defaultTestLoader.loadTestsFromName(name))
    require(suite.countTestCases() == 58, 'original stateful test inventory differs')
    with (directory / 'original-tests.log').open('x') as log:
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    tests_ok = (result.wasSuccessful() and result.testsRun == 58 and not result.skipped
                and not result.expectedFailures and not result.unexpectedSuccesses)

    for name, module in tuple(sys.modules.items()):
        if name.startswith(('hepta.', 'tools.', 'tests.')) and getattr(module, '__file__', None):
            path = Path(module.__file__).resolve()
            if path.is_relative_to(ROOT):
                require(path in captures, 'loaded source absent from capture: ' + str(path))
    for path, value in captures.items():
        require(capture(path) == value, 'captured source changed: ' + str(path))
    for value in products.values():
        require(pin(Path(value['path']).read_bytes()) == {key: value[key] for key in ('bytes', 'sha256')},
                'native product changed')
    for name, image in images.items():
        require(pin(image.read_bytes())['sha256'] == compilation[name]['produced_sha256'],
                'compiled component changed after packing: ' + name)
    report = {
        'schema': 'hepta.hia.controller-stateful-components.v1', 'complete': tests_ok,
        'source_root': str(ROOT),
        'source_inputs': {str(path.relative_to(ROOT)): pin(raw) for path, (raw, _) in captures.items()},
        'source_counts': counts, 'compiler_generations': [seed_receipt, first_receipt, second_receipt],
        'compilation_receipts': compilation, 'products': products,
        'tests': result.testsRun, 'skipped': result.skipped,
        'errors': [(str(test), error) for test, error in result.errors],
        'failures': [(str(test), error) for test, error in result.failures],
        'expected_failures': [(str(test), error) for test, error in result.expectedFailures],
        'unexpected_successes': [str(test) for test in result.unexpectedSuccesses],
        'seconds': time.monotonic() - started, 'python': sys.version,
        'qualified_scope': '24 source images and nine native capsules; original 58 worker-prepare, receipt, supervisor cases',
        'pending_behavior_scopes': ['job-entry', 'job-submit', 'job-observation', 'job-cancel', 'job-launch', 'controller-install'],
        'full_cold_chain_qualified': False, 'g3_qualified': False,
        'whole_controller_qualified': False, 'production_activated': False,
    }
    (directory / 'REPORT.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    require(tests_ok, 'original stateful component tests did not complete')
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    try:
        report = qualify(output)
    except BaseException as exc:
        (output / 'FAILURE.json').write_text(json.dumps({
            'type': type(exc).__name__, 'message': str(exc), 'traceback': traceback.format_exc(),
            'complete': False, 'full_cold_chain_qualified': False,
            'whole_controller_qualified': False}, indent=2) + '\n')
        raise
    print(json.dumps({'complete': report['complete'], 'tests': report['tests'],
                      'products': len(report['products']), 'seconds': report['seconds']}), flush=True)

if __name__ == '__main__':
    main()
