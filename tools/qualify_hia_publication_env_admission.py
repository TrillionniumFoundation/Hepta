"""Positive native controls for two publication env-root admission spans.

Use the pinned v9-capable native source-build entry. Observe ordinary valid
wire requests before the retained identity, locking, and syscall body.
"""
from __future__ import annotations
import argparse
import ctypes
from hashlib import sha256
import json
import mmap
from pathlib import Path
import struct
import traceback
from hepta.hia_agent_assembly import _parse_assembly_document
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools import generate_hia_publication_env_admission as admission
from tools.build_hia_source_build import _run_captured

WORK_BYTES = 0x20000000
UNPUBLISH_CAPACITY = 0x20200000
INPUT_ALIAS = 0x1e000000
OUTPUT_ALIAS = 0x18000000
BUILDER = {'bytes': 819827, 'sha256': 'a269d454dbad5ec5ed9b7ab2e2fa6c43b34ff58f0324ae2e234d84a6bc4071fb'}
ENTRIES = {
    1: {0: 0x1710, 1: 0x1708, 2: 0x1715, 3: 0x171d, 4: 0x1725},
    2: {0: 0x2d08, 1: 0x2d00, 2: 0x2d0d, 3: 0x2d15, 4: 0x2d1d, 5: 0x2d25, 6: 0x2d2d},
}
EPILOGUES = {1: 0x1d48, 2: 0x3745}
EXPECTED_IMAGES = {
    'old-policy': 'df7e520c1cdecf5385511c828765787796bf18a6bfe6cc911c48a7790c85527f',
    'new-policy': '7ef81ee29b5bbc47a178a4ce3825d813c40dd52472574abaaec4a247777abc54',
    'old-packer': 'b8c6fdad4975223dd2d7cc9cf78dd31824c2363296e06ba434f437fe8fa69b4a',
    'new-packer': '779f3e4fc69a37d599703d4dc808f179f3e1037abbe0703af56718a42d2cef91',
}

def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}

def identity(path):
    st = path.lstat()
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
            st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns)

def normal_request(version, mode, operation=0, tag=1, flag=0):
    if mode >= 5:
        raw, capacity = bytearray(16), UNPUBLISH_CAPACITY if mode == 5 else 128
        raw[:8] = b'HIAGPUQ1'
        struct.pack_into('<Q', raw, 8, mode - 5)
    elif mode == 4:
        raw, capacity = bytearray(256), 4096
        raw[:8] = ('HIAMVGX' + str(tag)).encode('ascii')
        struct.pack_into('<Q', raw, 8, operation)
    elif mode == 2:
        raw, capacity = bytearray(256), 2048
        raw[:8] = b'HIAMVGF2'
        struct.pack_into('<Q', raw, 8, operation)
    else:
        raw, capacity = bytearray(128), 128
        if mode == 0:
            raw[:8] = b'HIAGPBI2' if version == 1 else b'HIAGPBI3'
            struct.pack_into('<5Q', raw, 8, 1, 1, 0, 256, 1)
            if version == 2:
                struct.pack_into('<4Q', raw, 48, 1, 1, 1, flag)
        else:
            raw[:8] = b'HIAMVGE1' if mode == 3 else b'HIAGPBQ1'
            struct.pack_into('<Q', raw, 8, operation)
    return bytes(raw), capacity

def positive_requests():
    for version in (1, 2):
        for flag in ((0,) if version == 1 else (0, 1)):
            yield f'v{version}-bind-{flag}', version, 0, normal_request(version, 0, flag=flag), 'separate'
        for operation in (1, 2):
            yield f'v{version}-query-{operation}', version, 1, normal_request(version, 1, operation), 'separate'
        for operation in (0, 1, 2):
            yield f'v{version}-filesystem-{operation}', version, 2, normal_request(version, 2, operation), 'separate'
        for operation in (0, 1):
            yield f'v{version}-effect-{operation}', version, 3, normal_request(version, 3, operation), 'separate'
        for tag in range(1, 4 if version == 1 else 5):
            for operation in (0, 6):
                yield f'v{version}-extension-{tag}-{operation}', version, 4, normal_request(version, 4, operation, tag), 'separate'
        if version == 2:
            for mode in (5, 6):
                yield f'v2-unpublish-{mode}', version, mode, normal_request(version, mode), 'separate'
        for label, mode, operation, alias in (
                ('query-input-alias', 1, 1, 'input'),
                ('effect-output-alias', 3, 0, 'output'),
                ('filesystem-both-aliases', 2, 1, 'both')):
            yield f'v{version}-{label}', version, mode, normal_request(version, mode, operation), alias

