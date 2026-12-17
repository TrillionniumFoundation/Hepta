"""Execute the real linked f121 closure on owned, disjoint test buffers.

The existing RX loader, process owner and owned mutable fixture allocation are
reused. All comparison inputs are bytes; callers never supply a pointer or slot.
This finite experiment is not whole-compiler selfhosting or a general verifier.
"""
from __future__ import annotations

import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import struct
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workspace import HERE, REPO
sys.path.insert(0, str(REPO))
from native_transport import unpack_linked, public_entry_symbol, MEMORY_AUTHORITY
from closure_fixture import closure, reference_run
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_native_helpers import _read, _decode, native_helpers_scope_active
from tools.hia_selfhost_names import name_hash
from run_native_transport_experiment import MODULES, SOURCE_FILES, write_json, digest


def fixture(functions, exports, *, enabled=1, discovering=0, error=0, force_hash_collision=False):
    source = bytearray()
    work = bytearray(1 << 20)
    def word(at, value):
        struct.pack_into('<Q', work, at, value)
    def identifier(name):
        at = len(source)
        raw = name.encode('ascii')
        source.extend(raw + b' ')
        return at, len(raw), name_hash(name)
    word(640, enabled)
    word(432, discovering)
    word(648, len(exports))
    word(64, len(functions))
    word(40, error)
    word(24, 0x12345678)
    for index, (name, params, result, count) in enumerate(functions):
        at, size, code = identifier(name)
        base = 4096 + index * 320
        for location, value in ((base + 240, at), (base + 248, size), (base + 256, code),
                                (base + 24, len(params)), (base + 32, result), (base + 184, count)):
            word(location, value)
        for pos, typ in enumerate(params):
            word(base + 48 + pos * 8, typ)
    for index, name in enumerate(exports):
        at, size, code = identifier(name)
        base = 1010448 + index * 48
        for location, value in ((base, at), (base + 8, size), (base + 16, code)):
            word(location, value)
    if force_hash_collision:
        # Deliberately exercise the exact-byte check after an equal hash filter.
        # This is a private-state robustness input, not a parser-produced claim.
        word(4096 + 256, name_hash(exports[0]))
    return bytes(source), bytes(work)


def cases():
    scalar = (1, 2, 3, 4, 5, 10, 11, 12, 13, 14, 15)
    rows = []
    def add(name, functions, exports, expected_error=0, **options):
        source, workspace = fixture(functions, exports, **options)
        rows.append((name, source, workspace, expected_error))
    add('exports_disabled', [], ['absent'], enabled=0)
    add('discovery_mode', [], ['absent'], discovering=1)
    add('empty_exports', [], [])
    add('zero_parameters_unit_result', [('unit_result', (), 16, 1)], ['unit_result'])
    add('zero_results', [('no_result', (1, 5), 0, 0)], ['no_result'])
    for code in scalar:
        add('scalar_type_' + str(code), [('typed', (code,), code, 1)], ['typed'])
    add('sixteen_scalar_parameters', [('wide', (scalar * 2)[:16], 1, 1)], ['wide'])
    for code in (0, 6, 7, 8, 9, 17):
        add('refuse_result_type_' + str(code), [('wrong_result', (), code, 1)], ['wrong_result'], 68)
    add('refuse_multiple_results', [('many_results', (), 1, 2)], ['many_results'], 68)
    for code in (0, 6, 7, 8, 9, 16, 17):
        add('refuse_parameter_type_' + str(code), [('wrong_parameter', (1, code), 1, 1)], ['wrong_parameter'], 68)
    add('missing_symbol', [('defined', (), 1, 1)], ['absent'], 68)
    add('different_length_symbol', [('prefix', (), 1, 1)], ['prefix_extra'], 68)
    add('same_hash_different_bytes', [('wrong', (), 1, 1), ('right', (5,), 5, 1)],
        ['right'], force_hash_collision=True)
    add('reverse_exports_and_long_names', [('x' * 128, (1, 5), 1, 1),
                                        ('y' * 128, (4,), 4, 1), ('short', (), 16, 1)],
        ['short', 'y' * 128, 'x' * 128])
    add('visible_prefix_on_later_error', [('valid', (1,), 1, 1), ('invalid', (7,), 1, 1)],
        ['valid', 'invalid'], 68)
    add('preserve_existing_error', [('wrong', (7,), 1, 1)], ['wrong'], 37, error=37)
    return rows


def source_pins():
    names = (*SOURCE_FILES, 'experiments/hia_compiler_modules_v4/run_linked_closure_experiment.py',
             'tests/hia_borrowed_cfg_owned_adapter.py', 'tools/hia_selfhost_names.py',
             'hepta/hia_program_runtime.py')
    return {str(REPO / name): digest((REPO / name).read_bytes()) for name in names}


