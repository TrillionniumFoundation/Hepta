"""Native formatter controls, using an explicitly pinned component compiler.

The original disposable child supplies the unchanged 20-second wall, 10-second
CPU and 256-MiB address limits. The oracle constructs the public JSON structure
independently of the writer's emission template. These synthetic metadata
controls grant no cold, installed, Worker or whole-language qualification.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import stat
import struct
import sys
import time

from hepta.hia_nominal_program_native import SOURCE_FILES as NOMINAL_SOURCES
from hepta.hia_typed_native_coordinator import ROLES, ROLE_SOURCES
from tools.generate_hia_typed_native_coordinator_manifest import PRODUCT_SOURCES, SOURCE
from tools.qualify_hia_selfhost import compile_stage, invoke

ROOT = Path(__file__).resolve().parents[1]


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'),
                       ensure_ascii=False, allow_nan=False) + '\n').encode()


def capture(path):
    path = Path(path)
    identity = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid,
        s.st_gid, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError('regular single-link input required')
    raw = path.read_bytes()
    if identity(before) != identity(path.lstat()) or len(raw) != before.st_size:
        raise ValueError('input changed while captured')
    return raw, identity(before)


def fixture(widths, nominal_size):
    digest = lambda label: sha256(('typed-manifest-control:' + label).encode()).digest()
    sources = {name: digest(name) for name in PRODUCT_SOURCES}
    compiler, cold, actual, nominal_hash, packer = map(digest,
        ('compiler', 'cold', 'coordinator', 'nominal', 'packer'))
    images = [digest('image:' + role) for role, _, _ in ROLES]
    offset, roles = 4382, {}
    for i, (role, _, schema) in enumerate(ROLES):
        roles[role] = {'schema': schema, 'source_path': ROLE_SOURCES[role],
            'source_sha256': sources[ROLE_SOURCES[role]].hex(),
            'image_bytes': widths[i], 'image_sha256': images[i].hex(), 'offset': offset}
        offset += widths[i]
    nominal = {'schema': 'hepta.hia.nominal-program-selection.v1',
        'profile': 'hepta.hia.nominal.complete-linux-x86_64.v1',
        'executable_path': 'hia-nominal-constructor', 'executable_bytes': nominal_size,
        'executable_sha256': nominal_hash.hex(), 'compiler_sha256': compiler.hex(),
        'cold_report_sha256': cold.hex(),
        'source_sha256': {name: sources[name].hex() for name in NOMINAL_SOURCES}}
    authority, contract = (sources[name] for name in
        ('docs/HIA_NATIVE_SOURCE_AUTHORITY.json', 'docs/HIA_SELFHOST_CORE_SUPPORT.json'))
    product = {'schema': 'hepta.hia.typed-native-coordinator-product.v1',
        'profile': 'hepta.hia.typed-native-coordinator.workspace-v6.linux-x86_64.v1',
        'workspace_schema': 'hepta.hia.core-workspace.v6', 'nominal_profile': 4,
        'compiler_sha256': compiler.hex(), 'cold_report_sha256': cold.hex(),
        'source_authority_sha256': authority.hex(), 'source_contract_sha256': contract.hex(),
        'executable_path': 'hia-typed-workspace', 'executable_bytes': offset + nominal_size,
        'executable_sha256': actual.hex(), 'packer_image_sha256': packer.hex(),
        'nominal_manifest_path': 'hia-typed-workspace-nominal.json',
        'nominal_manifest_sha256': sha256(canonical(nominal)).hexdigest(), 'roles': roles,
        'source_sha256': {name: raw.hex() for name, raw in sources.items()}}

    def wire(mode):
        raw = struct.pack('<8s5Q', b'HIATCM01', 1, mode, 6, 38, 4382)
        raw += compiler + cold + authority + contract
        raw += struct.pack('<Q', offset + nominal_size) + actual
        raw += struct.pack('<Q', nominal_size) + nominal_hash + packer
        raw += bytes(32) if mode == 1 else sha256(canonical(nominal)).digest()
        raw += b''.join(struct.pack('<Q', n) + h for n, h in zip(widths, images, strict=True))
        raw += b''.join(sources[name] for name in sorted(sources))
        assert len(raw) == 1776
        return raw
    return nominal, product, wire


def qualify(output, compiler, compiler_sha256):
    output, compiler = Path(output), Path(compiler)
    if output.exists():
        raise ValueError('new output directory required')
    held = {str(compiler): capture(compiler), str(ROOT / SOURCE): capture(ROOT / SOURCE)}
    if sha256(held[str(compiler)][0]).hexdigest() != compiler_sha256:
        raise ValueError('explicit component compiler pin differs')
    for module in tuple(sys.modules.values()):
        name = getattr(module, '__file__', None)
        if name and Path(name).resolve().is_relative_to(ROOT) and Path(name).suffix == '.py':
            held[str(Path(name).resolve())] = capture(Path(name).resolve())
    output.mkdir(mode=0o700)
    start, failure = time.monotonic(), None
    report = {'schema': 'hepta.hia.typed-native-manifest-functional-controls.v1',
        'status': 'RUNNING', 'synthetic_metadata_only': True, 'cases': [],
        'compiler_sha256': compiler_sha256, 'source_sha256': sha256(held[str(ROOT / SOURCE)][0]).hexdigest(),
        'matching_source_cold_qualified': False, 'production_activated': False, 'terminal_errors': []}
    try:
        image, receipt = compile_stage(output, 'manifest-compile', compiler, held[str(ROOT / SOURCE)][0])
        report['compile_receipt'] = receipt
        held[str(image)] = capture(image)
        image_sha = sha256(held[str(image)][0]).hexdigest()

        def call(name, raw, expected=None, status=None, capacity=32768, workspace=16384):
            assert time.monotonic() - start < 600
            receipt, buffer = invoke(output, name, image, raw, capacity=capacity, workspace_size=workspace)
            row = {'name': name, 'receipt': receipt, 'passed': False}
            report['cases'].append(row)
            assert receipt['status'] == 'returned' and receipt['abi_status'] == 0
            assert receipt['source_unchanged'] and receipt['forbidden_compiler_modules_loaded'] == []
            assert receipt['image_sha256'] == image_sha and receipt['input_sha256'] == sha256(raw).hexdigest()
            assert receipt['input_bytes'] == len(raw) and receipt['result_u64'] == receipt['core_u32']
            assert len(buffer) == capacity and sha256(buffer).hexdigest() == receipt['output_sha256']
            assert 0 <= receipt['wall_elapsed_ns'] < 20_000_000_000
            assert receipt['limits'] == {'address_bytes': 268435456, 'core_dumpable': False,
                'cpu_seconds': 10, 'output_capacity': capacity, 'stack_bytes': 8388608, 'workspace_bytes': workspace}
            if expected is not None:
                wanted = canonical(expected)
                assert receipt['core_u32'] == len(wanted) and buffer[:len(wanted)] == wanted
                assert json.loads(buffer[:len(wanted)]) == expected
                row.update(output_bytes=len(wanted), output_sha256=sha256(wanted).hexdigest())
            else:
                assert receipt['core_u32'] == status and buffer == bytes([0xa5]) * capacity
            row['passed'] = True

        for name, sizes, n in (('minimum', (1,) * 6, 177),
            ('distinct', (1, 7, 29, 257, 4097, 65539), 183),
            ('decimal-boundaries', (9, 10, 99, 100, 999, 1000), 10000),
            ('original-maximum', (1 << 20,) * 6, 8 << 20)):
            nominal, product, wire = fixture(sizes, n)
            call(name + '-nominal', wire(1), expected=nominal)
            call(name + '-product', wire(2), expected=product)
        _, _, wire = fixture((1, 7, 29, 257, 4097, 65539), 183)
        good = wire(2)
        for name, at, value in (('bad-magic', 0, 0), ('bad-version', 8, 2), ('bad-mode', 16, 3),
            ('missing-role', 24, 5), ('missing-source', 32, 37), ('bad-prefix', 40, 4383),
            ('bad-total', 176, 0), ('short-nominal', 216, 176), ('oversize-nominal', 216, 8388609),
            ('empty-role', 320, 0), ('oversize-role', 320, 1048577)):
            bad = bytearray(good); struct.pack_into('<Q', bad, at, value)
            call(name, bytes(bad), status=0xffffffff)
        for name, at in (('authority-alias-mismatch', 112), ('contract-alias-mismatch', 144)):
            bad = bytearray(good); bad[at] ^= 1
            call(name, bytes(bad), status=0xffffffff)
        bad = bytearray(wire(1)); bad[288] = 1
        call('nominal-mode-no-future-manifest-hash', bytes(bad), status=0xffffffff)
        call('truncated-frame', good[:-1], status=0xffffffff)
        call('trailing-frame', good + b'\0', status=0xffffffff)
        call('short-output', good, status=0xfffffffe, capacity=32767)
        call('short-workspace', good, status=0xfffffffe, workspace=0)
        assert len(report['cases']) == 26 and all(row['passed'] for row in report['cases'])
        assert time.monotonic() - start < 600
    except BaseException as error:
        failure = error
        report['failure'] = type(error).__name__ + ': ' + str(error)
    finally:
        for path, before in held.items():
            try:
                if capture(path) != before:
                    raise ValueError('complete bytes or physical identity changed')
            except BaseException as error:
                report['terminal_errors'].append({'path': path, 'error': repr(error)})
        report['input_pins'] = {path: {'bytes': len(row[0]), 'sha256': sha256(row[0]).hexdigest()} for path, row in held.items()}
        report['status'] = 'PASS_COMPONENT_ONLY' if failure is None and not report['terminal_errors'] else 'FAILED'
        report['elapsed_seconds'] = time.monotonic() - start
        (output / 'RESULT.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
    if report['status'] != 'PASS_COMPONENT_ONLY':
        raise RuntimeError('native formatter controls failed; exact result retained') from failure
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--compiler-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = qualify(args.output, args.compiler, args.compiler_sha256)
    print(json.dumps({'status': report['status'], 'native_calls': len(report['cases']),
        'elapsed_seconds': report['elapsed_seconds'], 'result': str(args.output / 'RESULT.json')}, sort_keys=True))


if __name__ == '__main__':
    main()