def private_mapping(size):
    return mmap.mmap(-1, size, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS,
                     prot=mmap.PROT_READ | mmap.PROT_WRITE)

def address(buffer):
    return ctypes.addressof(ctypes.c_char.from_buffer(buffer))

def admission_probe(carrier, policy, observer_address):
    """Record live ABI values at acceptance, then use the original epilogue.

    The observer owns 56 writable bytes. These explicit probe writes remain
    outside the source, output, and workspace. The original state body is not
    executed. The mechanical replacement must preserve all six live argument
    registers and the saved mode before that state body.
    """
    result = bytearray(carrier)
    for version, entries in ENTRIES.items():
        for mode, offset in entries.items():
            wanted = b'\x45\x31\xd2' if mode == 0 else b'\x41\xba' + struct.pack('<I', mode)
            if result[offset:offset+len(wanted)] != wanted:
                raise ValueError('original publication mode entry differs')
    for _, end, _, version in admission.SPANS:
        epilogue = EPILOGUES[version]
        stack = 0xa8 if version == 1 else 0xb8
        expected = b'\x48\x81\xc4' + struct.pack('<I', stack) + b'\x41\x5f\x41\x5e\x41\x5d\x41\x5c\x5d\x5b\xc3'
        if result[epilogue:epilogue+len(expected)] != expected:
            raise ValueError('original publication epilogue differs')
        if result[end:end+7] != b'\xb8\x27\x00\x00\x00\x0f\x05':
            raise ValueError('publication acceptance boundary differs')
        start = (len(result) + 15) & ~15
        result += bytes(start-len(result))
        stub = (b'\x48\xb8' + struct.pack('<Q', observer_address)
                + b'\x4c\x89\x20\x4c\x89\x78\x08\x4c\x89\x68\x10'
                + b'\x48\x89\x68\x18\x4c\x89\x70\x20\x48\x89\x58\x28'
                + b'\x4c\x8b\x94\x24\x98\x00\x00\x00\x4c\x89\x50\x30'
                + b'\xb8\x01\x00\x00\x00')
        stub += b'\xe9' + struct.pack('<i', epilogue-(start+len(stub)+5))
        result += stub
        result[end:end+5] = b'\xe9' + struct.pack('<i', start-(end+5))
    owner = (len(result) + 15) & ~15
    result += bytes(owner-len(result)) + policy
    struct.pack_into('<i', result, admission.OWNER_HOLE, owner-(admission.OWNER_HOLE+4))
    return bytes(result)

