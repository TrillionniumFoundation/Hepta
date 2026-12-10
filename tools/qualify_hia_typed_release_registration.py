"""Exercise registered capture and import plans in the actual native roles.

No proposed syscall is executed. The compiled policy receives synthetic
descriptor numbers. This bounded component does not grant cold, full release,
installation, or Worker qualification.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import resource
import struct
import sys
import time

from tools.hia_native_release_dependencies import (
    AUTHORITY, COLD_FILES, TABLE, release_dependencies, check_authorities,
)
from tools.qualify_hia_native_release_closure import (
    NativeRole, route_fixture, native_routes, dependency_controls,
)
from tools.qualify_hia_typed_native_manifest import capture

ROOT = Path(__file__).resolve().parents[1]
COLD = 'hia-release-cold-report.json'


def compile_current_roles(compiler, output, compiler_sha256):
    """Compile all four actual policies with the original bounded B3 observer."""
    from tools.qualify_hia_selfhost import compile_stage
    from tools.build_hia_nominal_json import admit_compile_receipt
    compiler, output = Path(compiler).resolve(strict=True), Path(output)
    held = {str(compiler): capture(compiler)}
    if sha256(held[str(compiler)][0]).hexdigest() != compiler_sha256:
        raise ValueError('explicit component compiler pin differs')
    names = ('release_owner', 'release_dag', 'native_wheel_owner', 'native_wheel_dag')
    for name in names:
        path = ROOT / 'examples/hia_bootstrap' / (name + '.hepta')
        held[str(path)] = capture(path)
    output.mkdir(mode=0o700, exist_ok=False)
    report = {'schema': 'hepta.hia.typed-release-role-compilation.v1', 'status': 'RUNNING',
              'compiler_sha256': compiler_sha256, 'compiled': [], 'terminal_errors': [],
              'matching_source_cold_qualified': False, 'whole_release_passed': False}
    try:
        for name in names:
            source_name = 'examples/hia_bootstrap/' + name + '.hepta'
            source = held[str(ROOT / source_name)][0]
            image, receipt = compile_stage(output, name, compiler, source)
            raw, stamp = capture(image)
            admit_compile_receipt(receipt, compiler_bytes=held[str(compiler)][0],
                                  source_bytes=source, image_bytes=raw)
            held[str(image)] = raw, stamp
            report['compiled'].append({'source': {'module': name, 'path': source_name,
                'sha256': sha256(source).hexdigest(), 'bytes': len(source)}, 'receipt': receipt})
        report['status'] = 'PASS'
    except BaseException as error:
        report['status'], report['exception'] = 'FAIL', repr(error)
        raise
    finally:
        for path, original in held.items():
            try:
                if capture(path) != original:
                    raise ValueError('captured source or native image changed')
            except BaseException as error:
                report['terminal_errors'].append({'path': path, 'error': repr(error)})
        if report['terminal_errors']:
            report['status'] = 'FAIL'
        (output / 'RESULT.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    if report['status'] != 'PASS':
        raise ValueError('native role compilation did not retain all actual inputs')
    return output


def import_controls(owner_raw, dag_raw, recipes, profile):
    owner, dag = NativeRole(owner_raw), NativeRole(dag_raw)
    names = [row['name'] for row in recipes]
    pins = {row['name']: bytes.fromhex(row['sha256']) for row in recipes}
    cases = []
    try:
        specs = (
            ('cold', COLD, 43, 12345, 0, False, (43, 12345)),
            ('cold-capability-precedes-product-name', COLD, 43, 12345, 0, True, (43, 12345)),
            ('compiler-preserved', 'selfhost.image.bin', 43, 12345, 0, False, (41, 681)),
            ('trailing-name-refused', COLD + '.extra', 43, 12345, 0, False, None),
            ('invalid-descriptor-refused', COLD, 2, 12345, 0, False, None),
            ('oversize-view-refused', COLD, 43, 67108865, 0, False, None),
            ('unexpected-argument-refused', COLD, 43, 12345, 1, False, None),
        )
        for name, product, descriptor, size, argc, shadow, expected in specs:
            wire, output, workspace = route_fixture(owner, names, pins)
            wire = bytearray(wire)
            struct.pack_into('<2Q', wire, 72, 41, descriptor)
            struct.pack_into('<2Q', workspace, 3024, 681, size)
            payload = product.encode('ascii')
            node = struct.pack('<4Q', 11, 1, argc, len(payload))
            node += bytes(argc * 8) + payload
            recipe = struct.pack('<8s2Q', b'HIASTD01', 1, 0) + node
            workspace[2097152:2097152 + len(recipe)] = recipe
            struct.pack_into('<Q', workspace, 0, 5003)
            struct.pack_into('<Q', workspace, 1500008, len(recipe))
            struct.pack_into('<Q', workspace, 1500016, 1)
            struct.pack_into('<Q', workspace, 1500032, 2097176)
            if shadow:
                struct.pack_into('<Q', workspace, 1599904, 1)
                struct.pack_into('<3Q', workspace, 1600000, 99, 777, len(payload))
                workspace[1600032:1600032 + len(payload)] = payload
            status = dag.call(bytes(wire), output, workspace)
            view = struct.unpack_from('<8Q', workspace, 1048576 + 64)
            plan = struct.unpack_from('<16Q', output)
            if expected is None:
                passed = status == 1 and plan[:2] == (60, 65) and view == (0,) * 8
            else:
                passed = status == 4 and view == (expected[0], 0, expected[1], 0, 0, 0, 0, 0)
            row = {'case': profile + ':' + name, 'passed': passed,
                'input': {'request_hex': bytes(wire).hex(), 'recipe_hex': recipe.hex(),
                          'compiler_size': 681, 'cold_size': size, 'shadow_product': shadow},
                'native_status': status, 'native_plan': plan, 'native_view': view,
                'expected_view': expected, 'syscalls_executed': False}
            cases.append(row)
            if not passed:
                raise AssertionError(row)
        return cases
    finally:
        owner.close()
        dag.close()


def qualify(images, output, compiler_sha256):
    images, output = Path(images).resolve(strict=True), Path(output)
    output.mkdir(mode=0o700, exist_ok=False)
    held = {}

    def hold(path):
        path = Path(path).resolve(strict=True)
        value = capture(path)
        if str(path) in held and held[str(path)] != value:
            raise ValueError('input changed between captures')
        held[str(path)] = value
        return value[0]

    report = {'schema': 'hepta.hia.typed-release-registration-controls.v1',
        'status': 'RUNNING', 'cases': [], 'terminal_errors': [],
        'compiler_sha256': compiler_sha256, 'syscalls_executed': False,
        'whole_release_passed': False, 'matching_cold_qualified': False,
        'installed_Worker_qualified': False}
    start = time.monotonic()
    try:
        compiled = json.loads(hold(images / 'RESULT.json'))
        assert compiled['status'] == 'PASS' and not compiled['terminal_errors']
        assert compiled['compiler_sha256'] == compiler_sha256
        actual = {}
        for row in compiled['compiled']:
            role, receipt = row['source']['module'], row['receipt']
            source = hold(ROOT / row['source']['path'])
            assert sha256(source).hexdigest() == row['source']['sha256']
            raw = hold(images / (role + '.image.bin'))
            assert len(raw) == receipt['produced_bytes'] and sha256(raw).hexdigest() == receipt['produced_sha256']
            actual[role] = raw
        assert set(actual) == {'release_owner', 'release_dag', 'native_wheel_owner', 'native_wheel_dag'}
        dependency = release_dependencies(ROOT)
        report.update(check_authorities(ROOT, dependency['required_sources']))
        for name in (AUTHORITY, COLD_FILES, TABLE, *(row['path'] for row in dependency['recipes'])):
            hold(ROOT / name)
        for module in tuple(sys.modules.values()):
            name = getattr(module, '__file__', None)
            if name and Path(name).resolve().is_relative_to(ROOT) and Path(name).suffix == '.py':
                hold(Path(name))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
        resource.setrlimit(resource.RLIMIT_AS, (268435456, 268435456))
        report['cases'].extend(native_routes(actual['release_owner'], actual['release_dag'], dependency['recipes']))
        report['cases'].extend(dependency_controls(ROOT, dependency))
        for profile in ('release', 'native_wheel'):
            report['cases'].extend(import_controls(actual[profile + '_owner'], actual[profile + '_dag'], dependency['recipes'], profile))
        assert len({row['case'] for row in report['cases']}) == len(report['cases'])
        assert all(row['passed'] for row in report['cases']) and time.monotonic() - start < 20
        report['status'] = 'PASS'
    except BaseException as exc:
        report['status'] = 'FAIL'
        report['exception'] = repr(exc)
    finally:
        for path, value in held.items():
            try:
                if capture(path) != value:
                    report['terminal_errors'].append(path)
            except BaseException as exc:
                report['terminal_errors'].append(path + ': ' + repr(exc))
        if report['terminal_errors']:
            report['status'] = 'FAIL'
        report['inputs'] = {name: {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
                                 'physical': identity} for name, (raw, identity) in held.items()}
        report['elapsed_seconds'] = time.monotonic() - start
        (output / 'RESULT.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
    if report['status'] != 'PASS':
        raise AssertionError(report.get('exception', report['terminal_errors']))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    selected = parser.add_mutually_exclusive_group(required=True)
    selected.add_argument('--images', type=Path)
    selected.add_argument('--compiler', type=Path,
                          help='compile four current native roles with the unchanged B3 limits')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--compiler-sha256', required=True)
    args = parser.parse_args()
    images = args.images
    if args.compiler is not None:
        images = compile_current_roles(args.compiler,
            args.output.with_name(args.output.name + '-images'), args.compiler_sha256)
    report = qualify(images, args.output, args.compiler_sha256)
    print(json.dumps({'status': report['status'], 'cases': len(report['cases']),
                      'elapsed_seconds': report['elapsed_seconds'], 'whole_release_passed': False}))


if __name__ == '__main__':
    main()
