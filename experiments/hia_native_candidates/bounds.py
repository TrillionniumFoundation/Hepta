"""Call the reviewed standalone HIA helper with bounded synthetic requests only."""
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

sys.path.insert(0, str(Path.cwd()))
from hepta.hia_program_selfhost import _sealed_executable
from tools.build_hia_json_preflight import CANDIDATES
from tools.hia_candidate_native_build import COMMAND, PROGRAM
from tools.hia_release_native_pack import _images


def main(work):
    raw = (work / 'selected/preflight/native-source-builder/command/stdout.bin').read_bytes()
    command = _images(raw, {'cli': Path(PROGRAM).read_bytes()})['cli']
    if sha256(command).hexdigest() != COMMAND:
        raise ValueError('unreviewed command')
    seen = []
    successes = 0

    def invoke(label, data, code, output=b''):
        nonlocal successes
        fd, seals = _sealed_executable(command)
        try:
            child = subprocess.run(['/proc/self/fd/' + str(fd)], cwd=work, env={'PATH': ''}, input=data,
                                   pass_fds=(fd,), capture_output=True, timeout=20)
        finally:
            os.close(fd)
        if seals & 15 != 15 or child.returncode != code or child.stderr or child.stdout != output:
            raise ValueError((label, child.returncode, len(child.stdout), len(child.stderr)))
        seen.append((label, code, len(output), sha256(output).hexdigest()))
        successes += int(code == 0)

    cap = 1 << 20
    for tag, role in enumerate(sorted(CANDIDATES), 1):
        name, _ = CANDIDATES[role]
        label = (name + '.hepta').encode()
        source = (Path('examples/hia_bootstrap') / label.decode()).read_bytes()
        version = b'v9' if role == 'assembly-core' else b'v8'
        wrong = b'v8' if version == b'v9' else b'v9'
        prefix = bytes([87, tag])
        invoke(role + '-version', prefix + source.replace(version, wrong, 1), 2)
        invoke(role + '-empty-body', prefix + source.split(b'\n', 1)[0] + b'\n', 2)
        full = source.ljust(cap - 48 - len(label), b'x')
        wire = struct.pack('<8s5Q', b'HIAREL01', 1, 0, len(label), 0o400, len(full)) + label + full
        invoke(role + '-full', prefix + full, 0, wire)
        invoke(role + '-overflow', prefix + full + b'x', 3)
        manifest = (work / 'selected' / role / 'manifest.json').read_bytes()
        fields = json.loads(manifest)
        request = bytes([77, tag]) + b''.join(bytes.fromhex(fields[k + '_sha256'])
                                               for k in ('compiler', 'image', 'source'))
        invoke(role + '-manifest', request, 0, manifest)
        invoke(role + '-short', request[:-1], 2)
        invoke(role + '-trailing', request + b'!', 2)
    invoke('huge-source', (prefix + full).ljust(cap + 1, b'!'), 3)
    for tag in (0, 55, 255):
        invoke('bad-tag-' + str(tag), bytes([77, tag]) + bytes(96), 2)
    invoke('wrong-operation', b'X\x01' + bytes(96), 2)
    print(json.dumps({'schema': 'hepta.hia.candidate-native-bounds.v1', 'status': 'PASS',
                      'command_sha256': COMMAND, 'requests': len(seen), 'successes': successes,
                      'silent_refusals': len(seen) - successes, 'published': False,
                      'case_digest': sha256(json.dumps(seen, separators=(',', ':')).encode()).hexdigest()},
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
