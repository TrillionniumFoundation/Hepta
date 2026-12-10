"""Verify a Journal catalog binding with actual bounded native compilation.

This is a development component check. It retains both the installed failure
and new native observations; it grants no cold, Worker or release qualification.
"""
from __future__ import annotations

import argparse
import ctypes
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import stat
import struct
import subprocess
import sys
import time


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def identity(value):
    return [value.st_dev, value.st_ino, value.st_mode, value.st_uid,
            value.st_gid, value.st_nlink, value.st_size,
            value.st_mtime_ns, value.st_ctime_ns]


def capture(path):
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError('component input is not a single regular file: ' + str(path))
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read()
        after = os.fstat(stream.fileno())
    if not (identity(before) == identity(opened) == identity(after)
            == identity(path.lstat()) and len(raw) == before.st_size):
        raise ValueError('component input changed: ' + str(path))
    return raw, identity(before)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--source-builder', type=Path, required=True)
    parser.add_argument('--expected-source-builder-sha256', required=True)
    parser.add_argument('--original-journal', type=Path, required=True)
    parser.add_argument('--expected-original-journal-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    os.umask(0o022)
    source = args.source.resolve(strict=True)
    output = args.output.absolute()
    if output != output.resolve() or output.exists():
        raise ValueError('component output must be a fresh real directory')
    output.mkdir(mode=0o700)
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(source))
    from hepta.hia_agent_assembly import render_assembly
    from hepta.hia_agent_journal_native import _journal_scratch
    from hepta.hia_scalar_reference_native import sealed_reference_bytes
    from tools.build_hia_source_build import _run_captured
    from tools.generate_hia_agent_journal import document, SOURCE_PATH
    from tools.generate_hia_agent_journal_transport import SOURCE as CODEC
    from tools.generate_hia_journal_stdio_packer import SOURCE as PACKER, template

    names = (SOURCE_PATH, CODEC, PACKER, 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',
             'tools/generate_hia_agent_journal.py',
             'tools/generate_hia_agent_journal_transport.py',
             'tools/generate_hia_journal_stdio_packer.py')
    paths = {name: source / name for name in names}
    paths.update(source_builder=args.source_builder, original_journal=args.original_journal)
    captured = {name: capture(path) for name, path in paths.items()}
    raws = {name: value[0] for name, value in captured.items()}
    report = {
        'schema': 'hepta.hia.journal-catalog-native-component.v1',
        'passed': False, 'scope': 'catalog binding and original native continuation',
        'whole_worker_qualified': False, 'whole_cold_qualified': False,
        'whole_native_delivery_qualified': False,
        'host_compiler_used': False, 'compiler_profile_expanded': False,
        'inputs': {name: {**pin(raw), 'identity': ident}
                   for name, (raw, ident) in captured.items()},
        'commands': [], 'native_calls': [],
    }

    def save():
        temporary = output / 'report.next'
        temporary.write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
        temporary.replace(output / 'report.json')

    def retain(label, suffix, raw):
        path = output / (label + suffix)
        path.write_bytes(raw)
        return pin(raw)

    def flat_call(label, image, packet, capacity, scratch=b''):
        if not 0 < len(image) <= 1 << 20:
            raise ValueError('native image exceeds the original image limit')
        with mmap.mmap(-1, len(image), prot=mmap.PROT_READ | mmap.PROT_WRITE) as memory:
            memory.write(image)
            address = ctypes.addressof(ctypes.c_ubyte.from_buffer(memory))
            libc = ctypes.CDLL(None, use_errno=True)
            libc.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
            libc.mprotect.restype = ctypes.c_int
            if libc.mprotect(address, len(image), mmap.PROT_READ | mmap.PROT_EXEC) != 0:
                raise OSError(ctypes.get_errno(), 'native component mprotect')
            function = ctypes.CFUNCTYPE(ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint64,
                                        ctypes.c_void_p, ctypes.c_uint64,
                                        ctypes.c_void_p, ctypes.c_uint64)(address)
            incoming = ctypes.create_string_buffer(packet)
            outgoing = ctypes.create_string_buffer(capacity)
            working = ctypes.create_string_buffer(scratch if scratch else b'\0')
            started = time.monotonic()
            result = int(function(incoming, len(packet), outgoing, capacity,
                                  working, len(scratch)))
            elapsed = time.monotonic() - started
            used = result if result <= capacity else 0
            raw = outgoing.raw[:used]
        report['native_calls'].append({
            'label': label, 'image': pin(image),
            'input': retain(label, '.stdin', packet), 'capacity': capacity,
            'scratch': pin(scratch), 'result': result,
            'stdout': retain(label, '.stdout', raw), 'seconds': elapsed,
        })
        save()
        return result, raw

    def compile_source(label, name):
        started = time.monotonic()
        child = _run_captured(raws['source_builder'], 'compile', raws[name], output)
        report['commands'].append({
            'label': label, 'operation': 'compile', 'returncode': child.returncode,
            'input': retain(label, '.stdin', raws[name]),
            'stdout': retain(label, '.stdout', child.stdout),
            'stderr': retain(label, '.stderr', child.stderr),
            'seconds': time.monotonic() - started,
        })
        save()
        if child.returncode or child.stderr or not 0 < len(child.stdout) <= 1 << 20:
            raise ValueError('native bounded source compilation failed: ' + label)
        return child.stdout

    def journal_call(label, executable, stage, raw, state=b'\0' * 512):
        scratch = _journal_scratch(stage, raw, b'')
        frame = struct.pack('<8s7Q', b'HIAJIN01', len(raw), scratch,
                            stage, sys.get_int_max_str_digits(), 0, 0, 0) + state + raw
        with sealed_reference_bytes(executable) as program, sealed_reference_bytes(frame) as incoming:
            started = time.monotonic()
            child = subprocess.run(['/proc/self/fd/' + str(program)], stdin=incoming,
                                   capture_output=True, pass_fds=(program,),
                                   env={'PATH': ''}, cwd=output, timeout=60)
        row = {
            'label': label, 'stage': stage, 'image': pin(executable),
            'input': retain(label, '.stdin', frame), 'returncode': child.returncode,
            'stdout': retain(label, '.stdout', child.stdout),
            'stderr': retain(label, '.stderr', child.stderr),
            'seconds': time.monotonic() - started,
        }
        report['commands'].append(row)
        save()
        if child.returncode or child.stderr or len(child.stdout) != 560:
            raise ValueError('actual native Journal did not return its exact state frame')
        header = struct.unpack_from('<8s5Q', child.stdout)
        state = child.stdout[48:]
        if header[0] != b'HIAJOU01' or header[2:] != (0, 0, 512, 0):
            raise ValueError('actual native Journal reply framing changed')
        row.update(action=header[1], reason=struct.unpack_from('<Q', state, 56)[0])
        save()
        return child.stdout, state, row

    save()
    try:
        if pin(raws['source_builder'])['sha256'] != args.expected_source_builder_sha256:
            raise ValueError('source builder pin differs')
        if pin(raws['original_journal'])['sha256'] != args.expected_original_journal_sha256:
            raise ValueError('original installed Journal pin differs')
        authored = render_assembly(document()).encode()
        if authored != raws[SOURCE_PATH]:
            raise ValueError('Journal source does not bind the complete current catalog')
        report['original_author_complete_bytes_match'] = True
        primary = compile_source('compile-journal', SOURCE_PATH)
        codec = compile_source('compile-codec', CODEC)
        packer = compile_source('compile-packer', PACKER)
        packet = struct.pack('<8s2Q', b'HIAJPK01', len(primary), len(codec)) + primary + codec
        size, executable = flat_call('pack-journal', packer, packet, 2 << 20)
        prefix, holes = template()
        independent = bytearray(prefix + primary + codec)
        for offset in (96, 104):
            struct.pack_into('<Q', independent, offset, len(independent))
        for offset, target in zip(holes, (len(prefix), len(prefix) + len(primary)), strict=True):
            struct.pack_into('<i', independent, offset, target - offset - 4)
        if size != len(independent) or executable != independent:
            raise ValueError('native Journal packer differs from its complete independent layout')
        (output / 'hia-agent-journal').write_bytes(executable)
        (output / 'hia-agent-journal').chmod(0o500)
        report['native_journal'] = pin(executable)
        report['native_packer_complete_bytes_match'] = True
        for name, broken in (
                ('packer-truncated', packet[:-1]),
                ('packer-extra', packet + b'\0'),
                ('packer-invalid-tag', b'INVALID!' + packet[8:]),
                ('packer-zero-primary', packet[:8] + b'\0' * 8 + packet[16:])):
            status, _ = flat_call(name, packer, broken, 2 << 20)
            if status != 0xffffffff:
                raise ValueError('native packer accepted malformed input: ' + name)
        catalog = raws['docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json']
        old_reply, _, old = journal_call('original-catalog-refusal', raws['original_journal'], 9, catalog)
        if (old['action'], old['reason']) != (11, 7):
            raise ValueError('original installed catalog refusal was not reproduced')
        reply, state, positive = journal_call('current-catalog', executable, 9, catalog)
        if (positive['action'], positive['reason']) != (12, 0):
            raise ValueError('new Journal did not bind the complete current catalog')
        control = struct.pack('<3Q', 17, 0, 0)
        for label, observed, expected in (('original-proof-refusal', old_reply, 0),
                                         ('current-proof', reply, 64)):
            frame = struct.pack('<8s4Q', b'HIAJWV01', 9, 0, len(observed), 0) + observed
            status, proof = flat_call(label, codec, frame, 1024, control)
            if status != expected:
                raise ValueError('native workflow proof did not preserve the stage-9 edge')
            if expected and struct.unpack('<8s7Q', proof)[:4] != (b'HIAJWO01', 9, 0, 0):
                raise ValueError('native workflow proof selects a different continuation')
        for label, bad in (
                ('changed-catalog', bytes([catalog[0] ^ 1]) + catalog[1:]),
                ('truncated-catalog', catalog[:-1]),
                ('appended-catalog', catalog + b'\n'),
                ('empty-catalog', b'')):
            _, _, negative = journal_call(label, executable, 9, bad)
            if (negative['action'], negative['reason']) != (11, 7):
                raise ValueError('new Journal accepted changed complete catalog bytes')
        call = b'{"arguments":{"section":"manifest"},"tool":"hia_describe"}'
        prepared, next_state, next_row = journal_call('prepare-describe', executable, 0, call, state)
        if (next_row['action'], next_row['reason']) != (1, 0):
            raise ValueError('new Journal failed the original Describe preparation')
        frame = struct.pack('<8s4Q', b'HIAJWV01', 0, 512, len(prepared), 0) + state + prepared
        status, proof = flat_call('describe-proof', codec, frame, 1024, control)
        if status != 64 or struct.unpack('<8s7Q', proof)[:4] != (b'HIAJWO01', 0, 11, 0):
            raise ValueError('new Journal failed the original next-stage proof')
        report['inputs_unchanged'] = all(capture(paths[name]) == before
                                         for name, before in captured.items())
        if not report['inputs_unchanged']:
            raise ValueError('component input custody changed')
        report['passed'] = True
    except BaseException as exc:
        report['error'] = type(exc).__name__ + ': ' + str(exc)
        raise
    finally:
        save()
    print(json.dumps({'passed': True, 'report': str(output / 'report.json'),
                      'native_journal': report['native_journal'],
                      'native_calls': len(report['native_calls']),
                      'commands': len(report['commands'])}, sort_keys=True))


if __name__ == '__main__':
    main()
