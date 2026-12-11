"""Observe normal loader admission through native HIA and the retained ABI.

The paired ABI observations return immediately after request admission, before
the first operating-system call. They do not qualify loader state transitions,
publication, installed callers, or the complete release.
"""
from __future__ import annotations

import argparse
import ctypes
from hashlib import sha256
import json
import mmap
from pathlib import Path
import struct

from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools import generate_hia_publication_loader_admission as admission
from tools.qualify_hia_selfhost import compile_stage

COMPILER_SHA = 'cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03'
ENTRY, RETURN = 0x1f30, 0x2397
CANARY = b'\xd7' * 32


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def identity(path):
    stat = path.lstat()
    return (stat.st_dev, stat.st_ino, stat.st_mode, stat.st_uid, stat.st_gid,
            stat.st_nlink, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)


def positive_requests():
    for op in range(5):
        raw = bytearray(128)
        raw[:8] = b'HIANLCF2'
        struct.pack_into('<Q', raw, 8, op)
        if op == 0:
            struct.pack_into('<3Q', raw, 16, 1, 3, 4)
        if op == 3:
            struct.pack_into('<3Q', raw, 24, 1, 2, 3)
        yield 'operation-' + str(op), bytes(raw)
    for enabled, left, right in ((1, 0, 0), (1, 2147483647, 4), (1, 3, 2147483647),
                                 (2, 3, 4), (1, 2147483647, 2147483647)):
        raw = bytearray(128)
        raw[:8] = b'HIANLCF2'
        struct.pack_into('<3Q', raw, 16, enabled, left, right)
        yield 'init-' + '-'.join(map(str, (enabled, left, right))), bytes(raw)


def bridge_probe(raw, policy):
    if len(raw) != 14684 or raw[ENTRY:ENTRY+2] != b'\x53\x55':
        raise ValueError('complete retained loader carrier differs')
    if raw[admission.END:admission.END+7] != b'\xb8\x27\x00\x00\x00\x0f\x05':
        raise ValueError('original first operating-system boundary differs')
    if raw[RETURN:RETURN+7] != b'\x48\x81\xc4\xa8\x00\x00\x00':
        raise ValueError('complete loader stack restoration differs')
    out = bytearray(raw)
    # Named observation boundary: accept and restore the original stack.
    # The production carrier above is retained separately without this probe.
    out[admission.END:admission.END+10] = (b'\xb8\x01\x00\x00\x00\xe9'
        + struct.pack('<i', RETURN - (admission.END + 10)))
    at = (len(out) + 15) & ~15
    hole = admission.previous.OWNER_HOLE
    if out[hole:hole+4] != bytes(4):
        raise ValueError('existing typed-policy binding hole differs')
    struct.pack_into('<i', out, hole, at - (hole + 4))
    return bytes(out) + bytes(at - len(out)) + policy


