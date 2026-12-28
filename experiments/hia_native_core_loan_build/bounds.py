"""Exercise the standalone Core HCL1 manifest discriminators, digests and command limits."""
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import COMMAND, BUILD, ROLES, digest, need
from tools.hia_core_loan_module_native_build import PROGRAM
from tools.hia_release_native_pack import _images


def main(work):
    from hepta.hia_program_selfhost import _sealed_executable
    cases = []

    def run(case, data, status=2, output=b'', args=()):
        fd, seals = _sealed_executable(program)
        try:
            result = subprocess.run(['/proc/self/fd/'+str(fd), *args], input=data, timeout=20,
                                    capture_output=True, pass_fds=(fd,), env={'PATH': ''}, cwd=work)
        finally:
            os.close(fd)
        need(seals & 15 == 15 and not result.stderr and result.returncode == status and output == result.stdout,
             (case, result.returncode, len(result.stdout)))
        cases.append({'mode': mode, 'case': case, 'returncode': status, 'output_bytes': len(output)})

    transport = work / 'selected-object/native-pack'
    program = _images((transport / 'manifest-command/stdout.bin').read_bytes(),
                      {'cli': Path(PROGRAM).read_bytes()})['cli']
    need(digest(program) == COMMAND, 'wrong command')
    mode = 'protocol'
    run('empty', b'')
    for tag in range(256):
        if tag not in (145, 146):
            run('invalid-tag-' + str(tag), bytes([tag]) + bytes(96))
    for mode in BUILD:
        directory = work / ('selected-' + mode)
        name = 'core-loan-module-' + mode
        tag = ROLES[name][0]
        wire = (directory / 'native-pack/manifest.stdin.bin').read_bytes()
        need(wire[0:1] == tag and len(wire) == 97, 'digest inventory')
        run('fixture', wire, 0, (directory / 'manifest.json').read_bytes())
        run('usage', wire, 64, args=('x',))
        for size in (1, 2, 32, 33, 65, 95, 96, 98, 129, 1 << 20):
            run('length-' + str(size), wire[:size].ljust(size, b'x'))
        run('over', wire.ljust((1<<20)+1, b'x'), 3)
        for index, keys in enumerate((bytes(96), b'\xff'*96, bytes(range(96)), bytes(reversed(range(96))))):
            value = {'compiler_sha256': keys[:32].hex(), 'image_sha256': keys[32:64].hex(),
                     'image_path': name + '.image.bin', 'schema': 'hepta.hia.' + name + '-native.v1',
                     'source_sha256': keys[64:].hex()}
            run('digests-' + str(index), tag + keys, 0, (json.dumps(value, indent=2, sort_keys=True)+'\n').encode())
    print(json.dumps({'schema': 'hepta.hia.native-core-loan-bounds.v1', 'status': 'PASS',
                      'cases': cases, 'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
