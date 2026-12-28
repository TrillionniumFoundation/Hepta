"""Drive the sealed executable at exact output capacity and one byte beyond it."""
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

sys.path.insert(0, str(Path.cwd()))
from hepta.hia_program_selfhost import _sealed_executable
from tools.build_hia_cli_native import _native_selection
from tools.build_hia_source_build import admit_cold_build
from tools.hia_source_envelope import digest, LIMIT


def record(value):
    return struct.pack('<Q', len(value)) + value


def main(work):
    cold = (work / 'cold1.json').read_bytes()
    cold_paths = json.loads(cold)
    tree = json.loads(Path(cold_paths['nested_report']).read_bytes())
    compiler = Path(tree['generations'][-1]['produced_image']).read_bytes()
    sources = admit_cold_build(compiler, cold)
    manifest = work / 'builder/build.json'
    command = _native_selection(manifest, digest(manifest.read_bytes()), compiler, cold, sources)['source_envelope']
    observations = {}

    def check(label, data, expected=None):
        fd, seals = _sealed_executable(command)
        try:
            p = subprocess.run(['/proc/self/fd/' + str(fd)], cwd=work, input=data, env={'PATH': ''},
                               capture_output=True, pass_fds=(fd,), timeout=20)
        finally:
            os.close(fd)
        refusal = 3 if label.endswith('too-large') else 2
        ok = (p.returncode == refusal and p.stdout == b'' if expected is None
              else p.returncode == 0 and p.stdout == expected)
        if seals & 15 != 15 or p.stderr or not ok:
            raise ValueError((label, p.returncode, len(p.stdout), len(p.stderr)))
        observations[label] = {'returncode': p.returncode, 'input_bytes': len(data),
                               'output_bytes': len(p.stdout), 'stderr_bytes': len(p.stderr)}

    label = b'machine_encoding.hepta'
    raw = b'z' * (LIMIT - 48 - len(label))
    expected = struct.pack('<8s5Q', b'HIAREL01', 1, 0, len(label), 0o400, len(raw)) + label + raw
    check('full-wire', b'E' + record(raw), expected)
    check('wire-too-large', b'E' + record(raw + b'z'))
    check('full-record', b'L' + bytes(LIMIT - 8), record(bytes(LIMIT - 8)))
    check('record-too-large', b'L' + bytes(LIMIT - 7))
    check('input-too-large', b'L' + bytes(LIMIT))
    check('empty', b'')
    check('empty-member', b'E' + record(b''))
    check('unknown-profile', b'Z' + record(b'x'))
    check('unsigned-overrun', b'E' + bytes([255]) * 8 + b'x')
    check('missing-member', b'C' + record(b'x'))
    check('extra-member', b'E' + record(b'x') * 2)
    check('truncated-member', b'S' + record(b'x') * 3 + record(b'xy')[:-1])
    print(json.dumps({'schema': 'hepta.hia.source-envelope-capacity.v1', 'status': 'PASS',
                      'command_sha256': digest(command), 'limit_bytes': LIMIT, 'cases': observations},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
