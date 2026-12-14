"""Compare current native packets with a complete independent old producer.

Only two complete algorithm roles may differ. The original native runner and
its sealed-execution limits stay intact. This does not qualify a whole release.
"""
from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path
import struct
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_llvm_public_component_layout as layout
from tools import hia_current_ndu_compiler_binding as ndu
from tools import hia_current_release_toolchain_binding as binding
from tools import qualify_hia_current_shared_source_stages as shared

SELF = 'tools/qualify_hia_current_llvm_component_layout.py'


def qualify(builder_path, failed_report_path, output, source_base):
    output = Path(output).absolute()
    layout.require(not output.exists() and not output.is_relative_to(ROOT),
                   'fresh evidence directory outside physical source required')
    output.mkdir(mode=0o700)
    for name in ('calls', 'native-cas', 'products'):
        (output / name).mkdir(mode=0o700)
    report = {'schema': 'hepta.hia.current-llvm-component-layout-native.v1',
              'scope': 'COMPLETE_COMPONENT_PACKET_AND_ORIGINAL_REFUSAL_CONTROLS',
              'passed': False, 'native_calls': [], 'cases': [],
              'budget_seconds': 1830, 'per_native_call_seconds': 120,
              'original_native_runner_changed': False,
              'whole_cold_qualified': False, 'whole_release_qualified': False,
              'whole_program_retirement': False, 'semantic_groups_rerun': False}
    original, namespace = shared.original_namespace(output, time.monotonic(), report)
    read, run, save = (namespace[name] for name in ('read', 'run', 'save'))

    def cas(directory, identity):
        raw = gzip.decompress(read(directory / 'native-cas' / (identity['sha256'] + '.gz')))
        layout.require(layout.pin(raw) == identity, 'complete actual native call bytes differ')
        return raw

    def reject(name, image, wire):
        ordinal = len(report['native_calls'])
        try:
            run(name, image, [], wire)
        except ValueError as error:
            layout.require(str(error) == 'current generation depots: actual native call failed: ' + name,
                           'refusal was not the expected original native return check')
        else:
            raise ValueError('current LLVM layout accepted a refusal control: ' + name)
        row = report['native_calls'][-1]
        layout.require(len(report['native_calls']) == ordinal + 1 and row['ordinal'] == ordinal
                       and row['label'] == name and row['returncode'] == 2
                       and row['stdout'] == row['stderr'] == layout.pin(b''),
                       'complete native refusal result differs')
        report['cases'].append({'name': name, 'native_call': ordinal, 'expected_returncode': 2,
                                'complete_output_empty': True, 'passed': True})

    try:
        state = namespace['source_state']()
        layout.require(state['commit'] == source_base and __debug__ and sys.flags.optimize == 0,
                       'exact committed source and enabled original assertions required')
        shared.current._verify_module(sys.modules[__name__], read(ROOT / SELF))
        selected_source = read(ROOT / layout.SOURCE)
        old_source = layout.predecessor(selected_source)
        relation = layout.load_profile()
        receipt = json.loads(read(ROOT / layout.RECEIPT))
        builder = read(builder_path)
        layout.require(layout.pin(builder) == binding.load_profile(ROOT)['current_builder'],
                       'current actual source builder differs')
        failed_report_path = Path(failed_report_path)
        failed_raw = read(failed_report_path)
        failed = json.loads(failed_raw)
        layout.require(failed['schema'] == 'hepta.hia.current-shared-source-stages.v1'
                       and failed['passed'] is False and len(failed['native_calls']) == 38,
                       'complete observed predecessor refusal trace differs')
        call = failed['native_calls'][-1]
        layout.require(call['label'] == 'llvm_public:discovery:node-1620:run'
                       and call['returncode'] == 2 and call['stdin']['bytes'] == 7619965
                       and call['stdout'] == call['stderr'] == layout.pin(b''),
                       'original native component refusal differs')
        wire = cas(failed_report_path.parent, call['stdin'])
        kit_row = failed['native_calls'][33]
        layout.require(kit_row['label'] == 'llvm_public:discovery:node-1561:kit'
                       and kit_row['returncode'] == 0
                       and kit_row['stdout'] == failed['native_calls'][34]['image'],
                       'actual current filter kit provenance differs')
        kit = cas(failed_report_path.parent, kit_row['stdout'])
        layout.require(wire[:16] == b'HIALCMP1' + struct.pack('<Q', 62), 'complete input framing differs')
        sizes = struct.unpack_from('<62Q', wire, 16)
        parts, at = [], 512
        for size in sizes:
            layout.require(0 < size <= 4194304 and at + size <= len(wire), 'bounded complete leaf differs')
            parts.append(wire[at:at + size])
            at += size
        layout.require(at == len(wire), 'complete original native input extent differs')
        old_modules = {row['path']: row for row in receipt['modules']}
        for index, raw in enumerate(parts):
            path = receipt['algorithm_leaf_paths'][index] if index < 61 else receipt['catalog_resource']
            expected = (relation['changed_leaves'][str(index)]['current'] if index in (5, 6)
                        else old_modules[path]['flat'] if index < 61 else receipt['source_files'][path])
            layout.require(layout.pin(raw) == expected, 'complete native input differs: ' + path)
        report.update(source_before=state, observer=layout.pin(read(ROOT / SELF)),
                      observed_predecessor_refusal=layout.pin(failed_raw), source_relation=layout.PROFILE_PIN,
                      complete_current_leaf_input=layout.pin(wire), source_builder=layout.pin(builder))
        previous_parts = list(parts)
        ndu_profile = ndu.load_profile(ROOT)
        for index in (5, 6):
            path = relation['changed_leaves'][str(index)]['path']
            predecessor = ndu.predecessor(path, read(ROOT / path), profile=ndu_profile)
            previous_parts[index] = run('previous-leaf-' + str(index), builder, ['compile'], predecessor)
            layout.require(layout.pin(previous_parts[index]) == relation['changed_leaves'][str(index)]['previous'],
                           'independent complete predecessor leaf construction differs')
        old_flat = run('previous-component-compile', builder, ['compile'], old_source)
        layout.require(layout.pin(old_flat) == old_modules[layout.SOURCE]['flat'],
                       'complete original assembler flat differs')
        current_flats = [run('current-component-compile-' + str(i), builder, ['compile'], selected_source)
                         for i in (1, 2)]
        layout.require(current_flats[0] == current_flats[1], 'two actual component compilations differ')
        def wrap(name, flat):
            return run(name, kit, ['build'], b'HIANPF01' + struct.pack('<2Q', 1, len(flat)) + flat)
        old_filter = wrap('previous-component-filter', old_flat)
        current_filter = wrap('current-component-filter', current_flats[0])
        layout.require(layout.pin(old_filter) == call['image'], 'independently rebuilt original filter differs')
        previous_wire = b'HIALCMP1' + struct.pack('<Q', 62) + b''.join(struct.pack('<Q', len(p)) for p in previous_parts) + b''.join(previous_parts)
        original_packet = run('previous-native-baseline', old_filter, [], previous_wire)
        layout.require(layout.pin(original_packet) == receipt['component_packet'],
                       'complete original native packet differs from retained receipt')
        layout.require(original_packet[:16] == b'HIAPLF09' + struct.pack('<Q', 56)
                       and original_packet[464:472] == bytes(8), 'original complete packet header differs')
        old_roles, at = [], 472
        for size in struct.unpack_from('<56Q', original_packet, 16):
            layout.require(at + size <= len(original_packet), 'complete original role is truncated')
            old_roles.append(original_packet[at:at + size])
            at += size
        layout.require(at == len(original_packet) and old_roles[5:7] == previous_parts[5:7],
                       'original packet roles differ from complete predecessor algorithms')
        new_roles = list(old_roles)
        new_roles[5:7] = parts[5:7]
        expected = b'HIAPLF09' + struct.pack('<Q', 56) + b''.join(struct.pack('<Q', len(p)) for p in new_roles) + bytes(8) + b''.join(new_roles)
        for ordinal in (1, 2):
            actual = run('current-native-packet-' + str(ordinal), current_filter, [], wire)
            layout.require(actual == expected, 'complete packet differs outside the two native algorithm roles')
            report['cases'].append({'name': 'current-native-packet-' + str(ordinal),
                                    'native_call': len(report['native_calls']) - 1,
                                    'complete_original_role_comparison': True, 'passed': True})
        reject('previous-rejects-current-layout', old_filter, wire)
        reject('current-rejects-previous-layout', current_filter, previous_wire)
        mutations = {'truncated-input': wire[:-1], 'trailing-input': wire + b'\0',
                     'wrong-magic': b'X' + wire[1:]}
        for name, offset, value in (('wrong-count', 8, 61), ('wrong-core-size', 56, sizes[5] - 1),
                                     ('wrong-canonical-size', 64, sizes[6] + 1),
                                     ('wrong-unrelated-size', 16, sizes[0] + 1),
                                     ('unbounded-leaf-size', 16, 4194305)):
            changed = bytearray(wire)
            struct.pack_into('<Q', changed, offset, value)
            mutations[name] = bytes(changed)
        for name, invalid in mutations.items():
            reject(name, current_filter, invalid)
        (output / 'products' / 'current-components.flat').write_bytes(current_flats[0])
        (output / 'products' / 'current-components.filter').write_bytes(current_filter)
        begin = time.monotonic()
        command = [sys.executable, '-B', str(ROOT / SELF), '--boundary-child',
                   '--flat', str(output / 'products' / 'current-components.flat'),
                   '--wire-cas', str(output / 'native-cas' / (layout.pin(wire)['sha256'] + '.gz')),
                   '--expected-cas', str(output / 'native-cas' / (layout.pin(expected)['sha256'] + '.gz')),
                   '--output', str(output / 'flat-boundaries.json')]
        result = subprocess.run(command, capture_output=True, timeout=120, cwd=output, env={'PATH': ''})
        report['flat_boundary_process'] = {'returncode': result.returncode,
            'seconds': time.monotonic() - begin, 'timeout_seconds': 120,
            'stdout': namespace['retain'](result.stdout), 'stderr': namespace['retain'](result.stderr)}
        layout.require(result.returncode == 0 and result.stderr == b'', 'actual native flat boundary process failed')
        boundary_raw = read(output / 'flat-boundaries.json')
        boundary = json.loads(boundary_raw)
        layout.require(boundary['passed'] is True and boundary['flat'] == layout.pin(current_flats[0])
                       and boundary['wire'] == layout.pin(wire) and boundary['expected'] == layout.pin(expected)
                       and [row['name'] for row in boundary['cases']] == ['short-output', 'exact-output', 'spare-output']
                       and all(row['passed'] is True for row in boundary['cases']),
                       'complete independent native flat boundary results differ')
        report['native_flat_boundaries'] = {'report': layout.pin(boundary_raw), **boundary}
        report.update(component_flat=layout.pin(current_flats[0]), component_filter=layout.pin(current_filter),
                      current_packet=layout.pin(expected), complete_unchanged_output_roles=54,
                      two_current_packet_executions_identical=True,
                      complete_predecessor_native_baseline_verified=True)
        namespace['finalize_sources'](state)
        shared.current._verify_module(original, read(ROOT / shared.ORIGINAL))
        report['passed'] = True
        save()
    except BaseException:
        report['failure'] = traceback.format_exc()
        save()
        raise
    return report


