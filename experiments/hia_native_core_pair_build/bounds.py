"""Exercise exact native ABI extents, ordered roles, runtime JSON and descriptor limits."""
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import PROFILES, need, digest, FRAME_COMMAND
from hepta.hia_program_selfhost import _sealed_executable
from tests.test_hia_core_patch_cli import packed_reference as patch_reference
from tests.test_hia_core_patch_result_cli import packed_reference as result_reference
from tools.generate_hia_core_workspace_cli import template


def workspace_reference(left, right):
    prefix, holes = template()
    expected = bytearray(prefix + left + right)
    struct.pack_into('<QQ', expected, 96, len(expected), len(expected))
    struct.pack_into('<I', expected, holes['profile'], 1)
    for label, at in (('frontend', len(prefix)), ('compiler', len(prefix)+len(left))):
        struct.pack_into('<i', expected, holes[label], at - holes[label] - 4)
    return bytes(expected)


def main(work):
    cases = []
    references = dict(patch=patch_reference, patch_result=result_reference, workspace=workspace_reference)
    for kind, profile in PROFILES.items():
        origin = work / ('selected-' + kind)
        path = origin / 'native-pack'
        framer = (path / 'framer-command/stdout.bin').read_bytes()
        packer = (path / 'packer-command/stdout.bin').read_bytes()
        need(digest(framer) == FRAME_COMMAND and digest(packer) == profile.command, 'command identity')

        def run(image, case, data, status=2, output=b'', args=()):
            fd, seals = _sealed_executable(image)
            try:
                p = subprocess.run(['/proc/self/fd/' + str(fd), *args], input=data, cwd=work,
                                   env={'PATH': ''}, pass_fds=(fd,), capture_output=True, timeout=20)
            finally:
                os.close(fd)
            need(seals & 15 == 15 and not p.stderr and p.returncode == status and p.stdout == output,
                 (kind, case, p.returncode, len(p.stdout)))
            cases.append({'kind': kind, 'case': case, 'exit': status, 'bytes': len(output)})

        def encoded(a, b):
            header = struct.pack('<3Q', profile.magic, len(a), len(b))
            if kind == 'workspace':
                header += struct.pack('<Q', 1)
            return header + a + b

        request = (path / 'bundle-frame.stdin.bin').read_bytes()
        wire = (path / 'bundle-pack.stdin.bin').read_bytes()
        first = (path / 'record-0/stdout.bin').read_bytes()
        second = (path / 'record-1/stdout.bin').read_bytes()
        expected = references[kind](first[8:], second[8:])
        need(wire == encoded(first[8:], second[8:]) and expected == (origin / profile.name).read_bytes(), 'oracle')
        run(framer, 'frame', request, 0, wire)
        run(packer, 'pack', wire, 0, expected)
        for label, cmd, data in (('frame', framer, request), ('pack', packer, wire)):
            run(cmd, label+'-usage', data, 64, args=('surplus',))
            run(cmd, label+'-empty', b'')
            run(cmd, label+'-truncated', data[:-1])
            run(cmd, label+'-trailing', data+b'x')
            run(cmd, label+'-magic', b'?'+data[1:])
            run(cmd, label+'-bundle-limit', bytes(profile.limit+1))
            run(cmd, label+'-filter-limit', bytes((8<<20)+1), 3)
        run(framer, 'wrong-order', profile.tag+second+first)
        for label, pos in (('first', 1), ('second', 1+len(first))):
            run(framer, label+'-extent', request[:pos]+b'\xff'*8+request[pos+8:])
        for offset in (8, 16):
            for n in (0, (1 << 20)+1, (1 << 64)-1):
                data = bytearray(wire)
                struct.pack_into('<Q', data, offset, n)
                run(packer, f'extent-{offset}-{n}', bytes(data))
        run(packer, 'small', encoded(b'a', b'b'), 0, references[kind](b'a', b'b'))
        left = b'a' * (1<<20)
        right = b'b' * (1<<20)
        if kind == 'workspace':
            run(packer, 'profile', wire[:24]+bytes(8)+wire[32:])
            run(packer, 'full-input', encoded(left, right[:-32]), 3)
            right = right[:-len(template()[0])]
            run(packer, 'one-over-output', encoded(left, right+b'b'), 3)
        else:
            for name, manifest in (('patch', 'manifest.json'), ('admission', 'admission-manifest.json')):
                request = (path / (name+'-manifest.stdin.bin')).read_bytes()
                run(framer, name+'-json', request, 0, (origin / manifest).read_bytes())
                run(framer, name+'-short', request[:-1])
                run(framer, name+'-long', request+b'X')
                run(framer, name+'-role', b'?'+request[1:])
        run(packer, 'maximum', encoded(left, right), 0, references[kind](left, right))
        run(packer, 'oversized-image', encoded(left+b'x', b'y'))
    print(json.dumps({'schema': 'hepta.hia.native-core-pair-bounds.v1', 'status': 'PASS',
                      'cases': cases, 'published': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
