"""Exercise the standalone Store cost tags, lengths and command limits."""
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import COMMAND, UNIT, digest, need
from tools.hia_store_cost_native_build import PROGRAM, check_embed, check_link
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

    transport = work / 'selected/native-pack'
    program = _images((transport / 'cost-command/stdout.bin').read_bytes(),
                      {'cli': Path(PROGRAM).read_bytes()})['cli']
    need(digest(program) == COMMAND, 'wrong command')
    mode = 'protocol'
    run('empty', b'')
    for mode in ('select-0', 'select-1', 'embed-frame', 'link-frame'):
        wire = (transport / (mode + '.stdin.bin')).read_bytes()
        expected = (transport / mode / 'stdout.bin').read_bytes()
        unit = work / 'selected' / UNIT
        if mode.startswith('select-'):
            role = int(mode[-1])
            need(wire == bytes((65, role)) and expected == role.to_bytes(8, 'little'), 'selector')
            if not role:
                for value in range(2, 256):
                    run('bad-selection-' + str(value), bytes((65, value)))
            parts = ()
        elif mode == 'embed-frame':
            parts = [(unit / (UNIT + '.image.bin')).read_bytes()]
            check_embed(expected, parts[0])
        else:
            parts = [(transport / ('object-length-' + str(i) + '.stdin.bin')).read_bytes()[1:] for i in range(3)]
            check_link(expected, parts)
            need(expected == (unit / 'link.input.bin').read_bytes(), 'link')
        run('original', wire, 0, expected)
        run('usage', wire, 64, args=('x',))
        for index, bad in enumerate((wire[:1], wire[:-1], wire+b'x')):
            run('wire-' + str(index), bad)
        for value in range(256):
            if value != wire[0]:
                run('wrong-tag-' + str(value), bytes([value]) + wire[1:])
        offset = 1
        for i, raw in enumerate(parts):
            for byte in range(8):
                bad = bytearray(wire)
                bad[offset+byte] ^= 1
                run('bad-length-' + str(i) + '-' + str(byte), bytes(bad))
            offset += len(raw) + 8
        if parts:
            need(offset == len(wire), 'extent')
        run('max', wire.ljust(1<<20, b'x'))
        run('over', wire.ljust((1<<20)+1, b'x'), 3)
    print(json.dumps({'schema': 'hepta.hia.native-store-cost-bounds.v1', 'status': 'PASS',
                      'cases': cases, 'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
