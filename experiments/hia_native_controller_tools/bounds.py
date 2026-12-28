"""Exercise the standalone Controller framing, observer emission and command limits."""
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import COMMAND, PROGRAM, PRODUCTS, EMITTER, OBSERVER, digest, need, _images, observer
from tools.hia_controller_tools_native_build import check_frame


def main(work):
    from hepta.hia_program_selfhost import _sealed_executable
    from tools.hia_source_build_bootstrap import HELPER
    from tools.generate_hia_controller_tools_build import BEFORE, AFTER, ROLES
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

    directory = work / 'selected'
    transport = directory / 'native-pack'
    mode = 'observer'
    source = observer.PACKER.read_bytes()
    program = _images((transport / 'helpers/stdout.bin').read_bytes(),
                      {'frame': Path(HELPER).read_bytes(), 'release': Path(PROGRAM).read_bytes()})['release']
    need(digest(program) == COMMAND, 'wrong command')
    raw = (transport / 'profile/stdout.bin').read_bytes()
    run('profile', b'P' + source, 0, raw)
    run('short-profile', b'P' + BEFORE)
    run('repeated-profile', b'P' + raw)
    run('minimum', b'P'+BEFORE+b'x', 0, AFTER+b'x')
    longest = b'x' * ((1<<20)-1-len(BEFORE))
    run('maximum', b'P'+BEFORE+longest, 0, AFTER+longest)
    run('over', b'P'+BEFORE+longest+b'x', 3)
    for i in range(len(BEFORE)):
        damaged = bytearray(source)
        damaged[i] ^= 1
        run('bad-header-'+str(i), b'P'+damaged)
    for mode, (tag, _) in PRODUCTS.items():
        _, magic, extents = ROLES[tag.decode()]
        wire = (transport / (mode + '-frame.stdin.bin')).read_bytes()
        frame = (transport / (mode + '-frame/stdout.bin')).read_bytes()
        need(wire[:2] == b'F' + tag, 'profile selector')
        run('frame', wire, 0, frame)
        run('frame-usage', wire, 64, args=('x',))
        run('frame-over', wire.ljust((1<<20) + 1, b'x'), 3)
        for i, bad in enumerate((b'', wire[:1], wire[:-1], wire+b'x', b'X'+wire[1:], b'F\3'+wire[2:])):
            run('frame-invalid-'+str(i), bad)
        for other, (test, _) in PRODUCTS.items():
            if mode != other:
                run('wrong-selector-' + other, b'F' + test + wire[2:])
        pos = 2
        parts = []
        for i, size in enumerate(extents):
            need(size == int.from_bytes(wire[pos:pos+8], 'little'), 'extent')
            parts.append(wire[pos+8:pos+8+size])
            bad = bytearray(wire)
            bad[pos] ^= 1
            run('extent-'+str(i), bytes(bad))
            pos += 8 + size
        need(pos == len(wire), 'trailing record')
        check_frame(frame, magic, parts)
    mode = 'emitter'
    program = _images((transport / 'emitter/stdout.bin').read_bytes(), {'cli': raw})['cli']
    expected = (transport / 'emit-observer/stdout.bin').read_bytes()
    need(digest(program) == EMITTER and digest(expected) == OBSERVER, 'unreviewed observer')
    run('empty', b'', 0, expected)
    run('byte', b'x')
    run('maximum', b'x' * (1 << 20))
    run('over', b'x' * ((1 << 20)+1), 3)
    run('usage', b'', 64, args=('x',))
    print(json.dumps({'schema': 'hepta.hia.native-controller-tools-bounds.v1', 'status': 'PASS',
                      'cases': cases, 'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