def boundary_main():
    import ctypes
    import mmap
    parser = argparse.ArgumentParser()
    parser.add_argument('--boundary-child', action='store_true')
    parser.add_argument('--flat', type=Path, required=True)
    parser.add_argument('--wire-cas', type=Path, required=True)
    parser.add_argument('--expected-cas', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    flat = args.flat.read_bytes()
    wire, expected = (gzip.decompress(path.read_bytes()) for path in (args.wire_cas, args.expected_cas))
    layout.require(len(wire) == 7619965 and len(expected) == 7796128,
                   'complete fixed native layout boundary inputs differ')
    memory = mmap.mmap(-1, len(flat), prot=mmap.PROT_READ | mmap.PROT_WRITE)
    memory.write(flat)
    address = ctypes.addressof(ctypes.c_ubyte.from_buffer(memory))
    libc = ctypes.CDLL(None, use_errno=True)
    libc.mprotect.argtypes = (ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int)
    libc.mprotect.restype = ctypes.c_int
    layout.require(libc.mprotect(address, len(flat), mmap.PROT_READ | mmap.PROT_EXEC) == 0,
                   'immutable executable mapping was not established')
    entry = ctypes.CFUNCTYPE(ctypes.c_uint32, ctypes.c_void_p, ctypes.c_size_t,
                             ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t)(address)
    source = ctypes.create_string_buffer(wire, len(wire))
    workspace = ctypes.create_string_buffer(4096)
    rows = []
    for name, capacity in (('short-output', len(expected) - 1),
                           ('exact-output', len(expected)), ('spare-output', len(expected) + 128)):
        destination = ctypes.create_string_buffer(capacity + 64)
        ctypes.memset(destination, 0xa5, capacity + 64)
        result = entry(source, len(wire), destination, capacity, workspace, len(workspace))
        raw = destination.raw
        if name == 'short-output':
            layout.require(result == 4294967294 and raw == b'\xa5' * len(raw),
                           'undersized output was accepted or written')
        else:
            layout.require(result == len(expected) and raw[:len(expected)] == expected
                           and raw[len(expected):] == b'\xa5' * (len(raw) - len(expected)),
                           'exact native output or untouched tail guard differs')
        layout.require(source.raw == wire and memory[:] == flat,
                       'native code or complete input was modified')
        rows.append({'name': name, 'capacity': capacity, 'returncode': result,
                     'complete_output_and_tail_checked': True, 'passed': True})
    del entry
    memory.close()
    args.output.write_bytes(layout.canonical({'passed': True, 'flat': layout.pin(flat),
        'wire': layout.pin(wire), 'expected': layout.pin(expected), 'cases': rows}))


def main():
    if sys.argv[1:2] == ['--boundary-child']:
        boundary_main()
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-builder', type=Path, required=True)
    parser.add_argument('--failed-observation', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--source-base', required=True)
    args = parser.parse_args()
    report = qualify(args.source_builder, args.failed_observation, args.output, args.source_base)
    print(json.dumps({key: report[key] for key in ('passed', 'elapsed_seconds', 'component_flat', 'current_packet')}))


if __name__ == '__main__':
    from tools.qualify_hia_current_llvm_component_layout import main as selected_main
    selected_main()
