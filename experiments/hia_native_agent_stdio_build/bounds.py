"""Exercise the standalone Agent framing, packing and command limits."""
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import PROFILES, COMMAND, PROGRAM, PACK, digest, need, builder, _images, check_frame


def main(work):
    from hepta.hia_program_selfhost import _sealed_executable
    from tools.hia_source_build_bootstrap import HELPER
    from tools.generate_hia_agent_stdio_build import BEFORE, AFTER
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

    for mode, (index, expected) in PROFILES.items():
        directory = work / ('selected-' + mode)
        source = builder.PACKER.read_bytes()
        transport = directory / 'native-pack'
        program = _images((transport / 'helpers/stdout.bin').read_bytes(),
                          {'frame': Path(HELPER).read_bytes(), 'release': Path(PROGRAM).read_bytes()})['release']
        need(digest(program) == COMMAND, 'wrong command')
        raw = (transport / 'profile/stdout.bin').read_bytes()
        run('profile', b'P' + source, 0, raw)
        run('short-profile', b'P' + BEFORE)
        run('repeated-profile', b'P' + raw)
        if index == 0:
            run('minimum', b'P'+BEFORE+b'x', 0, AFTER+b'x')
            longest = b'x' * ((1<<20)-1-len(BEFORE))
            run('maximum', b'P'+BEFORE+longest, 0, AFTER+longest)
            run('over', b'P'+BEFORE+longest+b'x', 3)
            for i in range(len(BEFORE)):
                damaged = bytearray(source)
                damaged[i] ^= 1
                run('bad-header-'+str(i), b'P'+damaged)
        wire = (transport / 'frame.stdin.bin').read_bytes()
        frame = (transport / 'frame/stdout.bin').read_bytes()
        need(wire[:2] == b'F' + bytes([index]), 'profile selector')
        run('frame', wire, 0, frame)
        run('frame-usage', wire, 64, args=('x',))
        run('frame-over', wire.ljust((1<<20) + 1, b'x'), 3)
        for i, bad in enumerate((b'', wire[:1], wire[:-1], wire+b'x', b'X'+wire[1:], b'F\3'+wire[2:])):
            run('frame-invalid-'+str(i), bad)
        pos = 2
        parts = []
        for i in range(4):
            size = int.from_bytes(wire[pos:pos+8], 'little')
            parts.append(wire[pos+8:pos+8+size])
            bad = bytearray(wire)
            bad[pos] ^= 1
            run('extent-'+str(i), bytes(bad))
            pos += 8 + size
        need(pos == len(wire), 'trailing record')
        check_frame(frame, mode, parts)
        program = _images((transport / 'pack-command/stdout.bin').read_bytes(), {'cli': raw})['cli']
        executable = (directory / 'hia-native').read_bytes()
        need(digest(program) == PACK and digest(executable) == expected, 'wrong pack command')
        run('pack', frame, 0, executable)
        run('pack-usage', frame, 64, args=('x',))
        run('pack-over', frame.ljust((1<<20)+1, b'x'), 3)
        for i, bad in enumerate((b'', frame[:47], frame[:-1], frame+b'x', b'HIAAGNT1'+frame[8:],
                                 frame[:40]+b'\3'+frame[41:])):
            run('pack-invalid-'+str(i), bad)
        for i in range(4):
            offset = 8+8*i
            for tag, invalid in (('zero', 0), ('over', (1<<20)+1)):
                bad = frame[:offset]+invalid.to_bytes(8, 'little')+frame[offset+8:]
                run('pack-'+tag+'-'+str(i), bad)
    print(json.dumps({'schema': 'hepta.hia.native-agent-stdio-bounds.v1', 'status': 'PASS',
                      'cases': cases, 'published': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
