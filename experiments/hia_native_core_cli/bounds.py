"""Direct bounds checks on the selected sealed helper without publishing synthetic outputs."""
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

sys.path.insert(0, str(Path.cwd()))
from hepta.hia_program_selfhost import _sealed_executable
from tools.hia_core_json_native_build import COMMAND, PROGRAM, verify_selection
from tools.hia_release_native_pack import _images
from tools.hia_source_build_bootstrap import HELPER


def main(work):
    directory = work / 'selected-elf'
    envelope = (directory / 'native-pack/helpers/stdout.bin').read_bytes()
    images = _images(envelope, {'frame': Path(HELPER).read_bytes(), 'release': Path(PROGRAM).read_bytes()})
    command = images['release']
    if sha256(command).hexdigest() != COMMAND:
        raise ValueError('helper identity differs')
    cases = []

    def run(label, request, status, expected=b''):
        fd, seals = _sealed_executable(command)
        try:
            p = subprocess.run(['/proc/self/fd/' + str(fd)], input=request, env={'PATH': ''}, timeout=20,
                               cwd=work, pass_fds=(fd,), capture_output=True)
        finally:
            os.close(fd)
        if seals & 15 != 15 or p.returncode != status or p.stderr or p.stdout != expected:
            raise ValueError((label, p.returncode, len(p.stdout), len(p.stderr)))
        cases.append({'case': label, 'exit': status, 'stdout_bytes': len(p.stdout)})

    cap = 1 << 20
    issued = json.loads((directory / 'compiler-manifest.json').read_bytes())
    for n in (1, 9, 10, 99, 100, 999, 1000, 9999, 10000, 99999, 100000, 999999, 1000000, cap - 289):
        image = bytes(n)
        value = {**issued, 'executable_bytes': n, 'executable_sha256': sha256(image).hexdigest()}
        records = [bytes.fromhex(value[k + '_sha256']) for k in
                   ('cold_report', 'compiler', 'executable', 'frontend', 'packer')]
        records.extend(bytes.fromhex(value['source_sha256'][k]) for k in sorted(value['source_sha256']))
        packet = b'M' + b''.join(records) + image
        wire = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()
        verify_selection(wire, value)
        run('selection-' + str(n), packet, 0, wire)
    run('selection-overflow', packet + b'x', 3)
    run('selection-empty', packet[:289], 2)
    run('selection-truncated', packet[:288], 2)
    for i in range(3):
        for n in (1, 225392, cap - 33):
            front = b'a' * n
            compiler = b'b' * (cap - 32 - n)
            prefix = bytes([70, i]) + struct.pack('<Q', n) + front
            request = prefix + struct.pack('<Q', len(compiler)) + compiler
            expected = struct.pack('<8s3Q', b'HIAJCLI1', n, len(compiler), i) + front + compiler
            run('full-frame-' + str(i) + '-' + str(n), request, 0, expected)
            run('frame-overflow-' + str(i) + '-' + str(n),
                prefix + struct.pack('<Q', len(compiler)+1) + compiler + b'x', 3)
    run('unknown-profile', b'F\x03' + request[2:], 2)
    run('huge-frontend', b'F\0' + b'\xff' * 20, 2)
    run('huge-compiler', prefix + b'\xff' * 9, 2)
    run('empty-compiler', prefix + bytes(8), 2)
    run('trailing-input', request + b'x', 2)
    run('unknown-command', b'Z?', 2)
    source = b'hia-asm.v1 hepta.hia.program.v8 core_json_cli_packer\n'
    body = b'z' * (cap - 1 - len(source))
    run('full-packer-profile', b'P' + source + body, 0, b'hia-asm.v1 hepta.hia.program.v8 selfhost_exec\n' + body)
    run('oversize-profile', b'P' + source + body + b'x', 3)
    run('wrong-header', b'P' + source.replace(b'v8', b'v9') + b'x', 2)
    print(json.dumps({'schema': 'hepta.hia.native-core-cli-bounds.v1', 'command_sha256': COMMAND,
                      'published': False, 'status': 'PASS', 'cases': cases}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
