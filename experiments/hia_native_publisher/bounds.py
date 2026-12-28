"""Exercise the real sealed build command in memory without publishing test subjects."""
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

sys.path.insert(0, str(Path.cwd()))
from hepta.hia_program_selfhost import _sealed_executable
from tools.hia_publication_native_build import FRAMER, PROGRAM
from tools.hia_source_build_bootstrap import HELPER
from tools.hia_release_native_pack import _images


def main(work):
    result = (work / 'selected/native-pack/helpers/stdout.bin').read_bytes()
    command = _images(result, {'frame': Path(HELPER).read_bytes(), 'release': Path(PROGRAM).read_bytes()})['release']
    if sha256(command).hexdigest() != FRAMER:
        raise ValueError('unexpected producer')
    cases = []

    def run(label, request, status, expected=b''):
        fd, seals = _sealed_executable(command)
        try:
            p = subprocess.run(['/proc/self/fd/' + str(fd)], cwd=work, input=request, env={'PATH': ''},
                               pass_fds=(fd,), timeout=20, capture_output=True)
        finally:
            os.close(fd)
        if seals & 15 != 15 or p.returncode != status or p.stderr or p.stdout != expected:
            raise ValueError((label, p.returncode, len(p.stdout), len(p.stderr)))
        cases.append({'label': label, 'exit': status, 'stdout_bytes': len(p.stdout)})

    cap = 1 << 20
    before = b'hia-asm.v1 hepta.hia.program.v8 artifact_publication_packer\n'
    after = b'hia-asm.v1 hepta.hia.program.v8 selfhost_exec\n'
    body = b'Z' * (cap - 1 - len(before))
    run('full-source', b'P' + before + body, 0, after + body)
    run('oversize-source', b'P' + before + body + b'x', 3)
    run('single-byte-body', b'P' + before + b'\0', 0, after + b'\0')
    run('empty-body', b'P' + before, 2)
    run('different-module', b'P' + before.replace(b'packer', b'policy') + b'!', 2)
    run('different-version', b'P' + before.replace(b'v8', b'v9') + b'!', 2)
    run('invalid-operation', b'X?', 2)

    def length(n):
        return n.to_bytes(8, 'little')

    def frame(policy, sha):
        return b'F' + length(len(policy)) + policy + length(len(sha)) + sha

    for n, m in ((1, 1), (1, cap - 25), (cap - 25, 1), (65535, cap - 24 - 65535)):
        policy = b'\0' * n
        sha = b'\xff' * m
        expected = b'HIAPUB01' + length(n) + length(m) + policy + sha
        run('frame-' + str(n) + '-' + str(m), frame(policy, sha), 0, expected)
    run('oversize-frame-output', frame(policy, sha + b'!'), 3)
    run('oversize-frame-input', frame(policy, sha + b'!' * 8), 3)
    run('empty-policy', frame(b'', b'xx'), 2)
    run('empty-sha', frame(b'xx', b''), 2)
    run('trailing-input', frame(b'a', b'b') + b'!', 2)
    run('short-sha', frame(b'a', b'bc')[:-1], 2)
    run('huge-policy', b'F' + b'\xff' * 8 + b'a' + length(1) + b'b', 2)
    run('huge-sha', b'F' + length(1) + b'a' + b'\xff' * 8 + b'b', 2)
    print(json.dumps({'schema': 'hepta.hia.publisher-native-limits.v1', 'status': 'PASS',
                      'framer_sha256': FRAMER, 'published': False, 'cases': cases}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
