"""Compile both admission sources twice and observe ordinary admitted requests.

This component control is distinct from the complete generation state machine,
the final release graph, and installed Worker qualification. Its bridge inputs
are ordinary wire values; it executes no historical Context diagnostics.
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
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools import generate_hia_prepare_compiler_admission as admission
from tools.qualify_hia_selfhost import compile_stage

def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}

def identity(path):
    st = path.lstat()
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
            st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns)

def request(mode, operation=0, core=1, abi=0, path=1, engine_flag=0, payload=b''):
    if mode == 4:
        size, magic, output = 32, b'HIALLM01', 64
    elif mode == 3:
        size, magic, output = 64 + len(payload), b'HIALLV01', 64
    elif mode == 2:
        size, magic, output = 128, b'HIAMVCE1', 128
    elif mode == 0:
        size, magic, output = 256, b'HIAGPCB1', 128
    else:
        size, magic, output = (256 if operation else 256 + core + abi + path), b'HIAMVBC1', (512 if operation else 1049088)
    raw = bytearray(size)
    raw[:8] = magic
    if mode in (1, 2, 3):
        struct.pack_into('<Q', raw, 8, operation)
    if mode == 1 and operation == 0:
        struct.pack_into('<3Q', raw, 40, core, abi, path)
    if mode == 3:
        struct.pack_into('<2Q', raw, 16, engine_flag, len(payload))
        raw[64:] = payload
    return bytes(raw), output

def positive_requests():
    yield 'bind', 0, request(0)
    yield 'compile', 1, request(1)
    yield 'retire', 1, request(1, operation=1)
    for operation in (0, 1):
        yield 'exception-' + str(operation), 2, request(2, operation=operation)
    for operation in (0, 1, 2):
        for flag in (0, 1):
            for payload in (b'', b'ordinary-source'):
                label = 'engine-' + str(operation) + '-' + str(flag) + '-' + str(len(payload))
                yield label, 3, request(3, operation=operation, engine_flag=flag, payload=payload)
    yield 'metadata', 4, request(4)
    for core, abi, path in ((1, 5136, 1), (1024, 0, 4095), (8388608, 5136, 4095)):
        yield 'compile-extents-' + str(core) + '-' + str(abi) + '-' + str(path), 1, request(1, core=core, abi=abi, path=path)

def admission_probe(blob, adapter):
    """Observe acceptance before the unchanged identity/state-machine boundary."""
    result = bytearray(blob)
    if result[admission.END:admission.END + 2] != b'\x48\xb8' or result[admission.SAVED] != 0x53:
        raise ValueError('original acceptance continuations differ')
    # Both accepted paths have no saved-register frame yet. Return at that
    # explicit observation boundary, before state or operating-system work.
    for offset in (admission.END, admission.SAVED):
        result[offset:offset + 3] = b'\x31\xc0\xc3'
    start = (len(result) + 15) & ~15
    struct.pack_into('<i', result, admission.POLICY_DISPLACEMENT, start - admission.POLICY_RETURN)
    result += bytes(start - len(result)) + adapter
    return bytes(result)

def qualify(root, compiler, output):
    root, compiler, output = Path(root).resolve(strict=True), Path(compiler).resolve(strict=True), Path(output).absolute()
    if output.exists():
        raise ValueError('a fresh create-only component evidence directory is required')
    paths = [root / p for p in admission.NATIVE_PATHS]
    paths.extend((root / 'tools/generate_hia_prepare_compiler_admission.py', Path(__file__).resolve(), compiler))
    before = {p: (p.read_bytes(), identity(p)) for p in paths}
    output.mkdir(mode=0o700, parents=True)
    report = {'schema': 'hepta.hia.prepare-compiler-admission-component.v1', 'passed': False,
              'compiler': pin(before[compiler][0]),
              'sources': {str(p): {'content': pin(raw), 'identity': list(stat)} for p, (raw, stat) in before.items()},
              'native_compiles': [], 'positive_observations': [], 'bridge_probe_observations': [],
              'bridge_probe_scope': 'original ABI and wire admission; stops before identity, locks, and syscalls',
              'complete_generation_semantics_qualified': False,
              'whole_native_release_qualified': False, 'installed_worker_qualified': False}
    def unchanged():
        if any(p.read_bytes() != raw or identity(p) != witness for p, (raw, witness) in before.items()):
            raise ValueError('a complete component input changed')
    def save():
        (output / 'report.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
    save()
    try:
        images = {}
        for label, path in (('adapter', admission.ADAPTER), ('packer', admission.PACKER)):
            source = before[root / path][0]
            produced = []
            for run in (1, 2):
                unchanged()
                image, receipt = compile_stage(output, label + '-' + str(run), compiler, source, workspace_fill=0xa5)
                produced.append(image.read_bytes())
                report['native_compiles'].append({'source': path, 'run': run,
                    'stats': admission.check_program(source), 'image': pin(produced[-1]), 'receipt': receipt})
                save()
            if produced[0] != produced[1]:
                raise ValueError('double native compilation differs: ' + path)
            images[label] = produced[0]
        adapter = NativeHiaJsonImage(images['adapter'], sha256(images['adapter']).hexdigest())
        current_plumbing = before[root / admission.PLUMBING][0]
        previous_plumbing = admission.predecessor(admission.PLUMBING, current_plumbing)
        probes, entries = {}, {}
        for label, raw in (('before', previous_plumbing), ('after', current_plumbing)):
            image = admission_probe(admission.first.plumbing_bytes(raw), images['adapter'])
            (output / (label + '.admission-probe.bin')).write_bytes(image)
            probes[label] = NativeHiaJsonImage(image, sha256(image).hexdigest())
            base = ctypes.cast(probes[label]._entry, ctypes.c_void_p).value
            entries[label] = {mode: type(probes[label]._entry)(base + offset) for mode, offset in
                              ((0, 0x700), (1, 0x6f0), (2, 0x710), (3, 0x720), (4, 0x730))}
        workspace = mmap.mmap(-1, 20 << 20, prot=mmap.PROT_READ | mmap.PROT_WRITE)
        workspace_address = ctypes.addressof(ctypes.c_char.from_buffer(workspace))
        workspace_before = sha256(workspace).hexdigest()
        for label, mode, (raw, capacity) in positive_requests():
            source = ctypes.create_string_buffer(raw, len(raw))
            initial = b'\xa5' * capacity
            result = ctypes.create_string_buffer(initial, capacity)
            frame_raw = admission.MAGIC + struct.pack('<Q', mode)
            frame = ctypes.create_string_buffer(frame_raw, len(frame_raw))
            code = adapter._entry(source, len(raw), result, capacity, frame, len(frame_raw))
            if code != 0 or source.raw != raw or result.raw != initial or frame.raw != frame_raw:
                raise ValueError('ordinary native admission or buffer preservation differs: ' + label)
            report['positive_observations'].append({'name': label, 'mode': mode,
                'input': pin(raw), 'output_bytes': capacity, 'result_u64': code,
                'input_unchanged': True, 'output_unchanged': True, 'frame_unchanged': True})
            for version in ('before', 'after'):
                code = entries[version][mode](source, len(raw), result, capacity,
                                               ctypes.c_void_p(workspace_address), 20 << 20)
                if code != 0 or source.raw != raw or result.raw != initial:
                    raise ValueError('ordinary bridge admission or buffer preservation differs: ' + version + '/' + label)
                report['bridge_probe_observations'].append({'name': label, 'version': version,
                    'mode': mode, 'result_u64': code, 'input_unchanged': True, 'output_unchanged': True})
        if sha256(workspace).hexdigest() != workspace_before:
            raise ValueError('admission probe changed the original 20 MiB workspace')
        workspace.close()
        unchanged()
        report.update(passed=True, double_native_compilation_identical=True,
                      source_and_compiler_unchanged=True, actual_native_compiles=4,
                      positive_request_count=len(report['positive_observations']),
                      positive_bridge_probe_count=len(report['bridge_probe_observations']),
                      bridge_workspace_unchanged=True)
    except BaseException:
        report['error'] = traceback.format_exc()
        raise
    finally:
        save()
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=admission.ROOT)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = qualify(args.root, args.compiler, args.output)
    print(json.dumps({'passed': report['passed'], 'native_compiles': report['actual_native_compiles'],
                      'positive_requests': report['positive_request_count'],
                      'positive_bridge_probes': report['positive_bridge_probe_count'], 'output': str(args.output)}))

if __name__ == '__main__':
    main()