def qualify(root, builder, output):
    root, builder, output = Path(root).resolve(strict=True), Path(builder).resolve(strict=True), Path(output).absolute()
    if output.exists():
        raise ValueError('a fresh create-only evidence directory is required')
    paths = [root/p for p in (*admission.NATIVE_PATHS, admission.FIXTURE,
                             'tools/generate_hia_publication_env_admission.py',
                             'tools/qualify_hia_publication_env_admission.py')]
    paths.append(builder)
    before = {p: (p.read_bytes(), identity(p)) for p in paths}
    executable = before[builder][0]
    if pin(executable) != BUILDER:
        raise ValueError('the v9-capable native source-build identity differs')
    output.mkdir(mode=0o700, parents=True)
    report = {
        'schema': 'hepta.hia.publication-env-admission-component.v1', 'passed': False,
        'builder': pin(executable),
        'sources': {str(p): {'content': pin(raw), 'identity': list(stat)} for p,(raw,stat) in before.items()},
        'native_compiles': [], 'positive_policy_observations': [], 'positive_bridge_observations': [],
        'bridge_probe_scope': 'original ABI and ordinary wire admission; accepted boundary before identity, locks, or syscalls',
        'register_observation_scope': ['source_pointer', 'source_length', 'output_pointer',
                                       'output_capacity', 'workspace_pointer', 'workspace_length', 'saved_mode'],
        'complete_publication_semantics_qualified': False, 'whole_native_release_qualified': False,
        'installed_worker_qualified': False,
    }
    mappings, images = [], []
    try:
        current = admission.generated(root)
        old = {p: admission.predecessor(p, raw, root) for p, raw in current.items()}
        old_carrier = admission.original_text(old[admission.ADAPTER])
        new_carrier, obj = admission.assembled_text(current[admission.ADAPTER])
        (output/'old-carrier.flat').write_bytes(old_carrier)
        (output/'new-carrier.flat').write_bytes(new_carrier)
        (output/'new-carrier.o').write_bytes(obj)
        compiled = {}
        for label, raw in (('old-policy', old[admission.SOURCE]), ('new-policy', current[admission.SOURCE]),
                           ('old-packer', old[admission.PACKER]), ('new-packer', current[admission.PACKER])):
            parsed = _parse_assembly_document(raw)
            stats = {'functions': len(parsed['functions']),
                     'blocks': sum(len(f['blocks']) for f in parsed['functions']),
                     'operations': sum(len(b['ops']) for f in parsed['functions'] for b in f['blocks']),
                     'max_function_blocks': max(len(f['blocks']) for f in parsed['functions'])}
            outputs = []
            for run in (1, 2):
                directory = output/(label+'-'+str(run))
                directory.mkdir()
                result = _run_captured(executable, 'compile', raw, directory)
                (directory/'stdout.bin').write_bytes(result.stdout)
                (directory/'stderr.bin').write_bytes(result.stderr)
                row = {'label':label, 'run':run, 'source':pin(raw), 'source_header':raw.splitlines()[0].decode('ascii'),
                       'image':pin(result.stdout), 'stats':stats, 'returncode':result.returncode,
                       'stdout':pin(result.stdout), 'stderr':pin(result.stderr)}
                report['native_compiles'].append(row)
                if result.returncode or result.stderr or sha256(result.stdout).hexdigest() != EXPECTED_IMAGES[label]:
                    raise AssertionError('native source-build result differs: '+label)
                outputs.append(result.stdout)
            if outputs[0] != outputs[1]:
                raise AssertionError('two native compilations differ: '+label)
            compiled[label] = outputs[0]
            (output/(label+'.flat')).write_bytes(outputs[0])
        report['actual_native_compiles'] = len(report['native_compiles'])
        report['double_native_compilation_identical'] = True
        (output/'report.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
        work, out = private_mapping(WORK_BYTES), private_mapping(UNPUBLISH_CAPACITY)
        mappings.extend((work, out))
        work_address, out_address = address(work), address(out)
        original_work, original_out = sha256(work).hexdigest(), sha256(out).hexdigest()
        observer = (ctypes.c_uint64 * 7)()
        observer_address = ctypes.addressof(observer)
        for label, carrier in (('before', old_carrier), ('after', new_carrier)):
            raw = admission_probe(carrier, compiled['new-policy'], observer_address)
            (output/(label+'-admission-probe.bin')).write_bytes(raw)
            images.append((label, NativeHiaJsonImage(raw, sha256(raw).hexdigest())))
        policy = NativeHiaJsonImage(compiled['new-policy'], EXPECTED_IMAGES['new-policy'])
        images.append(('policy', policy))
        signature = ctypes.CFUNCTYPE(ctypes.c_uint64, *([ctypes.c_void_p, ctypes.c_uint64] * 3))
        for label, version, mode, (wire, capacity), aliases in positive_requests():
            input_alias, output_alias = aliases in ('input', 'both'), aliases in ('output', 'both')
            source = ctypes.create_string_buffer(wire, len(wire))
            source_address = ctypes.addressof(source)
            if input_alias:
                work[INPUT_ALIAS:INPUT_ALIAS+len(wire)] = wire
                source_address = work_address + INPUT_ALIAS
            selected_output = work_address + OUTPUT_ALIAS if output_alias else out_address
            output_before = (bytes(work[OUTPUT_ALIAS:OUTPUT_ALIAS+capacity]) if output_alias
                             else sha256(out).hexdigest() if capacity > 4096 else bytes(out[:capacity]))
            frame = bytearray(admission.MAGIC + struct.pack('<5Q', version, mode, capacity, int(input_alias), 0))
            frame_before = bytes(frame)
            result = policy._entry(source_address, len(wire), selected_output, 0, address(frame), len(frame))
            if result != 1 or bytes(frame) != frame_before:
                raise AssertionError('ordinary publication policy request differs: '+label)
            report['positive_policy_observations'].append({'case':label, 'version':version, 'mode':mode,
                'aliases':aliases, 'input':pin(wire), 'output_capacity':capacity, 'result':result,
                'private_frame_unchanged':True})
            expected = (source_address, len(wire), selected_output, capacity, work_address, WORK_BYTES, mode)
            for generation, image in images[:2]:
                for index in range(7):
                    observer[index] = (1 << 64) - 1
                entry = signature(image._image_address + ENTRIES[version][mode])
                result = entry(source_address, len(wire), selected_output, capacity, work_address, WORK_BYTES)
                if result != 1 or tuple(observer) != expected:
                    raise AssertionError('ordinary publication ABI request differs: '+generation+'/'+label)
                if ctypes.string_at(source_address, len(wire)) != wire:
                    raise AssertionError('publication read view changed: '+generation+'/'+label)
                actual_output = (bytes(work[OUTPUT_ALIAS:OUTPUT_ALIAS+capacity]) if output_alias
                                 else sha256(out).hexdigest() if capacity > 4096 else bytes(out[:capacity]))
                if actual_output != output_before:
                    raise AssertionError('publication output changed: '+generation+'/'+label)
                report['positive_bridge_observations'].append({'case':label, 'generation':generation,
                    'version':version, 'mode':mode, 'aliases':aliases, 'result':result,
                    'all_seven_live_values_preserved':True, 'input_unchanged':True, 'output_unchanged':True})
            if bytes(source) != wire:
                raise AssertionError('separate source buffer changed')
            if input_alias:
                work[INPUT_ALIAS:INPUT_ALIAS+len(wire)] = bytes(len(wire))
        report['full_workspace_final_unchanged'] = sha256(work).hexdigest() == original_work
        report['full_output_final_unchanged'] = sha256(out).hexdigest() == original_out
        if not report['full_workspace_final_unchanged'] or not report['full_output_final_unchanged']:
            raise AssertionError('complete publication buffers changed outside the observation view')
        for path, (raw, stat) in before.items():
            if path.read_bytes() != raw or identity(path) != stat:
                raise AssertionError('source or builder changed: '+str(path))
        report['source_and_builder_unchanged'] = True
        report['positive_policy_count'] = len(report['positive_policy_observations'])
        report['positive_bridge_count'] = len(report['positive_bridge_observations'])
        report['passed'] = True
    except BaseException as exc:
        report['error'] = repr(exc)
        report['traceback'] = traceback.format_exc()
        raise
    finally:
        for _, image in images:
            image._mapping.close()
        for mapping in mappings:
            mapping.close()
        (output/'report.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--builder', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = qualify(args.root, args.builder, args.output)
    print(json.dumps({'passed':result['passed'], 'native_compiles':result['actual_native_compiles'],
                      'positive_policy':result['positive_policy_count'],
                      'positive_bridge':result['positive_bridge_count'], 'output':str(args.output)}, sort_keys=True))

if __name__ == '__main__':
    main()