def qualify(root, compiler, output):
    root, compiler, output = Path(root).resolve(strict=True), Path(compiler).resolve(strict=True), Path(output).absolute()
    if output.exists():
        raise ValueError('a fresh create-only component output is required')
    inputs = [root / path for path in admission.NATIVE_PATHS]
    inputs += [root / admission.FIXTURE, Path(admission.__file__).resolve(),
               Path(admission.previous.__file__).resolve(), Path(__file__).resolve(), compiler]
    before = {path: (path.read_bytes(), identity(path)) for path in inputs}
    if pin(before[compiler][0]) != {'bytes': 646696, 'sha256': COMPILER_SHA}:
        raise ValueError('complete retained B3 compiler differs')
    output.mkdir(mode=0o700, parents=True)
    report = {'schema': 'hepta.hia.publication-loader-admission-component.v1', 'passed': False,
              'compiler': pin(before[compiler][0]),
              'sources': {str(p): {'content': pin(raw), 'identity': list(stat)} for p, (raw, stat) in before.items()},
              'native_compiles': [], 'normal_policy_observations': [], 'paired_bridge_observations': [],
              'bridge_scope': 'normal admitted wire requests; original ABI stops before getpid/identity/locks/state transitions',
              'full_fusion_packer_execution_qualified': False,
              'complete_loader_semantics_qualified': False, 'whole_native_release_qualified': False,
              'installed_worker_qualified': False}

    def unchanged():
        if any(path.read_bytes() != raw or identity(path) != stat for path, (raw, stat) in before.items()):
            raise ValueError('a complete component input changed')

    def save():
        (output / 'report.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')

    save()
    images = {}
    for label, path in (('policy', admission.SOURCE), ('packer', admission.PACKER)):
        source = before[root / path][0]
        produced = []
        for run in (1, 2):
            unchanged()
            image, receipt = compile_stage(output, label + '-' + str(run), compiler, source, workspace_fill=0xa5)
            produced.append(image.read_bytes())
            report['native_compiles'].append({'source': path, 'run': run, 'stats': admission.check_program(source),
                                               'image': pin(produced[-1]), 'receipt': receipt})
            save()
        if produced[0] != produced[1]:
            raise ValueError('double native compilation differs: ' + path)
        images[label] = produced[0]
    policy = NativeHiaJsonImage(images['policy'], sha256(images['policy']).hexdigest())
    predecessor = admission.fixture(root)[admission.ADAPTER]
    bridges, entries = {}, {}
    for label, source in (('before', predecessor), ('after', before[root / admission.ADAPTER][0])):
        carrier, _ = admission.previous.assembled_text(source)
        raw = bridge_probe(carrier, images['policy'])
        (output / (label + '.admission-probe.bin')).write_bytes(raw)
        bridges[label] = NativeHiaJsonImage(raw, sha256(raw).hexdigest())
        entries[label] = type(bridges[label]._entry)(bridges[label]._image_address + ENTRY)
    workspace = mmap.mmap(-1, 0x1900000, prot=mmap.PROT_READ | mmap.PROT_WRITE)
    workspace_address = ctypes.addressof(ctypes.c_char.from_buffer(workspace))
    workspace_sha = sha256(workspace).hexdigest()
    for label, request in positive_requests():
        unchanged()
        source = ctypes.create_string_buffer(CANARY + request + CANARY, len(request) + 2 * len(CANARY))
        source_address = ctypes.addressof(source) + len(CANARY)
        target_bytes = CANARY + bytes(0x20000) + CANARY
        target = ctypes.create_string_buffer(target_bytes, len(target_bytes))
        target_address = ctypes.addressof(target) + len(CANARY)
        metadata = admission.MAGIC + bytes(8)
        context = ctypes.create_string_buffer(metadata, len(metadata))
        result = int(policy._entry(source_address, len(request), target_address, 0, context, len(metadata)))
        if result != 1 or source.raw != CANARY + request + CANARY or target.raw != target_bytes or context.raw != metadata:
            raise ValueError('normal native HIA loader admission changed its read-only observation: ' + label)
        report['normal_policy_observations'].append({'case': label, 'request': pin(request), 'result': result})
        for side, entry in entries.items():
            result = int(entry(source_address, len(request), target_address, 0x20000,
                               workspace_address, 0x1900000))
            if result != 1 or source.raw != CANARY + request + CANARY or target.raw != target_bytes:
                raise ValueError('normal retained loader ABI admission differs: ' + side + ':' + label)
            if sha256(workspace).hexdigest() != workspace_sha:
                raise ValueError('admission probe changed the untouched loader workspace')
            report['paired_bridge_observations'].append({'case': label, 'side': side, 'result': result})
        save()
    workspace.close()
    unchanged()
    report['passed'] = True
    report['native_compile_count'] = len(report['native_compiles'])
    report['normal_observation_count'] = len(report['normal_policy_observations'])
    report['paired_bridge_observation_count'] = len(report['paired_bridge_observations'])
    save()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = qualify(admission.ROOT, args.compiler, args.output)
    print(json.dumps({k: report[k] for k in ('passed', 'native_compile_count', 'normal_observation_count',
                                            'paired_bridge_observation_count', 'whole_native_release_qualified')}, sort_keys=True))


if __name__ == '__main__':
    main()