def child(request_path, expected_sha):
    if sys.flags.isolated != 1 or not sys.dont_write_bytecode or native_helpers_scope_active():
        raise ValueError('isolated explicit linked-closure child required')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    request = _read(request_path, 65536)
    if digest(request.raw) != expected_sha:
        raise ValueError('linked-closure request SHA differs')
    value = _decode(request.raw)
    if (type(value) is not dict or set(value) != {'schema', 'source_pins', 'build_sha256',
                                               'cases', 'memory_authority'}
            or value['schema'] != 'hepta.audit.compiler-linked-closure-request.v4'
            or value['source_pins'] != source_pins()
            or value['memory_authority'] != MEMORY_AUTHORITY):
        raise ValueError('linked-closure request contract differs')
    folder = request_path.parent
    build_folder = HERE / 'native-transport-experiment'
    build = _read(build_folder / 'native-result.json', 65536)
    if digest(build.raw) != value['build_sha256']:
        raise ValueError('actual native transport record differs')
    record = _decode(build.raw)
    if (record.get('status') != 'SCRATCH_NATIVE_FRONTEND_OBJECT_LINKER_AGREEMENT_PASS'
            or record.get('linked_entry_executed') is not False
            or record.get('production_activated') is not False
            or record.get('retained_inputs_unchanged') is not True):
        raise ValueError('the actual complete transport record is required')
    objects = tuple(_read(build_folder / (name + '.native.o'), 1 << 20) for name in MODULES)
    if any(digest(item.raw) != row['object_sha256'] for item, row in zip(objects, record['modules'], strict=True)):
        raise ValueError('actual native object bytes differ')
    payload = _read(build_folder / 'f121.native.linked', 8 << 20)
    image, descriptor, abi = unpack_linked(payload.raw, tuple(obj.raw for obj in objects), public_entry_symbol('f121'))
    if abi != record['entry'] or digest(payload.raw) != record['linked_payload_sha256']:
        raise ValueError('actual native entry and link record differ')
    checked, _workspace, provenance = closure()
    if provenance != record['closure']:
        raise ValueError('actual compiler source closure differs')
    definitions = {fn['name']: fn for fn in checked.as_dict()['functions']}
    fn = definitions['f121']
    if (abi['parameters'] != [param['type'] for param in fn['params']]
            or abi['returns'] != fn['returns'] or set(abi['effects']) != set(fn['effects'])):
        raise ValueError('entry descriptor differs from actual Core signature')
    snapshots = [(_read(Path(path), 2 << 20), 2 << 20) for path in value['source_pins']]
    snapshots += [(build, 65536), (payload, 8 << 20), *((obj, 1 << 20) for obj in objects)]
    from tests.hia_borrowed_cfg_owned_adapter import OwnedMutableRegion
    loaded = NativeHiaJsonImage(image, abi['image_sha256'])
    address = ctypes.cast(loaded._entry, ctypes.c_void_p).value
    if not address or ctypes.string_at(address, len(image)) != image:
        raise ValueError('linked RX mapping differs before entry')
    invoke = ctypes.CFUNCTYPE(ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p)(address + abi['callable_offset'])
    rows = []
    actual_cases = cases()
    if len(actual_cases) != len(value['cases']):
        raise ValueError('linked closure case count differs')
    for (name, source_raw, work_raw, expected_error), expectation in zip(actual_cases, value['cases'], strict=True):
        if (expectation['name'] != name or expectation['source_sha256'] != digest(source_raw)
                or expectation['workspace_before_sha256'] != digest(work_raw)):
            raise ValueError('exact linked closure input differs')
        source = ctypes.create_string_buffer(b'\x73' * 16 + source_raw + b'\x37' * 16,
                                            len(source_raw) + 32)
        source_pointer = ctypes.addressof(source) + 16
        source_before = source.raw
        storage_name = 'owned-cfg-compiler-' + name + '.bin'
        with OwnedMutableRegion(folder, storage_name, work_raw) as owned:
            if not (source_pointer + len(source_raw) <= owned.pointer
                    or owned.pointer + len(work_raw) <= source_pointer):
                raise ValueError('readbuf and mutable workspace must be disjoint')
            slots = ctypes.create_string_buffer(32)
            result = ctypes.create_string_buffer(b'\x93' * 8 + b'\xa5' * 8 + b'\x39' * 8, 24)
            struct.pack_into('<4Q', slots, 0, source_pointer, len(source_raw), owned.pointer, len(work_raw))
            before_slots = slots.raw
            status = invoke(ctypes.addressof(slots), ctypes.addressof(result) + 8)
            actual = struct.unpack_from('<Q', result.raw, 8)[0]
            after = owned.bytes()
            if (status != 0 or source.raw != source_before or slots.raw != before_slots
                    or after[:16] != b'\xa7' * 16 or after[-16:] != b'\x7a' * 16
                    or result.raw[:8] != b'\x93' * 8 or result.raw[16:] != b'\x39' * 8
                    or ctypes.string_at(address, len(image)) != image):
                raise AssertionError('linked compiler status, source, slots, guards or RX bytes differ: ' + name)
            observed_error = struct.unpack_from('<Q', after, 16 + 40)[0]
            if (actual != expectation['result_u64'] or observed_error != expected_error
                    or digest(after[16:-16]) != expectation['workspace_after_sha256']):
                raise AssertionError('linked compiler result/complete workspace differs from Core: ' + name)
            owned.flush()
            rows.append({'name': name, 'native_result_u64': actual, 'error_word': observed_error,
                         'workspace_after_sha256': digest(after[16:-16]), 'storage_name': storage_name,
                         'storage_identity': owned.identity, 'source_unchanged': True,
                         'slots_unchanged': True, 'guards_unchanged': True,
                         'complete_workspace_equals_reference': True})
    for snapshot, maximum in snapshots:
        if _read(snapshot.path, maximum) != snapshot:
            raise ValueError('linked closure retained inputs changed')
    if _read(request_path, 65536) != request:
        raise ValueError('linked closure request changed')
    report = {'schema': 'hepta.audit.compiler-linked-closure.v4',
              'status': 'SCRATCH_LINKED_F121_BEHAVIOR_AGREEMENT_PASS', 'cases': rows,
              'native_calls': len(rows), 'entry': abi, 'build_sha256': value['build_sha256'],
              'source_pins': value['source_pins'], 'memory_authority': MEMORY_AUTHORITY,
              'all_input_refinement_proved': False, 'whole_compiler_modular_selfhosting': False,
              'production_activated': False, 'full_cold_qualification_passed': False,
              'os_entry_called': False, 'linked_entry_executed': True,
              'readbuf_and_mutbuf_disjoint': True, 'retained_inputs_unchanged': True,
              'ordinary_RX_loader_reused': True, 'ordinary_owned_mutable_region_reused': True}
    write_json(folder / 'native-result.json', report)
    print(json.dumps({'status': report['status'], 'cases': len(rows)}, sort_keys=True), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--child', type=Path)
    parser.add_argument('--request-sha256')
    args = parser.parse_args()
    if args.child is not None:
        child(args.child, args.request_sha256)
        return
    folder = HERE / 'linked-closure-experiment'
    folder.mkdir(mode=0o700)
    checked, _workspace, _provenance = closure()
    expectations = []
    for name, source, work, expected_error in cases():
        status, roots = reference_run(checked, [source, work], function='f121', max_steps=1_000_000)
        if (status['status'] != 'returned' or roots[0] != source
                or struct.unpack_from('<Q', roots[1], 40)[0] != expected_error):
            raise AssertionError('independent actual Core fixture mismatch: ' + name)
        row = {'name': name, 'source_sha256': digest(source), 'workspace_before_sha256': digest(work),
               'workspace_after_sha256': digest(roots[1]), 'result_u64': status['values'][0],
               'expected_error_word': expected_error, 'reference': status}
        expectations.append(row)
        (folder / (name + '.source.bin')).write_bytes(source)
        (folder / (name + '.before.bin')).write_bytes(work)
        (folder / (name + '.reference-after.bin')).write_bytes(roots[1])
    request = {'schema': 'hepta.audit.compiler-linked-closure-request.v4',
               'source_pins': source_pins(), 'cases': expectations, 'memory_authority': MEMORY_AUTHORITY,
               'build_sha256': digest((HERE / 'native-transport-experiment/native-result.json').read_bytes())}
    request_path = folder / 'request.json'
    request_sha = write_json(request_path, request)
    from tools.hia_selfhost_process_owner import run_owned
    started = time.monotonic()
    owned = run_owned([sys.executable, '-I', '-B', str(Path(__file__).resolve()),
                       '--child', str(request_path), '--request-sha256', request_sha],
                      cwd=folder, env={'PATH': os.defpath, 'PYTHONDONTWRITEBYTECODE': '1',
                                       'HIA_COMPILER_MODULE_V4_OUTPUT': str(HERE)},
                      stdout_path=folder / 'child.stdout.raw', stderr_path=folder / 'child.stderr.raw',
                      receipt_path=folder / 'owner.json', qualification_seconds=20)
    passed = (owned['exit_observed_before_deadline'] and not owned['timed_out']
              and owned['cleanup']['complete'] and owned['cleanup']['observed_echild']
              and owned.get('returncode') == 0)
    # The parent opens actual shared writes only after complete ECHILD cleanup.
    if passed:
        result = _decode((folder / 'native-result.json').read_bytes())
        for actual, expected in zip(result['cases'], expectations, strict=True):
            observed = (folder / actual['storage_name']).read_bytes()
            if (observed[:16] != b'\xa7' * 16 or observed[-16:] != b'\x7a' * 16
                    or digest(observed[16:-16]) != expected['workspace_after_sha256']):
                raise AssertionError('parent observed complete workspace differs after owned cleanup')
    write_json(folder / 'experiment.json', {'schema': 'hepta.audit.compiler-linked-closure-owner.v4',
               'status': 'PASS' if passed else 'FAILED', 'owner': owned,
               'seconds': time.monotonic() - started, 'request_sha256': request_sha,
               'parent_observation_after_complete_cleanup': passed,
               'production_activated': False, 'full_cold_qualification_passed': False})
    print((folder / 'child.stdout.raw').read_text(), end='')
    if not passed:
        print((folder / 'child.stderr.raw').read_text(), file=sys.stderr, end='')
        raise SystemExit('linked closure owned execution did not complete cleanly')


if __name__ == '__main__':
    main()
