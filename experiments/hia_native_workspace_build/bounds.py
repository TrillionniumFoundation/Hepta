"""Exercise the actual aggregate commands at the unchanged per-component limits."""
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

sys.path.insert(0, str(Path.cwd()))
from hepta.hia_program_selfhost import _sealed_executable
from tests.test_hia_core_workspace_pipeline import expected_image, frame
from tools.hia_workspace_native_build import BUNDLE_LIMIT, FRAME_COMMAND, PACK_COMMAND


def main(work):
    folder = work / 'selected/native-pack'
    framer = (folder / 'framer-command/stdout.bin').read_bytes()
    packer = (folder / 'packer-command/stdout.bin').read_bytes()
    if sha256(framer).hexdigest() != FRAME_COMMAND or sha256(packer).hexdigest() != PACK_COMMAND:
        raise ValueError('unexpected transport commands')
    cases = []

    def run(label, command, request, status, expected=b''):
        fd, seals = _sealed_executable(command)
        try:
            result = subprocess.run(['/proc/self/fd/' + str(fd)], input=request, pass_fds=(fd,),
                                    timeout=20, env={'PATH': ''}, capture_output=True, cwd=work)
        finally:
            os.close(fd)
        if seals & 15 != 15 or result.returncode != status or result.stderr or result.stdout != expected:
            raise ValueError((label, result.returncode, len(result.stdout), len(result.stderr)))
        cases.append({'label': label, 'exit': status, 'input_bytes': len(request), 'output_bytes': len(expected)})

    def row(raw):
        return struct.pack('<Q', len(raw)) + raw

    parts = [(folder / f'record-{i}/stdout.bin').read_bytes()[8:] for i in range(4)]
    records = b''.join(map(row, parts))
    raw = frame(*parts)
    run('exact-framing', framer, records, 0, raw)
    run('exact-packing', packer, raw, 0, (work / 'selected/hia-workspace-compile').read_bytes())
    run('reordered-records', framer, b''.join(map(row, reversed(parts))), 2)
    run('m3-not-flat', framer, b''.join(map(row, parts[:3])) + row((work / 'compiler').read_bytes()), 2)
    offset = 0
    for i, part in enumerate(parts):
        for value in (0, len(part)-1, len(part)+1, (1<<64)-1):
            modified = records[:offset] + struct.pack('<Q', value) + records[offset+8:]
            run('framer-size-' + str(i) + '-' + str(value), framer, modified, 2)
        offset += 8 + len(part)
    for label, cmd, data in (('framer', framer, records), ('packer', packer, raw)):
        for issue, bad in (('truncated', data[:-1]), ('trailing', data + b'!'), ('empty', b''),
                           ('bundle-overflow', bytes(BUNDLE_LIMIT + 1))):
            run(label + '-' + issue, cmd, bad, 2)
        run(label + '-transport-overflow', cmd, bytes((8 << 20)+1), 3)
    for i in range(6):
        data = bytearray(raw)
        data[8*i] ^= 1
        run('header-' + str(i), packer, bytes(data), 2)
    all_full = [bytes([i])* (1<<20) for i in range(4)]
    run('all-four-at-capacity', packer, frame(*all_full), 0, expected_image(*all_full))
    for i in range(4):
        for name, part in (('empty', b''), ('too-large', bytes((1<<20)+1))):
            items = list(parts)
            items[i] = part
            run('packer-' + name + '-' + str(i), packer, frame(*items), 2)
    print(json.dumps({'schema': 'hepta.hia.native-workspace-bounds.v1', 'status': 'PASS',
                      'cases': cases, 'published_synthetic_inputs': False, 'bundle_limit': BUNDLE_LIMIT,
                      'framer_command_sha256': FRAME_COMMAND, 'packer_command_sha256': PACK_COMMAND},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
