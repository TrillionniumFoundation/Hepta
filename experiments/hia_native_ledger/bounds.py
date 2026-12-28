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
from tools.hia_installed_release_build import COMMAND, PROGRAM
from tools.hia_release_native_pack import _images


def main(work):
    result = (work / 'selected/native-source-builder/command/stdout.bin').read_bytes()
    command = _images(result, {'cli': Path(PROGRAM).read_bytes()})['cli']
    if sha256(command).hexdigest() != COMMAND:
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
    original = json.loads((work / 'ordinary/manifest.json').read_bytes())
    keys = bytes.fromhex(original['compiler_sha256'])
    tail = bytes.fromhex(original['source_sha256'])
    for n in (1, 9, 10, 99, 100, 999, 1000, 10001, 100000, 1000000, cap - 97):
        payload = bytes(n)
        digest = sha256(payload).digest()
        expected = {**original, 'image_bytes': n, 'image_sha256': digest.hex()}
        request = b'M' + keys + digest + tail + payload
        run('manifest-' + str(n), request, 0,
            (json.dumps(expected, indent=2, sort_keys=True) + '\n').encode())
    run('oversize-manifest', request + b'x', 3)
    run('empty-image', request[:97], 2)
    name = b'installed_release_ledger.hepta'
    header = b'hia-asm.v1 hepta.hia.program.v8 installed_release_ledger\n'
    data = header.ljust(cap - 48 - len(name), b'x')
    wire = struct.pack('<8s5Q', b'HIAREL01', 1, 0, len(name), 0o400, len(data)) + name + data
    run('full-source-envelope', b'W' + data, 0, wire)
    run('oversize-source-envelope', b'W' + data + b'x', 3)
    run('wrong-module', b'W' + data.replace(b'ledger', b'helper'), 2)
    run('wrong-version', b'W' + header.replace(b'v8', b'v9') + b'x', 2)
    run('header-only', b'W' + header, 2)
    run('unknown-role', b'X?', 2)
    print(json.dumps({'schema': 'hepta.hia.installed-ledger-native-limits.v1', 'status': 'PASS',
                      'command_sha256': COMMAND, 'published': False, 'cases': cases}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
