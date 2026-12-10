"""Finite installed-layout native example, separate from production Worker qualification.

Only captured native bytes and mechanical bridge modules enter the isolated
site. The unchanged disposable byte observer executes the compiler. No tools
package, checkout fallback, host parser, verifier or emitter is admitted.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

BRIDGES = (
    'hia_typed_native_coordinator', 'hia_nominal_program_native', 'hia_loaded_source',
    'hia_native_admission_io', 'hia_program_selfhost', 'artifact_publication',
    'clang_capture', 'object_symbols', 'object_structure', 'hia_json_preflight_native',
    'hia_core_json_frontend_native', 'hia_json_decode_native',
    'hia_elf_shared_linker_native', 'elf_shared_abi',
    'hia_safe_core_elf_inventory_native', 'hia_safe_core_elf',
)


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def put(path, raw, mode=0o600):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
    path.chmod(mode)
    assert path.read_bytes() == raw
    return {'path': str(path), **pin(raw)}


def document(path, value):
    return put(path, (json.dumps(value, sort_keys=True, indent=2) + '\n').encode())


def prepare(source, baseline_path, support_path, inventory_path, output):
    source = source.resolve(strict=True)
    baseline = json.loads(baseline_path.read_bytes())
    output.mkdir(mode=0o700)
    site, product = output / 'site', output / 'product'
    copied = []
    for name in ('__init__', *BRIDGES):
        copied.append(put(site / 'hepta' / (name + '.py'),
                          (source / 'hepta' / (name + '.py')).read_bytes()))
    owner = source / 'tests/hia_typed_native_coordinator_owner.py'
    copied.append(put(site / 'audit_process_owner.py', owner.read_bytes()))
    observer = source / 'tools/hia_selfhost_child.py'
    copied.append(put(output / 'compiler_observer.py', observer.read_bytes()))
    selected = baseline['coordinator']
    original_manifest = Path(selected['path'])
    raw = original_manifest.read_bytes()
    assert pin(raw) == {key: selected[key] for key in ('bytes', 'sha256')}
    manifest = json.loads(raw)
    copied.append(put(product / 'coordinator-manifest.json', raw))
    for name in (manifest['executable_path'], manifest['nominal_manifest_path']):
        assert Path(name).name == name
        copied.append(put(product / name, (original_manifest.parent / name).read_bytes()))
    resources = set(manifest['source_sha256'])
    support = json.loads((support_path / 'SUPPORT-RESULT.json').read_bytes())
    assert support['passed']
    support_manifests = {}
    for name in ('frontend', 'shared-linker'):
        row = support['roles'][name]
        manifest_path = Path(row['manifest'])
        raw = manifest_path.read_bytes()
        assert pin(raw) == row['manifest_pin']
        value = json.loads(raw)
        image = Path(row['image']).read_bytes()
        assert pin(image) == row['image_pin']
        assert value['image_sha256'] == sha256(image).hexdigest()
        target = product / 'support' / (name + '-manifest.json')
        copied.append(put(target, raw))
        copied.append(put(target.parent / value['image_path'], image))
        support_manifests[name] = str(target)
        resources.add(baseline['native_support_sources'][name]['path'])
    inventory_raw = inventory_path.read_bytes()
    inventory = json.loads(inventory_raw)
    inventory_source = 'examples/hia_bootstrap/safe_core_elf_inventory.hepta'
    assert inventory['schema'] == 'hepta.hia.safe-core-elf-inventory-native.v1'
    assert inventory['compiler_sha256'] == baseline['products']['compiler']['sha256']
    assert inventory['source_sha256'] == sha256((source / inventory_source).read_bytes()).hexdigest()
    inventory_image = (inventory_path.parent / inventory['image_path']).read_bytes()
    assert sha256(inventory_image).hexdigest() == inventory['image_sha256']
    inventory_target = product / 'inventory/manifest.json'
    copied.append(put(inventory_target, inventory_raw))
    copied.append(put(inventory_target.parent / inventory['image_path'], inventory_image))
    support_manifests['elf-inventory'] = str(inventory_target)
    resources.add(inventory_source)
    for name in sorted(resources):
        raw = (source / name).read_bytes()
        if name in manifest['source_sha256']:
            assert sha256(raw).hexdigest() == manifest['source_sha256'][name]
        copied.append(put(site / 'hepta/_data' / name, raw))
    compiler = Path(baseline['products']['compiler']['path']).read_bytes()
    assert pin(compiler) == {key: baseline['products']['compiler'][key] for key in ('bytes', 'sha256')}
    copied.append(put(product / 'compiler.image.bin', compiler))
    cases = []
    for row in [baseline['input'], *baseline['refused_inputs']]:
        raw = Path(row['path']).read_bytes()
        assert pin(raw) == {key: row[key] for key in ('bytes', 'sha256')}
        name = row.get('case', 'three_module_nested_chain_roundtrip')
        captured = put(output / 'inputs' / (name + '.json'), raw)
        cases.append({**row, **captured, 'case': name})
    golden = json.loads((support_path.parent / 'pipeline/PIPELINE-RESULT.json').read_bytes())
    config = {
        'scope': 'INSTALLED_COMPONENT_LAYOUT_ONLY; NOT_A_PRODUCTION_WORKER',
        'source_checkout_read_forbidden': str(source), 'output': str(output),
        'site': str(site), 'product': str(product), 'support': support_manifests,
        'manifest_sha256': selected['sha256'], 'compiler': pin(compiler),
        'cases': cases, 'expected_core': baseline['prior_actual_primitive_core'],
        'expected_object': {key: golden['object'][key] for key in ('bytes', 'sha256')},
        'expected_library': {key: golden['shared_library'][key] for key in ('bytes', 'sha256')},
        'captured_files': copied,
        'observer_original_source': 'tools/hia_selfhost_child.py',
        'observer_original_source_pin': pin(observer.read_bytes()),
        'process_owner_original_source': 'tests/hia_typed_native_coordinator_owner.py',
        'process_owner_original_source_pin': pin(owner.read_bytes()),
        'production_product_capsule': False, 'matching_source_cold': False,
        'full_installed_Worker_qualified': False, 'external_MCP_qualified': False,
    }
    copied_driver = output / 'installed_probe.py'
    put(copied_driver, Path(__file__).read_bytes())
    config_path = output / 'CONFIG.json'
    document(config_path, config)
    started = time.monotonic()
    process = subprocess.run([sys.executable, '-I', '-S', '-B', str(copied_driver),
                              '--probe', str(config_path)], cwd=output,
                             env={'PATH': '', 'LANG': 'C'}, capture_output=True, timeout=120)
    put(output / 'probe.stdout', process.stdout)
    put(output / 'probe.stderr', process.stderr)
    terminal = {'returncode': process.returncode, 'elapsed_seconds': time.monotonic() - started,
                'stdout': pin(process.stdout), 'stderr': pin(process.stderr),
                'passed': process.returncode == 0, 'configuration': pin(config_path.read_bytes()),
                'scope': config['scope'], 'full_installed_Worker_qualified': False}
    document(output / 'TERMINAL.json', terminal)
    if process.returncode:
        raise SystemExit(process.returncode)
    assert not process.stderr
    print(json.dumps(terminal, sort_keys=True))


def probe(config_path):
    import ctypes
    import fcntl
    import importlib.util
    import struct

    assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    config = json.loads(config_path.read_bytes())
    output, site, product = (Path(config[name]) for name in ('output', 'site', 'product'))
    assert Path.cwd() == output and not (site / 'pyproject.toml').exists()
    assert not (site / '.git').exists() and not (site / 'tools').exists()
    sys.path.insert(0, str(site))
    assert importlib.util.find_spec('tools') is None
    assert not any(config['source_checkout_read_forbidden'] in name for name in sys.path)
    allowed = {'hepta.' + name for name in BRIDGES}

    class BridgeOnlyImports:
        def find_spec(self, fullname, path=None, target=None):
            if (fullname == 'tools' or fullname.startswith(('tools.', 'tests.'))
                    or (fullname.startswith('hepta.') and fullname not in allowed)):
                raise ImportError('installed component forbids host module: ' + fullname)

    sys.meta_path.insert(0, BridgeOnlyImports())
    forbidden_root = config['source_checkout_read_forbidden'].rstrip('/') + '/'

    def no_checkout_reads(event, arguments):
        if event == 'open' and arguments and isinstance(arguments[0], (str, bytes)):
            path = os.fsdecode(arguments[0])
            if os.path.abspath(path).startswith(forbidden_root):
                raise PermissionError('installed component cannot read the source checkout')

    sys.addaudithook(no_checkout_reads)
    try:
        (Path(config['source_checkout_read_forbidden']) / 'hepta/hia_program_selfhost.py').read_bytes()
    except PermissionError:
        checkout_read_guard_observed = True
    else:
        raise AssertionError('checkout read guard did not refuse the actual source path')
    for name in ('tools', 'hepta.hia_agent_assembly', 'hepta.hia_program_native'):
        try:
            __import__(name)
        except ImportError as error:
            assert 'installed component forbids host module:' in str(error)
        else:
            raise AssertionError('host module import guard did not refuse: ' + name)
    from hepta.hia_typed_native_coordinator import NativeTypedCoordinatorSelection, SOURCE_FILES, _source_path
    from hepta.hia_core_json_frontend_native import installed_frontend
    from hepta.hia_elf_shared_linker_native import NativeSharedLinker, SOURCE, SCHEMA
    from hepta.hia_json_preflight_native import _installed_json_image
    from hepta.elf_shared_abi import inspect_owned_shared_elf
    from hepta.hia_program_selfhost import F_ADD_SEALS, F_GET_SEALS
    from audit_process_owner import run_owned

    for row in config['captured_files']:
        assert pin(Path(row['path']).read_bytes()) == {key: row[key] for key in ('bytes', 'sha256')}
    for name in SOURCE_FILES:
        assert _source_path(name) == site / 'hepta/_data' / name
    manifest_path = product / 'coordinator-manifest.json'
    missing = site / 'hepta/_data/examples/hia_bootstrap/core_chain_workspace.hepta'
    absent = missing.with_suffix('.held')
    missing.rename(absent)
    try:
        try:
            NativeTypedCoordinatorSelection(manifest_path, config['manifest_sha256'])
        except FileNotFoundError:
            missing_source_refused = True
        else:
            raise AssertionError('missing installed source fell back to checkout')
    finally:
        absent.rename(missing)
    selected = NativeTypedCoordinatorSelection(manifest_path, config['manifest_sha256'])
    assert selected.value['new_source_cold_qualified'] is False
    results = []
    for row in config['cases'][1:] + config['cases'][:1]:
        raw = Path(row['path']).read_bytes()
        selected.check()
        stdout, stderr, observed = run_owned(selected.executable, raw, output / row['case'])
        selected.check()
        assert observed['process_owner']['complete'] and observed['process_owner']['observed_echild']
        assert observed['process_owner']['live_children_killed'] == []
        if row['case'] == 'three_module_nested_chain_roundtrip':
            assert observed['returncode'] == 0 and stderr == b''
            assert pin(stdout) == config['expected_core']
            core = stdout
        else:
            assert observed['returncode'] == 2 and stdout == b''
            assert pin(stderr) == row['prior_actual_HIATERR1_stderr']
            magic, stage, status, extent = struct.unpack_from('<8s3Q', stderr)
            assert magic == b'HIATERR1' and stage == 5 and status == 2 and extent == len(stderr) - 32
            assert pin(stderr[32:]) == row['raw_diagnostic']
            assert not (output / 'program.o').exists()
        results.append({'case': row['case'], 'input': pin(raw), 'stdout': pin(stdout),
                        'stderr': pin(stderr), 'process': observed})
    frontend = installed_frontend(config['support']['frontend'])
    rendered = frontend.render(core, output_profile='elf')
    assert 0 < len(rendered) <= 1 << 20
    source_path = output / 'program.hia'
    put(source_path, rendered)
    compiler = product / 'compiler.image.bin'
    assert pin(compiler.read_bytes()) == config['compiler']
    request = {'format': 'flat-x86-64', 'image': str(compiler),
               'image_sha256': config['compiler']['sha256'], 'source': str(source_path),
               'source_sha256': sha256(rendered).hexdigest(), 'capacity': 1 << 20,
               'workspace_size': 1 << 20, 'workspace_fill': 0, 'output': str(output / 'compiler-output.bin')}
    request_path = output / 'compiler-request.json'
    document(request_path, request)
    observer = output / 'compiler_observer.py'
    assert pin(observer.read_bytes()) == config['observer_original_source_pin']
    started = time.monotonic()
    run = subprocess.run([sys.executable, '-I', '-S', '-B', str(observer), str(request_path)],
                         cwd=output, env={'PATH': '', 'LANG': 'C'}, capture_output=True, timeout=20)
    elapsed = time.monotonic() - started
    put(output / 'compiler.stdout', run.stdout)
    put(output / 'compiler.stderr', run.stderr)
    assert run.returncode == 0 and not run.stderr and elapsed < 20
    receipt = json.loads(run.stdout)
    buffer = (output / 'compiler-output.bin').read_bytes()
    size = receipt['core_u32']
    assert receipt['status'] == 'returned' and receipt['abi_status'] == 0
    assert receipt['result_u64'] == size and 0 < size <= 1 << 20
    assert receipt['return_encoding'] == 'zero-extended-u32'
    assert receipt['source_unchanged'] is True and receipt['forbidden_compiler_modules_loaded'] == []
    assert receipt['image_sha256'] == config['compiler']['sha256']
    assert receipt['source_sha256'] == sha256(rendered).hexdigest()
    assert len(buffer) == 1 << 20 and receipt['output_sha256'] == sha256(buffer).hexdigest()
    assert receipt['limits'] == {'cpu_seconds': 10, 'address_bytes': 256 << 20,
        'core_dumpable': False, 'stack_bytes': 8 << 20, 'output_capacity': 1 << 20,
        'workspace_bytes': 1 << 20}
    object_bytes = buffer[:size]
    assert pin(object_bytes) == config['expected_object']
    put(output / 'program.o', object_bytes)
    linker = _installed_json_image(config['support']['shared-linker'], SOURCE, SCHEMA, NativeSharedLinker)
    identity = linker.identity()
    linked = linker.link(object_bytes)
    assert linker.identity() == identity and pin(linked) == config['expected_library']
    put(output / 'program.so', linked, 0o500)
    from hepta.hia_safe_core_elf_inventory_native import (
        SELECTOR as INVENTORY_SELECTOR, NativeSafeCoreElfInventory, selected_safe_core_elf_inventory)
    os.environ[INVENTORY_SELECTOR] = config['support']['elf-inventory']
    native_inventory = selected_safe_core_elf_inventory()
    assert type(native_inventory) is NativeSafeCoreElfInventory
    elf = inspect_owned_shared_elf(linked, ('main',))
    assert elf['dynamic_exports'] == ['main'] and elf['unresolved_imports'] == ['calloc', 'free']
    descriptor = os.memfd_create('hia-installed-component-main42', os.MFD_ALLOW_SEALING)
    try:
        remaining = memoryview(linked)
        while remaining:
            count = os.write(descriptor, remaining)
            assert count > 0
            remaining = remaining[count:]
        fcntl.fcntl(descriptor, F_ADD_SEALS, 15)
        assert fcntl.fcntl(descriptor, F_GET_SEALS) & 15 == 15
        library = ctypes.CDLL('/proc/self/fd/' + str(descriptor), mode=os.RTLD_LOCAL | os.RTLD_NOW)
        function = library.main
        function.argtypes, function.restype = [ctypes.c_uint64], ctypes.c_uint64
        actual = int(function(ctypes.c_uint64(42)))
        assert actual == 42 and os.pread(descriptor, len(linked) + 1, 0) == linked
    finally:
        os.close(descriptor)
    selected.check()
    assert pin(compiler.read_bytes()) == config['compiler']
    modules = {name: str(Path(module.__file__).resolve()) for name, module in sys.modules.items()
               if name.startswith('hepta.') and getattr(module, '__file__', None)}
    assert set(modules) <= allowed and all(path.startswith(str(site) + '/') for path in modules.values())
    assert not any(name == 'tools' or name.startswith('tools.') for name in sys.modules)
    report = {'passed': True, 'scope': config['scope'], 'actual_main42': actual,
              'cases': results, 'native_compiler_receipt': receipt, 'compile_wall_seconds': elapsed,
              'primitive_core': pin(core), 'object': pin(object_bytes), 'library': pin(linked),
              'shared_elf': elf, 'loaded_bridge_modules': modules,
              'source_checkout_reads_forbidden': True, 'checkout_read_guard_observed': checkout_read_guard_observed,
              'host_import_guard_observed': True, 'checkout_on_import_path': False,
              'tools_package_available': False, 'host_HIA_parser_verifier_emitter_allowed': False,
              'native_ELF_inventory_selected': True, 'ELF_inventory_image_sha256': native_inventory.image_sha256,
              'missing_installed_source_refused_without_checkout_fallback': missing_source_refused,
              'matching_source_cold': False, 'production_product_capsule': False,
              'full_installed_Worker_qualified': False, 'external_MCP_qualified': False,
              'TCB': ['Python byte/source/process bridges', 'unchanged standalone byte observer',
                      'Linux loader/syscalls', 'ctypes', 'dynamic loader and calloc/free']}
    document(output / 'RESULT.json', report)
    print(json.dumps({'passed': True, 'actual_main42': actual, 'scope': config['scope']}, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--support', type=Path)
    parser.add_argument('--inventory-manifest', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--probe', type=Path)
    args = parser.parse_args()
    if args.probe is not None:
        probe(args.probe)
    else:
        assert all(value is not None for value in (args.source, args.baseline, args.support, args.inventory_manifest, args.output))
        prepare(args.source, args.baseline, args.support, args.inventory_manifest, args.output)


if __name__ == '__main__':
    main()
