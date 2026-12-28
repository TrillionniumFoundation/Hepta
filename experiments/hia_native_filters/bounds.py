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
from tools.hia_filter_native_build import COMMAND, PROGRAM, PROFILES, check_frame
from tools.build_hia_json_preflight import CANDIDATES
from tools.hia_release_native_pack import _images
from tools.hia_source_build_bootstrap import HELPER


def main(work):
    directory = work / 'selected-elf_linker'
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
    roles = json.loads(Path(__file__).with_name('original.json').read_bytes())
    for row in roles:
        role = row['key']
        folder = work / ('selected-' + row['module'])
        op = row['tag'].encode()
        prefix = {'agent-slice': '', 'elf-linker': 'elf-linker/'}.get(role, 'kernel/')
        kernel = (folder / prefix / (CANDIDATES[role][1] + '.image.bin')).read_bytes()
        packet = struct.pack('<Q', len(kernel)) + kernel
        raw = (folder / 'native-pack/frame/stdout.bin').read_bytes()
        check_frame(raw, kernel, role)
        run(role + '-frame', b'F' + op + packet, 0, raw)
        run(role + '-truncated', b'F' + op + packet[:-1], 2)
        run(role + '-extra', b'F' + op + packet + b'x', 2)
        run(role + '-length', b'F' + op + b'\xff' * 8 + kernel, 2)
        run(role + '-empty', b'F' + op + bytes(8), 2)
        source = (Path('examples/hia_bootstrap') / (row['packer'] + '.hepta')).read_bytes()
        header, body = source.split(b'\n', 1)
        profile = b'hia-asm.v1 hepta.hia.program.v8 selfhost_exec\n'
        run(role + '-profile', b'P' + op + source, 0, profile + body)
        run(role + '-no-body', b'P' + op + header + b'\n', 2)
        run(role + '-wrong-grammar', b'P' + op + source.replace(b'v8', b'v9', 1), 2)
        full = b'z' * (cap - 3 - len(header))
        request = b'P' + op + header + b'\n' + full
        run(role + '-full', request, 0, profile + full)
        run(role + '-overflow', request + b'x', 3)
        for other, p in PROFILES.items():
            if other == role:
                continue
            run(role + '-frame-as-' + other, b'F' + p.tag + packet, 2)
            if p.packer != row['packer']:
                run(role + '-profile-as-' + other, b'P' + p.tag + source, 2)
            try:
                check_frame(raw, kernel, other)
            except ValueError:
                pass
            else:
                raise ValueError('foreign kernel accepted as ' + other)
    run('unknown-operation', b'XF', 2)
    run('unknown-tag', b'FX', 2)
    run('short', b'P', 2)
    print(json.dumps({'schema': 'hepta.hia.native-filter-bounds.v1', 'command_sha256': COMMAND,
                      'published': False, 'status': 'PASS', 'cases': cases}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
